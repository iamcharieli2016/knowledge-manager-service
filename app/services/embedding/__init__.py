"""
Embedding服务包
提供插件式的向量化客户端管理
"""
# 导入providers以触发自动注册
from app.services.embedding import providers  # noqa

# 导出公共接口
from app.services.embedding.base import BaseEmbeddingClient
from app.services.embedding.registry import registry
from app.services.embedding.factory import (
    get_embedding_client,
    EmbeddingClientFactory
)

__all__ = [
    'BaseEmbeddingClient',
    'registry',
    'get_embedding_client',
    'EmbeddingClientFactory',
]
