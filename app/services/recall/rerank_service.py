"""
Rerank重排序服务
对召回结果进行精排
"""
from typing import List, Dict, Any
from dataclasses import dataclass
from loguru import logger

from app.services.rerank.client import get_rerank_client
from app.services.recall.hybrid_recall import HybridRecallResult


@dataclass
class RerankResult:
    """重排序结果"""
    document_id: int
    chunk_index: int
    content: str
    rerank_score: float  # Rerank分数
    original_score: float  # 原始召回分数
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'document_id': self.document_id,
            'chunk_index': self.chunk_index,
            'content': self.content,
            'rerank_score': self.rerank_score,
            'original_score': self.original_score,
            'metadata': self.metadata
        }


class RerankService:
    """重排序服务"""
    
    def __init__(self):
        self.rerank_client = None  # 延迟初始化
    
    async def _get_rerank_client(self):
        """获取Rerank客户端（延迟初始化）"""
        if self.rerank_client is None:
            self.rerank_client = get_rerank_client()
        return self.rerank_client
    
    async def rerank(
        self,
        query: str,
        results: List[HybridRecallResult],
        top_k: int = 20
    ) -> List[RerankResult]:
        """
        对召回结果进行重排序
        
        Args:
            query: 查询文本
            results: 召回结果列表
            top_k: 返回的top-k结果
            
        Returns:
            重排序后的结果
        """
        try:
            if not results:
                logger.warning("召回结果为空，跳过重排序")
                return []
            
            logger.info(f"重排序: query='{query[:50]}...', 候选数={len(results)}, top_k={top_k}")
            
            # 1. 提取文档文本
            documents = [r.content for r in results]
            
            # 2. 调用Rerank API
            rerank_client = await self._get_rerank_client()
            rerank_response = await rerank_client.rerank(
                query=query,
                documents=documents,
                top_k=top_k
            )
            
            # 3. 构建重排序结果
            rerank_results = []
            
            for item in rerank_response:
                # item格式: {'index': int, 'relevance_score': float}
                index = item['index']
                relevance_score = item['relevance_score']
                
                original_result = results[index]
                
                rerank_result = RerankResult(
                    document_id=original_result.document_id,
                    chunk_index=original_result.chunk_index,
                    content=original_result.content,
                    rerank_score=relevance_score,
                    original_score=original_result.final_score,
                    metadata=original_result.metadata or {}
                )
                
                rerank_results.append(rerank_result)
            
            logger.info(
                f"重排序完成: {len(rerank_results)}个结果 "
                f"(平均Rerank分数: {sum(r.rerank_score for r in rerank_results) / len(rerank_results):.3f})"
                if rerank_results else "重排序完成: 无结果"
            )
            
            return rerank_results
            
        except Exception as e:
            logger.error(f"重排序失败: {str(e)}")
            # 如果Rerank失败，返回原始结果（降级处理）
            logger.warning("Rerank失败，返回原始召回结果")
            return [
                RerankResult(
                    document_id=r.document_id,
                    chunk_index=r.chunk_index,
                    content=r.content,
                    rerank_score=r.final_score,  # 使用原始分数
                    original_score=r.final_score,
                    metadata=r.metadata or {}
                )
                for r in results[:top_k]
            ]
    
    async def batch_rerank(
        self,
        queries: List[str],
        results_list: List[List[HybridRecallResult]],
        top_k: int = 20
    ) -> List[List[RerankResult]]:
        """
        批量重排序
        
        Args:
            queries: 查询文本列表
            results_list: 每个查询的召回结果列表
            top_k: 每个查询返回的top-k
            
        Returns:
            每个查询的重排序结果
        """
        try:
            logger.info(f"批量重排序: {len(queries)}个查询")
            
            all_rerank_results = []
            
            for query, results in zip(queries, results_list):
                rerank_results = await self.rerank(query, results, top_k)
                all_rerank_results.append(rerank_results)
            
            logger.info(
                f"批量重排序完成: 平均每查询"
                f"{sum(len(r) for r in all_rerank_results) / len(queries):.1f}个结果"
            )
            
            return all_rerank_results
            
        except Exception as e:
            logger.error(f"批量重排序失败: {str(e)}")
            raise


# 全局服务实例
rerank_service = RerankService()
