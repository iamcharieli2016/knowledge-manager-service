"""
通义千问(Qwen) Embedding客户端
阿里云DashScope API
"""
from typing import List
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
from loguru import logger

from app.services.embedding.base import BaseEmbeddingClient
from app.services.embedding.registry import registry
from app.core.config import settings


@registry.register('qwen')
class QwenEmbeddingClient(BaseEmbeddingClient):
    """
    通义千问 Embedding客户端
    
    模型: text-embedding-v3
    维度: 1024
    文档: https://help.aliyun.com/zh/dashscope/developer-reference/text-embedding-api-details
    """
    
    def __init__(self):
        self.api_key = settings.QWEN_API_KEY
        self.model = settings.EMBEDDING_MODEL
        self.api_base = "https://dashscope.aliyuncs.com/api/v1/services/embeddings/text-embedding/text-embedding"
        self.timeout = 30
        
        if not self.api_key:
            raise ValueError("QWEN_API_KEY未配置，请在.env文件中设置")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def embed_text(self, text: str) -> List[float]:
        """单文本向量化（带重试）"""
        results = await self.embed_texts([text])
        return results[0] if results else []
    
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        批量文本向量化（自动分批）
        
        Args:
            texts: 文本列表
            
        Returns:
            List[List[float]]: 向量列表
        """
        # 通义千问API限制：每批最多10个文本
        BATCH_SIZE = 10
        
        if len(texts) <= BATCH_SIZE:
            # 单批处理
            return await self._embed_batch(texts)
        
        # 分批处理
        logger.info(f"文本数量({len(texts)})超过API限制，分批处理...")
        all_embeddings = []
        
        for i in range(0, len(texts), BATCH_SIZE):
            batch = texts[i:i + BATCH_SIZE]
            batch_num = i // BATCH_SIZE + 1
            total_batches = (len(texts) + BATCH_SIZE - 1) // BATCH_SIZE
            
            logger.info(f"处理第 {batch_num}/{total_batches} 批，包含 {len(batch)} 个文本")
            
            batch_embeddings = await self._embed_batch(batch)
            all_embeddings.extend(batch_embeddings)
        
        logger.info(f"所有批次处理完成: 共{len(all_embeddings)}条向量")
        return all_embeddings
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def _embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        单批文本向量化（带重试）
        
        Args:
            texts: 文本列表（不超过10个）
            
        Returns:
            List[List[float]]: 向量列表
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    self.api_base,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "input": {
                            "texts": texts
                        }
                    }
                )
                
                if response.status_code != 200:
                    logger.error(f"通义千问 API调用失败: {response.status_code} - {response.text}")
                    raise Exception(f"API调用失败: {response.status_code}")
                
                result = response.json()
                # 通义千问返回格式: {"output": {"embeddings": [{"embedding": [...], "text_index": 0}, ...]}}
                embeddings = [item["embedding"] for item in result["output"]["embeddings"]]
                
                logger.info(f"批次向量化成功: {len(embeddings)}条文本")
                return embeddings
                
        except Exception as e:
            logger.error(f"批次向量化失败: {e}")
            raise
