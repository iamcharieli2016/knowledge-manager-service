"""
向量化服务 V2（优化版）
使用雪花ID和两阶段提交保证数据一致性
"""
from typing import List, Dict, Optional
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document, DocumentChunk
from app.services.document.parser import document_parser
from app.services.document.chunker import document_chunker, ChunkConfig
from app.services.embedding import get_embedding_client
from app.services.vectorize.transaction import VectorizeTransaction
from app.utils.milvus_client import milvus_client
from app.utils.minio_client import minio_client
from app.utils.id_generator import generate_chunk_id
from app.core.config import settings


class VectorizeServiceV2:
    """
    向量化服务V2（优化版）
    
    核心改进：
    1. 使用雪花算法生成唯一chunk_id（双库共享）
    2. 两阶段提交保证数据一致性
    3. 支持partial_failed状态
    4. 完善的回滚机制
    """
    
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
        文档向量化（使用两阶段提交）
        
        流程：
        1. 准备阶段：
           - 解析文档
           - 生成分块
           - 生成向量
           - 生成唯一chunk_id
           - 插入Milvus（使用chunk_id）
           - 准备PostgreSQL数据（未提交）
        
        2. 提交阶段：
           - 提交PostgreSQL事务
           - 更新文档状态
        
        3. 失败回滚：
           - 回滚PostgreSQL
           - 删除Milvus数据
        
        Args:
            document_id: 文档ID
            db: 数据库会话
            chunk_config: 分块配置
            
        Returns:
            处理结果
        """
        # 创建事务管理器
        transaction = VectorizeTransaction(document_id)
        
        try:
            # 获取文档
            document = await db.get(Document, document_id)
            if not document:
                raise ValueError(f"文档不存在: {document_id}")
            
            logger.info(f"[TX-{document_id}] 开始向量化: {document.filename}")
            
            # 更新状态为processing
            document.status = "processing"
            await db.commit()
            
            # === 阶段1: 准备阶段 ===
            
            # 1. 从MinIO下载文件
            logger.info(f"[TX-{document_id}] 从MinIO下载文件...")
            object_name = document.file_path.split("/", 1)[1]
            file_content = await self.minio.download_file(object_name)
            
            # 2. 解析文档
            logger.info(f"[TX-{document_id}] 解析文档...")
            parse_result = await self.parser.parse(
                file_content=file_content,
                filename=document.filename
            )
            
            # Parser成功时直接返回结果，失败时抛异常，不需要检查success字段
            text_content = parse_result.get('text', '')
            metadata = parse_result.get('metadata', {})
            
            # 3. 分块
            logger.info(f"[TX-{document_id}] 文档分块...")
            chunks = self.chunker.chunk_text(
                text=text_content,
                metadata=metadata
            )
            
            if not chunks:
                raise Exception("文档分块结果为空")
            
            logger.info(f"[TX-{document_id}] 分块完成: {len(chunks)}个分块")
            
            # 4. 生成唯一chunk_id（雪花算法）
            logger.info(f"[TX-{document_id}] 生成唯一chunk_id...")
            chunk_ids = [generate_chunk_id() for _ in chunks]
            logger.info(f"[TX-{document_id}] 生成{len(chunk_ids)}个chunk_id: {chunk_ids[:3]}...")
            
            # 5. 生成向量
            logger.info(f"[TX-{document_id}] 生成向量...")
            embedding_client = await self._get_embedding_client()
            texts = [chunk.content for chunk in chunks]
            vectors = await embedding_client.embed_texts(texts)
            
            if len(vectors) != len(chunks):
                raise ValueError(f"向量数量({len(vectors)})与分块数量({len(chunks)})不匹配")
            
            logger.info(f"[TX-{document_id}] 向量生成完成: {len(vectors)}个向量")
            
            # 6. 插入Milvus（chunk_id字段存储雪花ID）
            logger.info(f"[TX-{document_id}] 插入Milvus...")
            
            # 准备Milvus数据
            document_ids_list = [document_id] * len(chunks)
            
            # 插入Milvus（chunk_id字段存储雪花ID）
            # 注意：Milvus的id字段是auto_id，不能手动指定
            # 我们使用chunk_id字段存储雪花ID
            milvus_ids = await self.milvus.insert(
                document_ids=document_ids_list,
                chunk_ids=chunk_ids,  # 存储雪花ID到chunk_id字段
                vectors=vectors
            )
            
            # 记录Milvus插入操作（用于回滚，使用Milvus返回的ID）
            transaction.record_operation(
                op_type='milvus_insert',
                description=f'插入{len(milvus_ids)}个向量到Milvus',
                rollback_func=self.milvus.delete_by_document_id,
                rollback_args={'document_id': document_id}
            )
            
            logger.info(f"[TX-{document_id}] Milvus插入完成: {len(milvus_ids)}个向量")
            
            # 7. 准备PostgreSQL数据（未提交）
            logger.info(f"[TX-{document_id}] 准备PostgreSQL数据...")
            
            successful_chunks = 0
            failed_chunks = 0
            
            for i, (chunk, chunk_id) in enumerate(zip(chunks, chunk_ids)):
                try:
                    doc_chunk = DocumentChunk(
                        chunk_id=chunk_id,  # 使用雪花ID
                        document_id=document_id,
                        chunk_index=i,
                        content=chunk.content,
                        folder_id=document.folder_id,
                        vector_id=None,  # 已废弃字段
                        chunk_metadata=chunk.metadata
                    )
                    db.add(doc_chunk)
                    successful_chunks += 1
                except Exception as e:
                    logger.error(f"[TX-{document_id}] chunk {i} 准备失败: {e}")
                    failed_chunks += 1
            
            # 检查是否有失败的分块
            if failed_chunks > 0:
                if successful_chunks == 0:
                    # 全部失败
                    raise Exception(f"所有分块准备失败: {failed_chunks}个")
                else:
                    # 部分失败
                    logger.warning(
                        f"[TX-{document_id}] 部分分块失败: "
                        f"成功={successful_chunks}, 失败={failed_chunks}"
                    )
            
            # 8. 更新文档状态
            if failed_chunks > 0:
                document.status = "partial_failed"
                document.error_message = f"部分分块失败: {failed_chunks}/{len(chunks)}"
            else:
                document.status = "completed"
                document.error_message = None
            
            document.is_vectorized = True
            document.chunk_count = successful_chunks
            document.doc_metadata = {
                **(document.doc_metadata or {}),
                **metadata,
                'parse_metadata': parse_result.get('metadata', {}),
                'vectorize_stats': {
                    'total_chunks': len(chunks),
                    'successful_chunks': successful_chunks,
                    'failed_chunks': failed_chunks
                }
            }
            
            # === 阶段2: 提交阶段 ===
            
            logger.info(f"[TX-{document_id}] 提交PostgreSQL事务...")
            await db.commit()
            transaction.mark_committed()
            
            logger.info(
                f"[TX-{document_id}] ✓ 向量化完成: "
                f"状态={document.status}, "
                f"分块={successful_chunks}/{len(chunks)}"
            )
            
            return {
                'success': True,
                'document_id': document_id,
                'status': document.status,
                'chunk_count': successful_chunks,
                'total_chunks': len(chunks),
                'failed_chunks': failed_chunks,
                'chunk_ids': chunk_ids[:10],  # 只返回前10个
                'transaction_summary': transaction.get_summary()
            }
            
        except Exception as e:
            logger.error(f"[TX-{document_id}] ✗ 向量化失败: {str(e)}")
            
            # === 阶段3: 失败回滚 ===
            
            # 回滚PostgreSQL
            await db.rollback()
            logger.info(f"[TX-{document_id}] PostgreSQL已回滚")
            
            # 回滚Milvus（删除已插入的向量）
            rollback_stats = await transaction.rollback()
            
            # 更新文档状态为failed
            try:
                document = await db.get(Document, document_id)
                if document:
                    document.status = "failed"
                    document.error_message = str(e)
                    await db.commit()
            except Exception as db_error:
                logger.error(f"[TX-{document_id}] 更新状态失败: {str(db_error)}")
            
            return {
                'success': False,
                'document_id': document_id,
                'status': 'failed',
                'error': str(e),
                'rollback_stats': rollback_stats,
                'transaction_summary': transaction.get_summary()
            }


# 全局服务实例
vectorize_service_v2 = VectorizeServiceV2()
