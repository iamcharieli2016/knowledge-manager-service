"""
混合召回服务
融合向量召回和BM25召回的结果
"""
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.recall.vector_recall import (
    vector_recall_service,
    VectorRecallResult
)
from app.services.recall.bm25_recall import (
    bm25_recall_service,
    BM25RecallResult
)


@dataclass
class HybridRecallResult:
    """混合召回结果"""
    document_id: int
    chunk_index: int
    content: str
    final_score: float  # 融合后的最终分数
    vector_score: Optional[float] = None  # 向量召回分数
    bm25_score: Optional[float] = None  # BM25分数
    rrf_score: Optional[float] = None  # RRF分数
    metadata: Dict[str, Any] = None
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'document_id': self.document_id,
            'chunk_index': self.chunk_index,
            'content': self.content,
            'final_score': self.final_score,
            'vector_score': self.vector_score,
            'bm25_score': self.bm25_score,
            'rrf_score': self.rrf_score,
            'metadata': self.metadata or {}
        }


class HybridRecallService:
    """混合召回服务"""
    
    def __init__(self):
        self.vector_service = vector_recall_service
        self.bm25_service = bm25_recall_service
    
    async def recall(
        self,
        query: str,
        db: AsyncSession,
        top_k: int = 20,
        vector_top_k: int = 100,
        bm25_top_k: int = 50,
        vector_weight: float = 0.6,
        bm25_weight: float = 0.4,
        fusion_method: str = "rrf",
        rrf_k: int = 60,
        min_score: float = 0.0,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[HybridRecallResult]:
        """
        混合召回
        
        Args:
            query: 查询文本
            db: 数据库会话
            top_k: 最终返回结果数量
            vector_top_k: 向量召回数量
            bm25_top_k: BM25召回数量
            vector_weight: 向量权重（仅用于weighted融合）
            bm25_weight: BM25权重（仅用于weighted融合）
            fusion_method: 融合方法 ("rrf", "weighted", "max")
                - rrf: Reciprocal Rank Fusion（推荐）
                - weighted: 加权平均
                - max: 取最大分数
            rrf_k: RRF参数（默认60）
            min_score: 最小分数阈值
            filters: 过滤条件
            
        Returns:
            混合召回结果列表
        """
        try:
            logger.info(
                f"混合召回: query='{query[:50]}...', "
                f"method={fusion_method}, top_k={top_k}"
            )
            
            # 1. 向量召回
            logger.debug("执行向量召回...")
            vector_results = await self.vector_service.recall(
                query=query,
                db=db,
                top_k=vector_top_k,
                min_score=0.0,  # 先不过滤，后面统一过滤
                filters=filters
            )
            
            logger.debug(f"向量召回: {len(vector_results)}个结果")
            
            # 2. BM25召回
            logger.debug("执行BM25召回...")
            
            # 如果有document_ids过滤，提取出来
            document_ids = None
            if filters and 'document_id' in filters:
                doc_id_filter = filters['document_id']
                if isinstance(doc_id_filter, list):
                    document_ids = doc_id_filter
                else:
                    document_ids = [doc_id_filter]
            
            bm25_results = await self.bm25_service.recall(
                query=query,
                db=db,
                top_k=bm25_top_k,
                min_score=0.0,
                document_ids=document_ids
            )
            
            logger.debug(f"BM25召回: {len(bm25_results)}个结果")
            
            # 3. 融合结果
            if fusion_method == "rrf":
                hybrid_results = self._fusion_rrf(
                    vector_results,
                    bm25_results,
                    k=rrf_k
                )
            elif fusion_method == "weighted":
                hybrid_results = self._fusion_weighted(
                    vector_results,
                    bm25_results,
                    vector_weight=vector_weight,
                    bm25_weight=bm25_weight
                )
            elif fusion_method == "max":
                hybrid_results = self._fusion_max(
                    vector_results,
                    bm25_results
                )
            else:
                raise ValueError(f"不支持的融合方法: {fusion_method}")
            
            # 4. 过滤低分结果
            hybrid_results = [
                r for r in hybrid_results
                if r.final_score >= min_score
            ]
            
            # 5. 排序并取top-k
            hybrid_results.sort(key=lambda x: x.final_score, reverse=True)
            hybrid_results = hybrid_results[:top_k]
            
            logger.info(
                f"混合召回完成: {len(hybrid_results)}个结果 "
                f"(平均分数: {sum(r.final_score for r in hybrid_results) / len(hybrid_results):.3f})"
                if hybrid_results else "混合召回完成: 无结果"
            )
            
            return hybrid_results
            
        except Exception as e:
            logger.error(f"混合召回失败: {str(e)}")
            raise
    
    def _fusion_rrf(
        self,
        vector_results: List[VectorRecallResult],
        bm25_results: List[BM25RecallResult],
        k: int = 60
    ) -> List[HybridRecallResult]:
        """
        RRF（Reciprocal Rank Fusion）融合
        公式: score = sum(1 / (k + rank))
        
        Args:
            vector_results: 向量召回结果
            bm25_results: BM25召回结果
            k: RRF参数（通常设为60）
            
        Returns:
            融合后的结果
        """
        # 创建文档ID到结果的映射
        results_map = {}
        
        # 处理向量结果
        for rank, result in enumerate(vector_results, 1):
            key = (result.document_id, result.chunk_index)
            if key not in results_map:
                results_map[key] = {
                    'document_id': result.document_id,
                    'chunk_index': result.chunk_index,
                    'content': result.content,
                    'metadata': result.metadata,
                    'vector_score': result.score,
                    'vector_rank': rank,
                    'bm25_score': None,
                    'bm25_rank': None
                }
            else:
                results_map[key]['vector_score'] = result.score
                results_map[key]['vector_rank'] = rank
        
        # 处理BM25结果
        for rank, result in enumerate(bm25_results, 1):
            key = (result.document_id, result.chunk_index)
            if key not in results_map:
                results_map[key] = {
                    'document_id': result.document_id,
                    'chunk_index': result.chunk_index,
                    'content': result.content,
                    'metadata': result.metadata,
                    'vector_score': None,
                    'vector_rank': None,
                    'bm25_score': result.score,
                    'bm25_rank': rank
                }
            else:
                results_map[key]['bm25_score'] = result.score
                results_map[key]['bm25_rank'] = rank
        
        # 计算RRF分数
        hybrid_results = []
        
        for data in results_map.values():
            rrf_score = 0.0
            
            # 向量召回贡献
            if data['vector_rank'] is not None:
                rrf_score += 1.0 / (k + data['vector_rank'])
            
            # BM25召回贡献
            if data['bm25_rank'] is not None:
                rrf_score += 1.0 / (k + data['bm25_rank'])
            
            result = HybridRecallResult(
                document_id=data['document_id'],
                chunk_index=data['chunk_index'],
                content=data['content'],
                final_score=rrf_score,
                vector_score=data['vector_score'],
                bm25_score=data['bm25_score'],
                rrf_score=rrf_score,
                metadata=data['metadata']
            )
            
            hybrid_results.append(result)
        
        return hybrid_results
    
    def _fusion_weighted(
        self,
        vector_results: List[VectorRecallResult],
        bm25_results: List[BM25RecallResult],
        vector_weight: float = 0.6,
        bm25_weight: float = 0.4
    ) -> List[HybridRecallResult]:
        """
        加权融合
        公式: score = vector_weight * norm(vector_score) + bm25_weight * norm(bm25_score)
        
        Args:
            vector_results: 向量召回结果
            bm25_results: BM25召回结果
            vector_weight: 向量权重
            bm25_weight: BM25权重
            
        Returns:
            融合后的结果
        """
        # 归一化分数
        if vector_results:
            max_vector_score = max(r.score for r in vector_results)
        else:
            max_vector_score = 1.0
        
        if bm25_results:
            max_bm25_score = max(r.score for r in bm25_results)
        else:
            max_bm25_score = 1.0
        
        # 创建映射
        results_map = {}
        
        # 向量结果
        for result in vector_results:
            key = (result.document_id, result.chunk_index)
            norm_score = result.score / max_vector_score if max_vector_score > 0 else 0
            results_map[key] = {
                'document_id': result.document_id,
                'chunk_index': result.chunk_index,
                'content': result.content,
                'metadata': result.metadata,
                'vector_score': result.score,
                'norm_vector_score': norm_score,
                'bm25_score': None,
                'norm_bm25_score': 0.0
            }
        
        # BM25结果
        for result in bm25_results:
            key = (result.document_id, result.chunk_index)
            norm_score = result.score / max_bm25_score if max_bm25_score > 0 else 0
            
            if key in results_map:
                results_map[key]['bm25_score'] = result.score
                results_map[key]['norm_bm25_score'] = norm_score
            else:
                results_map[key] = {
                    'document_id': result.document_id,
                    'chunk_index': result.chunk_index,
                    'content': result.content,
                    'metadata': result.metadata,
                    'vector_score': None,
                    'norm_vector_score': 0.0,
                    'bm25_score': result.score,
                    'norm_bm25_score': norm_score
                }
        
        # 计算加权分数
        hybrid_results = []
        
        for data in results_map.values():
            weighted_score = (
                vector_weight * data['norm_vector_score'] +
                bm25_weight * data['norm_bm25_score']
            )
            
            result = HybridRecallResult(
                document_id=data['document_id'],
                chunk_index=data['chunk_index'],
                content=data['content'],
                final_score=weighted_score,
                vector_score=data['vector_score'],
                bm25_score=data['bm25_score'],
                metadata=data['metadata']
            )
            
            hybrid_results.append(result)
        
        return hybrid_results
    
    def _fusion_max(
        self,
        vector_results: List[VectorRecallResult],
        bm25_results: List[BM25RecallResult]
    ) -> List[HybridRecallResult]:
        """
        最大值融合
        取两个召回方法中的最大分数
        
        Args:
            vector_results: 向量召回结果
            bm25_results: BM25召回结果
            
        Returns:
            融合后的结果
        """
        # 归一化分数到[0, 1]
        if vector_results:
            max_vector_score = max(r.score for r in vector_results)
        else:
            max_vector_score = 1.0
        
        if bm25_results:
            max_bm25_score = max(r.score for r in bm25_results)
        else:
            max_bm25_score = 1.0
        
        # 创建映射
        results_map = {}
        
        # 向量结果
        for result in vector_results:
            key = (result.document_id, result.chunk_index)
            norm_score = result.score / max_vector_score if max_vector_score > 0 else 0
            results_map[key] = {
                'document_id': result.document_id,
                'chunk_index': result.chunk_index,
                'content': result.content,
                'metadata': result.metadata,
                'vector_score': result.score,
                'norm_vector_score': norm_score,
                'bm25_score': None,
                'norm_bm25_score': 0.0
            }
        
        # BM25结果
        for result in bm25_results:
            key = (result.document_id, result.chunk_index)
            norm_score = result.score / max_bm25_score if max_bm25_score > 0 else 0
            
            if key in results_map:
                results_map[key]['bm25_score'] = result.score
                results_map[key]['norm_bm25_score'] = norm_score
            else:
                results_map[key] = {
                    'document_id': result.document_id,
                    'chunk_index': result.chunk_index,
                    'content': result.content,
                    'metadata': result.metadata,
                    'vector_score': None,
                    'norm_vector_score': 0.0,
                    'bm25_score': result.score,
                    'norm_bm25_score': norm_score
                }
        
        # 取最大分数
        hybrid_results = []
        
        for data in results_map.values():
            max_score = max(data['norm_vector_score'], data['norm_bm25_score'])
            
            result = HybridRecallResult(
                document_id=data['document_id'],
                chunk_index=data['chunk_index'],
                content=data['content'],
                final_score=max_score,
                vector_score=data['vector_score'],
                bm25_score=data['bm25_score'],
                metadata=data['metadata']
            )
            
            hybrid_results.append(result)
        
        return hybrid_results


# 全局服务实例
hybrid_recall_service = HybridRecallService()
