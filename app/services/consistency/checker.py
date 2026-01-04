"""
双库数据一致性检查和修复服务
"""
from typing import List, Dict, Tuple
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.models.document import Document, DocumentChunk
from app.utils.milvus_client import milvus_client


class ConsistencyChecker:
    """数据一致性检查器"""
    
    async def check_all(self, db: AsyncSession) -> Dict:
        """
        检查所有一致性问题
        
        Returns:
            检查结果统计
        """
        logger.info("开始一致性检查...")
        
        results = {
            'orphan_chunks': 0,  # PostgreSQL有但Milvus没有的chunk
            'orphan_vectors': 0,  # Milvus有但PostgreSQL没有的向量
            'missing_vector_id': 0,  # chunk有内容但vector_id为空
            'inconsistent_documents': []  # 不一致的文档列表
        }
        
        # 1. 检查孤立的chunk（PostgreSQL有但Milvus没有）
        orphan_chunks = await self._find_orphan_chunks(db)
        results['orphan_chunks'] = len(orphan_chunks)
        
        if orphan_chunks:
            logger.warning(f"发现{len(orphan_chunks)}个孤立chunk（PostgreSQL有但Milvus没有）")
            for chunk in orphan_chunks[:5]:  # 只显示前5个
                logger.warning(
                    f"  - document_id={chunk.document_id}, "
                    f"chunk_index={chunk.chunk_index}, "
                    f"vector_id={chunk.vector_id}"
                )
        
        # 2. 检查缺少vector_id的chunk
        chunks_without_vector_id = await self._find_chunks_without_vector_id(db)
        results['missing_vector_id'] = len(chunks_without_vector_id)
        
        if chunks_without_vector_id:
            logger.warning(f"发现{len(chunks_without_vector_id)}个chunk缺少vector_id")
        
        # 3. 统计不一致的文档
        inconsistent_docs = set()
        for chunk in orphan_chunks:
            inconsistent_docs.add(chunk.document_id)
        for chunk in chunks_without_vector_id:
            inconsistent_docs.add(chunk.document_id)
        
        results['inconsistent_documents'] = list(inconsistent_docs)
        
        logger.info(
            f"一致性检查完成: "
            f"孤立chunk={results['orphan_chunks']}, "
            f"缺失vector_id={results['missing_vector_id']}, "
            f"不一致文档={len(inconsistent_docs)}个"
        )
        
        return results
    
    async def repair(self, db: AsyncSession, dry_run: bool = True) -> Dict:
        """
        修复一致性问题
        
        Args:
            db: 数据库会话
            dry_run: 是否只是模拟运行（不实际修改）
            
        Returns:
            修复结果统计
        """
        logger.info(f"开始一致性修复 (dry_run={dry_run})...")
        
        results = {
            'chunks_deleted': 0,
            'documents_marked_failed': 0,
            'vectors_deleted': 0
        }
        
        # 1. 处理孤立的chunk
        orphan_chunks = await self._find_orphan_chunks(db)
        
        for chunk in orphan_chunks:
            if not dry_run:
                # 删除PostgreSQL中的孤立chunk
                await db.delete(chunk)
                results['chunks_deleted'] += 1
                logger.info(
                    f"删除孤立chunk: document_id={chunk.document_id}, "
                    f"chunk_index={chunk.chunk_index}"
                )
            else:
                logger.info(
                    f"[DRY RUN] 将删除孤立chunk: document_id={chunk.document_id}, "
                    f"chunk_index={chunk.chunk_index}"
                )
        
        # 2. 标记有问题的文档为失败状态
        orphan_doc_ids = set(chunk.document_id for chunk in orphan_chunks)
        for doc_id in orphan_doc_ids:
            document = await db.get(Document, doc_id)
            if document and document.is_vectorized:
                if not dry_run:
                    document.is_vectorized = False
                    document.status = "failed"
                    document.error_message = "数据不一致：向量已丢失"
                    results['documents_marked_failed'] += 1
                    logger.info(f"标记文档为失败: document_id={doc_id}")
                else:
                    logger.info(f"[DRY RUN] 将标记文档为失败: document_id={doc_id}")
        
        if not dry_run:
            await db.commit()
            logger.info("一致性修复完成并已提交")
        else:
            logger.info("[DRY RUN] 一致性修复模拟完成（未实际修改）")
        
        return results
    
    async def _find_orphan_chunks(self, db: AsyncSession) -> List[DocumentChunk]:
        """
        查找孤立的chunk记录（PostgreSQL有但Milvus没有）
        """
        # 查询所有有vector_id的chunk
        query = select(DocumentChunk).where(
            DocumentChunk.vector_id.isnot(None)
        )
        result = await db.execute(query)
        chunks = result.scalars().all()
        
        if not chunks:
            return []
        
        logger.info(f"检查{len(chunks)}个chunk的Milvus数据...")
        
        # 批量检查Milvus中是否存在这些向量
        orphan_chunks = []
        
        # 按document_id分组检查
        chunks_by_doc = {}
        for chunk in chunks:
            if chunk.document_id not in chunks_by_doc:
                chunks_by_doc[chunk.document_id] = []
            chunks_by_doc[chunk.document_id].append(chunk)
        
        for doc_id, doc_chunks in chunks_by_doc.items():
            try:
                # 尝试搜索这个文档的向量
                # 如果Milvus中存在，search会返回结果
                # 如果不存在，会返回空列表或抛出异常
                test_vector = [0.0] * 1024  # 使用零向量测试
                results = await milvus_client.search(
                    query_vector=test_vector,
                    top_k=1,
                    filters=f"document_id == {doc_id}"
                )
                
                # 如果返回空结果，说明这个文档的向量在Milvus中不存在
                if not results:
                    orphan_chunks.extend(doc_chunks)
                    logger.debug(
                        f"document_id={doc_id}的{len(doc_chunks)}个chunk在Milvus中不存在"
                    )
                    
            except Exception as e:
                # Milvus查询失败，可能是向量不存在
                logger.debug(f"检查document_id={doc_id}时出错: {e}")
                orphan_chunks.extend(doc_chunks)
        
        return orphan_chunks
    
    async def _find_chunks_without_vector_id(self, db: AsyncSession) -> List[DocumentChunk]:
        """
        查找缺少vector_id的chunk记录
        """
        query = select(DocumentChunk).where(
            DocumentChunk.vector_id.is_(None)
        )
        result = await db.execute(query)
        chunks = result.scalars().all()
        
        return list(chunks)


# 全局实例
consistency_checker = ConsistencyChecker()
