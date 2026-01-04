"""
向量召回服务
基于Milvus向量数据库进行语义检索
"""
from typing import List, Dict, Optional, Any
from dataclasses import dataclass
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.services.embedding import get_embedding_client
from app.utils.milvus_client import milvus_client
from app.core.config import settings
from app.models.document import DocumentChunk


@dataclass
class VectorRecallResult:
    """向量召回结果"""
    document_id: int  # 文档ID
    chunk_index: int  # 分块索引
    content: str  # 分块内容
    score: float  # 相似度分数
    distance: float  # 向量距离
    metadata: Dict[str, Any]  # 元数据
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'document_id': self.document_id,
            'chunk_index': self.chunk_index,
            'content': self.content,
            'score': self.score,
            'distance': self.distance,
            'metadata': self.metadata
        }


class VectorRecallService:
    """向量召回服务"""
    
    def __init__(self):
        self.milvus = milvus_client
        self.embedding_client = None  # 延迟初始化
        self.collection_name = settings.MILVUS_COLLECTION_NAME
    
    async def _get_embedding_client(self):
        """获取Embedding客户端（延迟初始化）"""
        if self.embedding_client is None:
            self.embedding_client = get_embedding_client()
        return self.embedding_client
    
    async def recall(
        self,
        query: str,
        db: AsyncSession,
        top_k: int = 100,
        min_score: float = 0.0,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[VectorRecallResult]:
        """
        向量召回
        
        Args:
            query: 查询文本
            db: 数据库会话
            top_k: 返回结果数量
            min_score: 最小相似度分数阈值
            filters: 过滤条件（例如：{"document_id": 1}）
            
        Returns:
            召回结果列表
        """
        try:
            logger.info(f"向量召回: query='{query[:50]}...', top_k={top_k}")
            
            # 1. 生成查询向量
            embedding_client = await self._get_embedding_client()
            query_vector = await embedding_client.embed_text(query)
            
            logger.debug(f"查询向量生成完成: 维度={len(query_vector)}")
            
            # 2. 在Milvus中搜索
            search_params = {
                'metric_type': 'IP',  # 内积（Inner Product），适用于归一化向量
                'params': {'nprobe': 10}  # 搜索参数
            }
            
            # 分离过滤条件：Milvus支持的 vs PostgreSQL支持的
            milvus_filters = {}  # Milvus支持：document_id, chunk_id
            pg_filters = {}      # PostgreSQL支持：folder_id等
            
            MILVUS_FIELDS = {'document_id', 'chunk_id'}
            
            if filters:
                for key, value in filters.items():
                    if key in MILVUS_FIELDS:
                        milvus_filters[key] = value
                    else:
                        pg_filters[key] = value
            
            # 构建Milvus过滤表达式（只包含Milvus支持的字段）
            filter_expr = None
            if milvus_filters:
                filter_conditions = []
                for key, value in milvus_filters.items():
                    if isinstance(value, str):
                        filter_conditions.append(f'{key} == "{value}"')
                    elif isinstance(value, (int, float)):
                        filter_conditions.append(f'{key} == {value}')
                    elif isinstance(value, list):
                        # 支持IN查询
                        values_str = ', '.join(
                            f'"{v}"' if isinstance(v, str) else str(v) 
                            for v in value
                        )
                        filter_conditions.append(f'{key} in [{values_str}]')
                
                if filter_conditions:
                    filter_expr = ' && '.join(filter_conditions)
            
            logger.debug(f"Milvus过滤: {filter_expr}, PostgreSQL过滤: {pg_filters}")
            
            # 执行搜索
            results = await self.milvus.search(
                query_vector=query_vector,
                top_k=top_k,
                filters=filter_expr
            )
            
            # 3. 处理结果 - 从数据库查询完整信息
            recall_results = []
            
            if results:
                # 收集所有需要查询的document_id和chunk_id
                chunk_keys = [(r['document_id'], r['chunk_id']) for r in results]
                
                if chunk_keys:
                    # 批量查询document_chunks（应用PostgreSQL过滤）
                    stmt = select(DocumentChunk).where(
                        DocumentChunk.document_id.in_([k[0] for k in chunk_keys])
                    )
                    
                    # 应用PostgreSQL层面的过滤（如folder_id）
                    if pg_filters:
                        if 'folder_id' in pg_filters:
                            folder_ids = pg_filters['folder_id']
                            if isinstance(folder_ids, list):
                                stmt = stmt.where(DocumentChunk.folder_id.in_(folder_ids))
                            else:
                                stmt = stmt.where(DocumentChunk.folder_id == folder_ids)
                    
                    result = await db.execute(stmt)
                    chunks = result.scalars().all()
                    
                    # 创建映射：(document_id, chunk_id) -> chunk
                    chunk_map = {
                        (chunk.document_id, chunk.chunk_id): chunk 
                        for chunk in chunks
                    }
                    
                    # 组装结果
                    for milvus_result in results:
                        doc_id = milvus_result['document_id']
                        chunk_id = milvus_result['chunk_id']
                        score = milvus_result['score']
                        
                        # 过滤低分结果
                        if score < min_score:
                            continue
                        
                        # 从数据库获取chunk信息
                        chunk = chunk_map.get((doc_id, chunk_id))
                        if not chunk:
                            logger.warning(f"未找到chunk: document_id={doc_id}, chunk_id={chunk_id}")
                            continue
                        
                        result = VectorRecallResult(
                            document_id=doc_id,
                            chunk_index=chunk.chunk_index,
                            content=chunk.content,
                            score=score,
                            distance=1.0 - score,  # COSINE距离 = 1 - 相似度
                            metadata=chunk.chunk_metadata or {}
                        )
                        
                        recall_results.append(result)
            
            logger.info(
                f"向量召回完成: 召回{len(recall_results)}个结果 "
                f"(过滤前: {len(results)})"
            )
            
            return recall_results
            
        except Exception as e:
            logger.error(f"向量召回失败: {str(e)}")
            raise
    
    def _distance_to_score(self, distance: float) -> float:
        """
        将向量距离转换为相似度分数
        
        对于内积(IP)度量:
        - 距离范围通常是[-1, 1]（归一化向量）
        - 距离越大，相似度越高
        - 我们将其归一化到[0, 1]
        
        Args:
            distance: 向量距离
            
        Returns:
            相似度分数 [0, 1]
        """
        # 内积距离已经在[-1, 1]范围内
        # 转换为[0, 1]范围的分数
        score = (distance + 1) / 2
        return max(0.0, min(1.0, score))  # 确保在[0, 1]范围内
    
    async def batch_recall(
        self,
        queries: List[str],
        top_k: int = 100,
        min_score: float = 0.0,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[List[VectorRecallResult]]:
        """
        批量向量召回
        
        Args:
            queries: 查询文本列表
            top_k: 每个查询返回结果数量
            min_score: 最小相似度分数
            filters: 过滤条件
            
        Returns:
            每个查询的召回结果列表
        """
        try:
            logger.info(f"批量向量召回: {len(queries)}个查询")
            
            # 1. 批量生成查询向量
            embedding_client = await self._get_embedding_client()
            query_vectors = await embedding_client.embed_texts(queries)
            
            # 2. 批量搜索
            search_params = {
                'metric_type': 'IP',
                'params': {'nprobe': 10}
            }
            
            # 构建过滤表达式
            filter_expr = None
            if filters:
                filter_conditions = []
                for key, value in filters.items():
                    if isinstance(value, str):
                        filter_conditions.append(f'{key} == "{value}"')
                    elif isinstance(value, (int, float)):
                        filter_conditions.append(f'{key} == {value}')
                
                if filter_conditions:
                    filter_expr = ' && '.join(filter_conditions)
            
            # 批量搜索
            results_list = await self.milvus.search_vectors(
                collection_name=self.collection_name,
                query_vectors=query_vectors,
                limit=top_k,
                search_params=search_params,
                filter_expr=filter_expr,
                output_fields=['document_id', 'chunk_index', 'content', 'metadata']
            )
            
            # 3. 处理每个查询的结果
            all_recall_results = []
            
            for results in results_list:
                recall_results = []
                
                if results:
                    for hit in results:
                        distance = hit.distance
                        score = self._distance_to_score(distance)
                        
                        if score < min_score:
                            continue
                        
                        result = VectorRecallResult(
                            document_id=hit.entity.get('document_id'),
                            chunk_index=hit.entity.get('chunk_index'),
                            content=hit.entity.get('content'),
                            score=score,
                            distance=distance,
                            metadata=hit.entity.get('metadata', {})
                        )
                        
                        recall_results.append(result)
                
                all_recall_results.append(recall_results)
            
            if queries:
                avg_results = sum(len(r) for r in all_recall_results) / len(queries)
                logger.info(f"批量召回完成: 平均每查询{avg_results:.1f}个结果")
            else:
                logger.info("批量召回完成: 无查询")
            
            return all_recall_results
            
        except Exception as e:
            logger.error(f"批量向量召回失败: {str(e)}")
            raise
    
    async def recall_by_document(
        self,
        query: str,
        document_ids: List[int],
        top_k: int = 10
    ) -> List[VectorRecallResult]:
        """
        在指定文档中召回
        
        Args:
            query: 查询文本
            document_ids: 限制在这些文档中搜索
            top_k: 返回结果数量
            
        Returns:
            召回结果
        """
        filters = {'document_id': document_ids}
        return await self.recall(query, top_k=top_k, filters=filters)
    
    async def get_similar_chunks(
        self,
        document_id: int,
        chunk_index: int,
        top_k: int = 10
    ) -> List[VectorRecallResult]:
        """
        获取与指定分块相似的其他分块
        
        Args:
            document_id: 文档ID
            chunk_index: 分块索引
            top_k: 返回结果数量
            
        Returns:
            相似分块列表
        """
        try:
            # 1. 获取该分块的向量
            # 注意：这里需要从Milvus查询该分块
            filter_expr = f'document_id == {document_id} && chunk_index == {chunk_index}'
            
            chunk_results = await self.milvus.search_vectors(
                collection_name=self.collection_name,
                query_vectors=None,  # 不使用查询向量
                limit=1,
                filter_expr=filter_expr,
                output_fields=['vector']
            )
            
            if not chunk_results or not chunk_results[0]:
                logger.warning(f"未找到分块: document_id={document_id}, chunk_index={chunk_index}")
                return []
            
            # 获取向量
            chunk_vector = chunk_results[0][0].entity.get('vector')
            
            # 2. 使用该向量搜索相似分块
            search_params = {
                'metric_type': 'IP',
                'params': {'nprobe': 10}
            }
            
            # 排除自己
            filter_expr = f'!(document_id == {document_id} && chunk_index == {chunk_index})'
            
            results = await self.milvus.search_vectors(
                collection_name=self.collection_name,
                query_vectors=[chunk_vector],
                limit=top_k,
                search_params=search_params,
                filter_expr=filter_expr,
                output_fields=['document_id', 'chunk_index', 'content', 'metadata']
            )
            
            # 3. 处理结果
            recall_results = []
            
            if results and len(results) > 0:
                for hit in results[0]:
                    distance = hit.distance
                    score = self._distance_to_score(distance)
                    
                    result = VectorRecallResult(
                        document_id=hit.entity.get('document_id'),
                        chunk_index=hit.entity.get('chunk_index'),
                        content=hit.entity.get('content'),
                        score=score,
                        distance=distance,
                        metadata=hit.entity.get('metadata', {})
                    )
                    
                    recall_results.append(result)
            
            logger.info(f"相似分块召回完成: {len(recall_results)}个结果")
            return recall_results
            
        except Exception as e:
            logger.error(f"相似分块召回失败: {str(e)}")
            raise


# 全局服务实例
vector_recall_service = VectorRecallService()
