"""
Embedding客户端注册中心
支持自动发现和注册客户端，实现插件式架构
"""
from typing import Dict, Type, Optional
from loguru import logger
from app.services.embedding.base import BaseEmbeddingClient


class EmbeddingClientRegistry:
    """Embedding客户端注册表"""
    
    _clients: Dict[str, Type[BaseEmbeddingClient]] = {}
    
    @classmethod
    def register(cls, name: str):
        """
        注册装饰器
        
        用法:
        @EmbeddingClientRegistry.register('qwen')
        class QwenEmbeddingClient(BaseEmbeddingClient):
            ...
        """
        def decorator(client_class: Type[BaseEmbeddingClient]):
            if not issubclass(client_class, BaseEmbeddingClient):
                raise TypeError(f"{client_class.__name__} must inherit from BaseEmbeddingClient")
            
            cls._clients[name.lower()] = client_class
            logger.info(f"已注册embedding客户端: {name} -> {client_class.__name__}")
            return client_class
        
        return decorator
    
    @classmethod
    def get_client_class(cls, name: str) -> Optional[Type[BaseEmbeddingClient]]:
        """获取客户端类"""
        return cls._clients.get(name.lower())
    
    @classmethod
    def list_clients(cls) -> Dict[str, Type[BaseEmbeddingClient]]:
        """列出所有已注册的客户端"""
        return cls._clients.copy()
    
    @classmethod
    def is_registered(cls, name: str) -> bool:
        """检查客户端是否已注册"""
        return name.lower() in cls._clients


# 全局注册表实例
registry = EmbeddingClientRegistry()
