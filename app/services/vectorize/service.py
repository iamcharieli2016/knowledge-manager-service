"""
向量化服务
负责文档的完整向量化流程：解析 → 分块 → Embedding → 存储
"""
from typing import List, Dict, Optional
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.base import get_db
from app.models.document import Document, DocumentChunk
from app.services.document.parser import document_parser
from app.services.document.chunker import document_chunker, ChunkConfig
from app.services.embedding import get_embedding_client
from app.utils.milvus_client import milvus_client
from app.utils.minio_client import minio_client
from app.core.config import settings


class VectorizeService:
    """向量化服务"""
    
    def __init__(self):
        self.parser = document_parser
        self.chunker = document_chunker
        self.embedding_client = None  # 延迟初始化
        self.milvus = milvus_client
        self.minio = minio_client
    
    async def _get_embedding_client(self):
        """获取Embedding客户端（延迟初始化）"""
        if self.embedding_client is None:
            self.embedding_client = get_embedding_client()
        return self.embedding_client
    
    async def vectorize_document(
        self,
        document_id: int,
        db: AsyncSession,
        chunk_config: Optional[ChunkConfig] = None
    ) -> Dict:
        """
        向量化单个文档（完整流程）
        
        Args:
            document_id: 文档ID
            db: 数据库会话
            chunk_config: 分块配置（可选）
            
        Returns:
            处理结果
            {
                'success': bool,
                'document_id': int,
                'chunk_count': int,
                'vector_ids': List[int],
                'error': str (如果失败)
            }
        """
        try:
            logger.info(f"开始向量化文档: document_id={document_id}")
            
            # 1. 获取文档记录
            document = await db.get(Document, document_id)
            if not document:
                raise ValueError(f"文档不存在: {document_id}")
            
            # 更新状态为处理中
            document.status = "processing"
            await db.commit()
            
            # 2. 从MinIO下载文件
            logger.info(f"从MinIO下载文件: {document.file_path}")
            # file_path格式: documents/20251231/xxx.txt，需要去掉bucket前缀
            object_name = document.file_path.split("/", 1)[1] if "/" in document.file_path else document.file_path
            file_content = await self.minio.download_file(object_name)
            
            # 3. 解析文档
            logger.info(f"解析文档: {document.filename}")
            parse_result = await self.parser.parse(
                file_content,
                document.filename
            )
            
            text = parse_result['text']
            metadata = parse_result['metadata']
            
            if not text or not text.strip():
                raise ValueError("文档内容为空")
            
            # 4. 分块
            logger.info(f"分块文档: {document.filename}")
            if chunk_config:
                chunker = document_chunker.__class__(chunk_config)
            else:
                chunker = self.chunker
            
            chunks = chunker.chunk_document(text, metadata)
            
            if not chunks:
                raise ValueError("文档分块结果为空")
            
            logger.info(f"分块完成: {len(chunks)}个分块")
            
            # 5. 生成向量
            logger.info("生成向量...")
            chunk_texts = [chunk.content for chunk in chunks]
            
            embedding_client = await self._get_embedding_client()
            vectors = await embedding_client.embed_texts(chunk_texts)
            
            if len(vectors) != len(chunks):
                raise ValueError(f"向量数量({len(vectors)})与分块数量({len(chunks)})不匹配")
            
            logger.info(f"向量生成完成: {len(vectors)}个向量")
            
            # 6. 存储到Milvus
            logger.info("存储向量到Milvus...")
            
            # 准备Milvus数据 - 按照MilvusClient.insert方法的参数格式
            document_ids = [document_id] * len(chunks)
            chunk_ids = list(range(len(chunks)))  # 临时ID，实际会在数据库中保存
            
            # 批量插入
            vector_ids = await self.milvus.insert(
                document_ids=document_ids,
                chunk_ids=chunk_ids,
                vectors=vectors
            )
            
            logger.info(f"Milvus存储完成: {len(vector_ids)}个向量")
            
            # 7. 保存分块到数据库
            logger.info("保存分块到数据库...")
            for i, (chunk, vector_id) in enumerate(zip(chunks, vector_ids)):
                doc_chunk = DocumentChunk(
                    document_id=document_id,
                    chunk_index=i,
                    content=chunk.content,
                    folder_id=document.folder_id,  # 冗余存储folder_id用于检索
                    vector_id=vector_id,
                    chunk_metadata=chunk.metadata
                )
                db.add(doc_chunk)
            
            # 8. 更新文档状态
            document.status = "completed"
            document.is_vectorized = True
            document.chunk_count = len(chunks)
            document.doc_metadata = {
                **(document.doc_metadata or {}),
                **metadata,
                'parse_metadata': parse_result.get('metadata', {})
            }
            
            await db.commit()
            
            logger.info(f"文档向量化完成: document_id={document_id}, chunks={len(chunks)}")
            
            return {
                'success': True,
                'document_id': document_id,
                'chunk_count': len(chunks),
                'vector_ids': list(vector_ids)  # 转换为普通list以支持JSON序列化
            }
            
        except Exception as e:
            logger.error(f"文档向量化失败: document_id={document_id}, 错误: {str(e)}")
            
            # 回滚数据库事务
            await db.rollback()
            
            # 清理可能已插入的Milvus向量（保证一致性）
            try:
                # 尝试删除这个文档在Milvus中的所有向量
                deleted_count = await self.milvus.delete_by_document_id(document_id)
                if deleted_count > 0:
                    logger.info(f"已清理Milvus孤立向量: {deleted_count}个")
            except Exception as cleanup_error:
                logger.warning(f"清理Milvus向量失败: {str(cleanup_error)}")
                # 清理失败不影响主流程，记录日志即可
            
            # 更新文档状态为失败
            try:
                document = await db.get(Document, document_id)
                if document:
                    document.status = "failed"
                    document.error_message = str(e)
                    await db.commit()
            except Exception as db_error:
                logger.error(f"更新文档状态失败: {str(db_error)}")
            
            return {
                'success': False,
                'document_id': document_id,
                'error': str(e)
            }
    
    async def batch_vectorize_documents(
        self,
        document_ids: List[int],
        db: AsyncSession,
        chunk_config: Optional[ChunkConfig] = None
    ) -> Dict:
        """
        批量向量化文档
        
        Args:
            document_ids: 文档ID列表
            db: 数据库会话
            chunk_config: 分块配置
            
        Returns:
            批量处理结果
        """
        results = {
            'total': len(document_ids),
            'success_count': 0,
            'failed_count': 0,
            'results': []
        }
        
        for doc_id in document_ids:
            result = await self.vectorize_document(doc_id, db, chunk_config)
            results['results'].append(result)
            
            if result['success']:
                results['success_count'] += 1
            else:
                results['failed_count'] += 1
        
        logger.info(
            f"批量向量化完成: 总数={results['total']}, "
            f"成功={results['success_count']}, 失败={results['failed_count']}"
        )
        
        return results
    
    async def update_document_vectors(
        self,
        document_id: int,
        db: AsyncSession,
        chunk_config: Optional[ChunkConfig] = None
    ) -> Dict:
        """
        更新文档向量（重新向量化）
        
        Args:
            document_id: 文档ID
            db: 数据库会话
            chunk_config: 分块配置
            
        Returns:
            处理结果
        """
        try:
            logger.info(f"开始更新文档向量: document_id={document_id}")
            
            # 1. 删除旧的向量和分块
            document = await db.get(Document, document_id)
            if not document:
                raise ValueError(f"文档不存在: {document_id}")
            
            # 删除Milvus中的向量
            collection_name = settings.MILVUS_COLLECTION_NAME
            await self.milvus.delete_by_document_id(collection_name, document_id)
            
            # 删除数据库中的分块
            from sqlalchemy import delete
            stmt = delete(DocumentChunk).where(DocumentChunk.document_id == document_id)
            await db.execute(stmt)
            await db.commit()
            
            logger.info("旧向量和分块已删除")
            
            # 2. 重新向量化
            result = await self.vectorize_document(document_id, db, chunk_config)
            
            logger.info(f"文档向量更新完成: document_id={document_id}")
            return result
            
        except Exception as e:
            logger.error(f"更新文档向量失败: {str(e)}")
            return {
                'success': False,
                'document_id': document_id,
                'error': str(e)
            }
    
    async def get_vectorize_status(
        self,
        document_id: int,
        db: AsyncSession
    ) -> Dict:
        """
        获取文档向量化状态
        
        Args:
            document_id: 文档ID
            db: 数据库会话
            
        Returns:
            状态信息
        """
        document = await db.get(Document, document_id)
        if not document:
            return {
                'exists': False,
                'error': '文档不存在'
            }
        
        return {
            'exists': True,
            'document_id': document_id,
            'filename': document.filename,
            'status': document.status,
            'is_vectorized': document.is_vectorized,
            'chunk_count': document.chunk_count,
            'error_message': document.error_message
        }


# 全局服务实例
vectorize_service = VectorizeService()
