"""
Milvus向量数据库客户端
"""
from typing import List, Dict, Any, Optional
from pymilvus import (
    connections,
    Collection,
    CollectionSchema,
    FieldSchema,
    DataType,
    utility
)
from loguru import logger
from app.core.config import settings


class MilvusClient:
    """Milvus客户端封装"""
    
    def __init__(self):
        self.host = settings.MILVUS_HOST
        self.port = settings.MILVUS_PORT
        self.collection_name = settings.MILVUS_COLLECTION_NAME
        self.dimension = settings.MILVUS_DIMENSION
        self.collection: Optional[Collection] = None
        self._connected = False
        # 不在初始化时连接，改为延迟连接
    
    def ensure_connected(self):
        """确保已连接到Milvus（延迟连接）"""
        if self._connected:
            return
        
        try:
            connections.connect(
                alias="default",
                host=self.host,
                port=self.port,
                timeout=10
            )
            logger.info(f"Milvus连接成功: {self.host}:{self.port}")
            self._ensure_collection()
            self._connected = True
        except Exception as e:
            logger.error(f"Milvus连接失败: {e}")
            raise
    
    def _connect(self):
        """连接到Milvus（向后兼容）"""
        self.ensure_connected()
    
    def _ensure_collection(self):
        """确保collection存在"""
        if utility.has_collection(self.collection_name):
            self.collection = Collection(self.collection_name)
            logger.info(f"加载已存在的collection: {self.collection_name}")
        else:
            self._create_collection()
    
    def _create_collection(self):
        """创建collection"""
        # 定义字段
        fields = [
            FieldSchema(
                name="id",
                dtype=DataType.INT64,
                is_primary=True,
                auto_id=True
            ),
            FieldSchema(
                name="document_id",
                dtype=DataType.INT64
            ),
            FieldSchema(
                name="chunk_id",
                dtype=DataType.INT64
            ),
            FieldSchema(
                name="vector",
                dtype=DataType.FLOAT_VECTOR,
                dim=self.dimension
            )
        ]
        
        # 创建schema
        schema = CollectionSchema(
            fields=fields,
            description="文档向量存储"
        )
        
        # 创建collection
        self.collection = Collection(
            name=self.collection_name,
            schema=schema
        )
        
        # 创建索引
        index_params = {
            "metric_type": "COSINE",
            "index_type": "IVF_FLAT",
            "params": {"nlist": 1024}
        }
        self.collection.create_index(
            field_name="vector",
            index_params=index_params
        )
        
        logger.info(f"创建collection成功: {self.collection_name}")
    
    async def insert(
        self,
        document_ids: List[int],
        chunk_ids: List[int],
        vectors: List[List[float]]
    ) -> List[int]:
        """
        插入向量（自动生成ID）
        
        Args:
            document_ids: 文档ID列表
            chunk_ids: 分块ID列表
            vectors: 向量列表
            
        Returns:
            List[int]: 插入的向量ID列表
        """
        self.ensure_connected()
        try:
            entities = [
                document_ids,
                chunk_ids,
                vectors
            ]
            
            result = self.collection.insert(entities)
            self.collection.flush()
            
            logger.info(f"向量插入成功: {len(vectors)}条")
            return result.primary_keys
        except Exception as e:
            logger.error(f"向量插入失败: {e}")
            raise
    
    async def insert_with_ids(
        self,
        ids: List[int],
        document_ids: List[int],
        chunk_ids: List[int],
        vectors: List[List[float]]
    ) -> List[int]:
        """
        插入向量（使用指定的ID）
        
        Args:
            ids: 向量ID列表（雪花算法生成的chunk_id）
            document_ids: 文档ID列表
            chunk_ids: 分块索引列表
            vectors: 向量列表
            
        Returns:
            List[int]: 插入的向量ID列表（即传入的ids）
        """
        self.ensure_connected()
        try:
            # Milvus entities的顺序必须与schema定义一致
            # Schema: id, document_id, chunk_id, vector
            entities = [
                ids,  # 使用我们指定的ID
                document_ids,
                chunk_ids,
                vectors
            ]
            
            result = self.collection.insert(entities)
            self.collection.flush()
            
            logger.info(f"向量插入成功（使用指定ID）: {len(vectors)}条, IDs: {ids[:3]}...")
            return ids  # 返回我们指定的IDs
        except Exception as e:
            logger.error(f"向量插入失败: {e}")
            raise
    
    async def delete_by_ids(self, ids: List[int]) -> int:
        """
        根据ID列表删除向量
        
        Args:
            ids: 要删除的向量ID列表
            
        Returns:
            删除的数量
        """
        self.ensure_connected()
        try:
            if not ids:
                return 0
            
            # 构建删除表达式
            ids_str = ','.join(map(str, ids))
            expr = f"id in [{ids_str}]"
            
            result = self.collection.delete(expr)
            self.collection.flush()
            
            deleted_count = len(ids)
            logger.info(f"向量删除成功: {deleted_count}条")
            return deleted_count
        except Exception as e:
            logger.error(f"向量删除失败: {e}")
            raise
    
    async def search(
        self,
        query_vector: List[float],
        top_k: int = 10,
        filters: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        向量检索
        
        Args:
            query_vector: 查询向量
            top_k: 返回结果数量
            filters: 过滤条件
            
        Returns:
            List[Dict]: 检索结果
        """
        self.ensure_connected()
        try:
            # 加载collection到内存
            self.collection.load()
            
            # 搜索参数
            search_params = {
                "metric_type": "COSINE",
                "params": {"nprobe": 10}
            }
            
            # 执行搜索
            results = self.collection.search(
                data=[query_vector],
                anns_field="vector",
                param=search_params,
                limit=top_k,
                expr=filters,
                output_fields=["document_id", "chunk_id"]
            )
            
            # 格式化结果
            formatted_results = []
            for hits in results:
                for hit in hits:
                    formatted_results.append({
                        "vector_id": hit.id,
                        "document_id": hit.entity.get("document_id"),
                        "chunk_id": hit.entity.get("chunk_id"),
                        "score": hit.score
                    })
            
            logger.info(f"向量检索成功: 返回{len(formatted_results)}条结果")
            return formatted_results
        except Exception as e:
            logger.error(f"向量检索失败: {e}")
            raise
    
    async def delete_by_document_id(self, document_id: int) -> bool:
        """
        删除指定文档的所有向量
        
        Args:
            document_id: 文档ID
            
        Returns:
            bool: 是否成功
        """
        self.ensure_connected()
        try:
            expr = f"document_id == {document_id}"
            self.collection.delete(expr)
            self.collection.flush()
            logger.info(f"删除文档向量成功: document_id={document_id}")
            return True
        except Exception as e:
            logger.error(f"删除文档向量失败: {e}")
            return False
    
    def close(self):
        """关闭连接"""
        connections.disconnect("default")
        logger.info("Milvus连接已关闭")


# 创建全局Milvus客户端实例
milvus_client = MilvusClient()
