"""
召回服务模块
包括向量召回、BM25召回、混合召回和Rerank重排序
"""
from app.services.recall.vector_recall import (
    vector_recall_service,
    VectorRecallService,
    VectorRecallResult
)
from app.services.recall.bm25_recall import (
    bm25_recall_service,
    BM25RecallService,
    BM25RecallResult
)
from app.services.recall.hybrid_recall import (
    hybrid_recall_service,
    HybridRecallService,
    HybridRecallResult
)
from app.services.recall.rerank_service import (
    rerank_service,
    RerankService,
    RerankResult
)

__all__ = [
    # 向量召回
    'vector_recall_service',
    'VectorRecallService',
    'VectorRecallResult',
    
    # BM25召回
    'bm25_recall_service',
    'BM25RecallService',
    'BM25RecallResult',
    
    # 混合召回
    'hybrid_recall_service',
    'HybridRecallService',
    'HybridRecallResult',
    
    # Rerank重排序
    'rerank_service',
    'RerankService',
    'RerankResult',
]
