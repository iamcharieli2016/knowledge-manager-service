"""
BM25关键词召回服务
基于词频统计的传统检索方法
"""
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
import jieba
from loguru import logger
from rank_bm25 import BM25Okapi
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.document import DocumentChunk


@dataclass
class BM25RecallResult:
    """BM25召回结果"""
    document_id: int
    chunk_index: int
    content: str
    score: float
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'document_id': self.document_id,
            'chunk_index': self.chunk_index,
            'content': self.content,
            'score': self.score,
            'metadata': self.metadata
        }


class BM25RecallService:
    """BM25召回服务"""
    
    def __init__(self):
        self.bm25_index = None  # BM25索引（内存中）
        self.chunks_data = []  # 分块数据
        self.is_indexed = False  # 是否已建立索引
    
    async def build_index(
        self,
        db: AsyncSession,
        document_ids: Optional[List[int]] = None
    ):
        """
        构建BM25索引
        
        Args:
            db: 数据库会话
            document_ids: 限制索引的文档ID（None表示索引所有文档）
        """
        try:
            logger.info("开始构建BM25索引...")
            
            # 1. 从数据库加载所有分块
            query = select(DocumentChunk)
            if document_ids:
                query = query.where(DocumentChunk.document_id.in_(document_ids))
            
            result = await db.execute(query)
            chunks = result.scalars().all()
            
            if not chunks:
                logger.warning("没有找到任何分块，索引为空")
                self.bm25_index = None
                self.chunks_data = []
                self.is_indexed = False
                return
            
            logger.info(f"加载了{len(chunks)}个分块")
            
            # 2. 分词处理
            tokenized_corpus = []
            self.chunks_data = []
            
            for chunk in chunks:
                # 中文分词
                tokens = list(jieba.cut_for_search(chunk.content))
                tokenized_corpus.append(tokens)
                
                # 保存分块数据
                self.chunks_data.append({
                    'document_id': chunk.document_id,
                    'chunk_index': chunk.chunk_index,
                    'content': chunk.content,
                    'metadata': chunk.chunk_metadata or {}
                })
            
            # 3. 构建BM25索引
            self.bm25_index = BM25Okapi(tokenized_corpus)
            self.is_indexed = True
            
            logger.info(f"BM25索引构建完成: {len(self.chunks_data)}个文档")
            
        except Exception as e:
            logger.error(f"构建BM25索引失败: {str(e)}")
            raise
    
    async def recall(
        self,
        query: str,
        db: AsyncSession,
        top_k: int = 50,
        min_score: float = 0.0,
        document_ids: Optional[List[int]] = None,
        auto_rebuild: bool = True
    ) -> List[BM25RecallResult]:
        """
        BM25召回
        
        Args:
            query: 查询文本
            db: 数据库会话
            top_k: 返回结果数量
            min_score: 最小分数阈值
            document_ids: 限制搜索的文档ID
            auto_rebuild: 如果索引不存在，是否自动构建
            
        Returns:
            召回结果列表
        """
        try:
            logger.info(f"BM25召回: query='{query[:50]}...', top_k={top_k}")
            
            # 1. 检查索引
            if not self.is_indexed:
                if auto_rebuild:
                    logger.info("索引不存在，自动构建...")
                    await self.build_index(db, document_ids)
                else:
                    logger.warning("BM25索引未构建")
                    return []
            
            if not self.bm25_index or not self.chunks_data:
                logger.warning("索引为空")
                return []
            
            # 2. 查询分词
            query_tokens = list(jieba.cut_for_search(query))
            logger.debug(f"查询分词: {query_tokens}")
            
            # 3. BM25检索
            scores = self.bm25_index.get_scores(query_tokens)
            
            # 4. 获取top-k结果
            # 创建(索引, 分数)元组列表
            scored_docs = [
                (idx, score) 
                for idx, score in enumerate(scores)
                if score >= min_score
            ]
            
            # 按分数降序排序
            scored_docs.sort(key=lambda x: x[1], reverse=True)
            
            # 取top-k
            top_docs = scored_docs[:top_k]
            
            # 5. 构建结果
            recall_results = []
            
            for idx, score in top_docs:
                chunk_data = self.chunks_data[idx]
                
                # 如果指定了document_ids，过滤结果
                if document_ids and chunk_data['document_id'] not in document_ids:
                    continue
                
                result = BM25RecallResult(
                    document_id=chunk_data['document_id'],
                    chunk_index=chunk_data['chunk_index'],
                    content=chunk_data['content'],
                    score=float(score),
                    metadata=chunk_data['metadata']
                )
                
                recall_results.append(result)
            
            logger.info(
                f"BM25召回完成: 召回{len(recall_results)}个结果 "
                f"(平均分数: {sum(r.score for r in recall_results) / len(recall_results):.2f})"
                if recall_results else "BM25召回完成: 无结果"
            )
            
            return recall_results
            
        except Exception as e:
            logger.error(f"BM25召回失败: {str(e)}")
            raise
    
    async def batch_recall(
        self,
        queries: List[str],
        db: AsyncSession,
        top_k: int = 50,
        min_score: float = 0.0,
        auto_rebuild: bool = True
    ) -> List[List[BM25RecallResult]]:
        """
        批量BM25召回
        
        Args:
            queries: 查询文本列表
            db: 数据库会话
            top_k: 每个查询返回结果数量
            min_score: 最小分数阈值
            auto_rebuild: 是否自动构建索引
            
        Returns:
            每个查询的召回结果列表
        """
        try:
            logger.info(f"批量BM25召回: {len(queries)}个查询")
            
            # 确保索引存在
            if not self.is_indexed and auto_rebuild:
                await self.build_index(db)
            
            # 批量召回
            all_results = []
            for query in queries:
                results = await self.recall(
                    query=query,
                    db=db,
                    top_k=top_k,
                    min_score=min_score,
                    auto_rebuild=False  # 已经构建过了
                )
                all_results.append(results)
            
            logger.info(
                f"批量BM25召回完成: 平均每查询"
                f"{sum(len(r) for r in all_results) / len(queries):.1f}个结果"
            )
            
            return all_results
            
        except Exception as e:
            logger.error(f"批量BM25召回失败: {str(e)}")
            raise
    
    def clear_index(self):
        """清空索引"""
        self.bm25_index = None
        self.chunks_data = []
        self.is_indexed = False
        logger.info("BM25索引已清空")
    
    async def update_index(
        self,
        db: AsyncSession,
        document_ids: Optional[List[int]] = None
    ):
        """
        更新索引
        
        Args:
            db: 数据库会话
            document_ids: 更新的文档ID
        """
        # 简单的实现：清空并重建
        # 更高效的实现可以增量更新
        self.clear_index()
        await self.build_index(db, document_ids)
    
    def get_index_stats(self) -> Dict[str, Any]:
        """
        获取索引统计信息
        
        Returns:
            统计信息
        """
        return {
            'is_indexed': self.is_indexed,
            'total_chunks': len(self.chunks_data),
            'index_type': 'BM25Okapi',
            'tokenizer': 'jieba'
        }


# 全局服务实例
bm25_recall_service = BM25RecallService()
