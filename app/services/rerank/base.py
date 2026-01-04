"""
Rerank服务基类
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any


class BaseRerankClient(ABC):
    """Rerank客户端基类"""
    
    @abstractmethod
    async def rerank(
        self, 
        query: str, 
        documents: List[str],
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        重排序文档
        
        Args:
            query: 查询文本
            documents: 文档列表
            top_k: 返回top k个结果
            
        Returns:
            List[Dict]: 重排序结果，包含index和score
            格式: [{"index": 0, "score": 0.95, "text": "..."}, ...]
        """
        pass
