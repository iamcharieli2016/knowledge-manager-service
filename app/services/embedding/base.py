"""
Embedding服务基类
"""
from abc import ABC, abstractmethod
from typing import List


class BaseEmbeddingClient(ABC):
    """Embedding客户端基类"""
    
    @abstractmethod
    async def embed_text(self, text: str) -> List[float]:
        """
        单文本向量化
        
        Args:
            text: 输入文本
            
        Returns:
            List[float]: 向量
        """
        pass
    
    @abstractmethod
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        批量文本向量化
        
        Args:
            texts: 文本列表
            
        Returns:
            List[List[float]]: 向量列表
        """
        pass
