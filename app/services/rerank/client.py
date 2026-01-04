"""
Rerank客户端集合
支持: 通义千问, Jina
"""
from typing import List, Dict, Any
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
from loguru import logger
from app.services.rerank.base import BaseRerankClient
from app.core.config import settings


class QwenRerankClient(BaseRerankClient):
    """通义千问 Rerank客户端"""
    
    def __init__(self):
        self.api_key = settings.RERANK_API_KEY or settings.QWEN_API_KEY
        self.model = settings.RERANK_MODEL
        self.api_base = "https://dashscope.aliyuncs.com/api/v1/services/rerank"
        self.timeout = 30
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def rerank(
        self, 
        query: str, 
        documents: List[str],
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        重排序文档（带重试）
        
        Args:
            query: 查询文本
            documents: 文档列表
            top_k: 返回top k个结果
            
        Returns:
            List[Dict]: 重排序结果
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.api_base}/text-rerank",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "input": {
                            "query": query,
                            "documents": documents
                        },
                        "parameters": {
                            "return_documents": True,
                            "top_n": top_k
                        }
                    }
                )
                
                if response.status_code != 200:
                    logger.error(f"通义千问 Rerank API调用失败: {response.status_code} - {response.text}")
                    raise Exception(f"API调用失败: {response.status_code}")
                
                result = response.json()
                # 通义千问返回格式: {"output": {"results": [{"index": 0, "relevance_score": 0.95, "document": "..."}, ...]}}
                results = []
                for item in result["output"]["results"]:
                    results.append({
                        "index": item["index"],
                        "score": item["relevance_score"],
                        "text": item.get("document", documents[item["index"]])
                    })
                
                logger.info(f"Rerank成功: 输入{len(documents)}条，返回{len(results)}条")
                return results
                
        except Exception as e:
            logger.error(f"Rerank失败: {e}")
            raise


class JinaRerankClient(BaseRerankClient):
    """Jina Rerank客户端"""
    
    def __init__(self):
        self.api_key = settings.RERANK_API_KEY
        self.model = "jina-reranker-v1-base-en"
        self.api_base = "https://api.jina.ai/v1"
        self.timeout = 30
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def rerank(
        self, 
        query: str, 
        documents: List[str],
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        重排序文档（带重试）
        
        Args:
            query: 查询文本
            documents: 文档列表
            top_k: 返回top k个结果
            
        Returns:
            List[Dict]: 重排序结果
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.api_base}/rerank",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "query": query,
                        "documents": documents,
                        "top_n": top_k
                    }
                )
                
                if response.status_code != 200:
                    logger.error(f"Jina Rerank API调用失败: {response.status_code} - {response.text}")
                    raise Exception(f"API调用失败: {response.status_code}")
                
                result = response.json()
                # Jina返回格式: {"results": [{"index": 0, "relevance_score": 0.95, "document": {"text": "..."}}, ...]}
                results = []
                for item in result["results"]:
                    results.append({
                        "index": item["index"],
                        "score": item["relevance_score"],
                        "text": item["document"]["text"]
                    })
                
                logger.info(f"Rerank成功: 输入{len(documents)}条，返回{len(results)}条")
                return results
                
        except Exception as e:
            logger.error(f"Rerank失败: {e}")
            raise


def get_rerank_client() -> BaseRerankClient:
    """获取Rerank客户端实例"""
    provider = settings.RERANK_PROVIDER.lower()
    
    if provider == "qwen":
        return QwenRerankClient()
    elif provider == "jina":
        return JinaRerankClient()
    else:
        raise ValueError(f"不支持的rerank provider: {provider}")


# 创建全局实例
rerank_client = get_rerank_client()
