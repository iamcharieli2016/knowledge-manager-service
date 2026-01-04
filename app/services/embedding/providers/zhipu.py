"""
智谱AI(Zhipu) Embedding客户端
BigModel API
"""
from typing import List
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
from loguru import logger

from app.services.embedding.base import BaseEmbeddingClient
from app.services.embedding.registry import registry
from app.core.config import settings


@registry.register('zhipu')
class ZhipuEmbeddingClient(BaseEmbeddingClient):
    """
    智谱AI Embedding客户端
    
    模型: embedding-2
    文档: https://open.bigmodel.cn/dev/api#text_embedding
    """
    
    def __init__(self):
        self.api_key = settings.ZHIPU_API_KEY
        self.model = settings.EMBEDDING_MODEL
        self.api_base = "https://open.bigmodel.cn/api/paas/v4"
        self.timeout = 30
        
        if not self.api_key:
            raise ValueError("ZHIPU_API_KEY未配置，请在.env文件中设置")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def embed_text(self, text: str) -> List[float]:
        """单文本向量化（带重试）"""
        results = await self.embed_texts([text])
        return results[0] if results else []
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        批量文本向量化（带重试）
        
        Args:
            texts: 文本列表
            
        Returns:
            List[List[float]]: 向量列表
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.api_base}/embeddings",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "input": texts
                    }
                )
                
                if response.status_code != 200:
                    logger.error(f"智谱AI API调用失败: {response.status_code} - {response.text}")
                    raise Exception(f"API调用失败: {response.status_code}")
                
                result = response.json()
                embeddings = [item["embedding"] for item in result["data"]]
                
                logger.info(f"向量化成功: {len(embeddings)}条文本")
                return embeddings
                
        except Exception as e:
            logger.error(f"向量化失败: {e}")
            raise
