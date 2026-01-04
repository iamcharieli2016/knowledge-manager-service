"""
Embedding客户端工厂
负责根据配置动态创建客户端实例
"""
from typing import Optional
from loguru import logger
from app.services.embedding.base import BaseEmbeddingClient
from app.services.embedding.registry import registry
from app.core.config import settings


class EmbeddingClientFactory:
    """Embedding客户端工厂"""
    
    _instance: Optional[BaseEmbeddingClient] = None
    _current_provider: Optional[str] = None
    
    @classmethod
    def create_client(cls, provider: Optional[str] = None) -> BaseEmbeddingClient:
        """
        创建客户端实例
        
        Args:
            provider: 客户端provider名称，默认使用配置中的EMBEDDING_PROVIDER
            
        Returns:
            BaseEmbeddingClient实例
            
        Raises:
            ValueError: 当provider未注册时
        """
        if provider is None:
            provider = settings.EMBEDDING_PROVIDER
        
        provider = provider.lower()
        
        # 检查是否已注册
        if not registry.is_registered(provider):
            available = ', '.join(registry.list_clients().keys())
            raise ValueError(
                f"Embedding provider '{provider}' 未注册。\n"
                f"可用的provider: {available}\n"
                f"请检查配置或添加对应的客户端实现。"
            )
        
        # 获取客户端类并实例化
        client_class = registry.get_client_class(provider)
        client = client_class()
        
        logger.info(f"创建embedding客户端: {provider} -> {client_class.__name__}")
        return client
    
    @classmethod
    def get_client(cls, provider: Optional[str] = None) -> BaseEmbeddingClient:
        """
        获取客户端实例（单例模式）
        
        如果provider发生变化，会创建新实例
        """
        if provider is None:
            provider = settings.EMBEDDING_PROVIDER
        
        provider = provider.lower()
        
        # 如果provider变化或首次创建，重新创建实例
        if cls._instance is None or cls._current_provider != provider:
            cls._instance = cls.create_client(provider)
            cls._current_provider = provider
        
        return cls._instance
    
    @classmethod
    def list_available_providers(cls) -> list:
        """列出所有可用的provider"""
        return list(registry.list_clients().keys())


def get_embedding_client(provider: Optional[str] = None) -> BaseEmbeddingClient:
    """
    获取Embedding客户端（便捷函数）
    
    Args:
        provider: 可选的provider名称，默认使用配置
        
    Returns:
        BaseEmbeddingClient实例
    """
    return EmbeddingClientFactory.get_client(provider)
