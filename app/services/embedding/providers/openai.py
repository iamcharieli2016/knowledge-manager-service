"""
OpenAI Embedding客户端
OpenAI API
"""
from typing import List
from tenacity import retry, stop_after_attempt, wait_exponential
from loguru import logger

from app.services.embedding.base import BaseEmbeddingClient
from app.services.embedding.registry import registry
from app.core.config import settings


@registry.register('openai')
class OpenAIEmbeddingClient(BaseEmbeddingClient):
    """
    OpenAI Embedding客户端
    
    模型: text-embedding-3-small, text-embedding-3-large
    文档: https://platform.openai.com/docs/guides/embeddings
    """
    
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.model = "text-embedding-3-small"
        self.timeout = 30
        
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY未配置，请在.env文件中设置")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def embed_text(self, text: str) -> List[float]:
        """单文本向量化"""
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=self.api_key)
            
            response = await client.embeddings.create(
                model=self.model,
                input=text
            )
            
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"OpenAI向量化失败: {e}")
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """批量文本向量化"""
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(api_key=self.api_key)
            
            response = await client.embeddings.create(
                model=self.model,
                input=texts
            )
            
            return [item.embedding for item in response.data]
        except Exception as e:
            logger.error(f"OpenAI向量化失败: {e}")
            raise
