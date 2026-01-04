"""
召回测试API - 用于测试知识库检索效果
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from loguru import logger

from app.core.database.base import get_db
from app.services.recall.hybrid_recall import hybrid_recall_service
from app.schemas.document import RecallResult

router = APIRouter()


class RecallTestRequest(BaseModel):
    """召回测试请求"""
    query: str = Field(..., description="测试查询文本")
    folder_ids: Optional[list[int]] = Field(None, description="限定文件夹ID")
    top_k: int = Field(default=5, ge=1, le=50, description="返回结果数量")
    recall_strategy: str = Field(default="hybrid", description="召回策略: vector, bm25, hybrid")
    use_rerank: bool = Field(default=False, description="是否使用Rerank")
    rerank_model: Optional[str] = Field(None, description="Rerank模型")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "什么是机器学习？",
                "top_k": 5,
                "recall_strategy": "hybrid",
                "use_rerank": True
            }
        }


class RecallTestResponse(BaseModel):
    """召回测试响应"""
    query: str
    results: list[RecallResult]
    total: int
    took_ms: float
    strategy: str
    rerank_used: bool


@router.post("/test", response_model=RecallTestResponse)
async def test_recall(
    request: RecallTestRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    召回测试
    
    用于测试知识库的检索效果，支持：
    - 多种召回策略（向量、BM25、混合）
    - Rerank重排序
    - 文件夹过滤
    """
    try:
        import time
        start_time = time.time()
        
        logger.info(f"召回测试: query={request.query}, strategy={request.recall_strategy}")
        
        # 构建过滤条件
        filters = {}
        if request.folder_ids:
            filters['folder_id'] = request.folder_ids
        
        # 执行召回
        if request.recall_strategy == "vector":
            from app.services.recall.vector_recall import vector_recall_service
            recall_results = await vector_recall_service.recall(
                query=request.query,
                db=db,
                top_k=request.top_k,
                filters=filters
            )
        elif request.recall_strategy == "bm25":
            from app.services.recall.bm25_recall import bm25_recall_service
            # BM25使用document_ids参数而不是filters
            document_ids = None
            if filters and 'document_id' in filters:
                doc_id_filter = filters['document_id']
                document_ids = doc_id_filter if isinstance(doc_id_filter, list) else [doc_id_filter]
            
            recall_results = await bm25_recall_service.recall(
                query=request.query,
                db=db,
                top_k=request.top_k,
                document_ids=document_ids
            )
        else:  # hybrid
            recall_results = await hybrid_recall_service.recall(
                query=request.query,
                db=db,
                top_k=request.top_k,
                filters=filters
            )
        
        # Rerank（如果启用）
        if request.use_rerank and request.rerank_model:
            # TODO: 实现Rerank逻辑
            logger.info(f"使用Rerank模型: {request.rerank_model}")
        
        # 转换结果格式
        results = []
        for r in recall_results:
            # 兼容不同召回服务的score属性名
            score = getattr(r, 'final_score', None) or getattr(r, 'score', 0.0)
            results.append(RecallResult(
                document_id=r.document_id,
                chunk_id=r.chunk_index,
                content=r.content,
                score=score,
                metadata=r.metadata or {}
            ))
        
        took_ms = (time.time() - start_time) * 1000
        
        return RecallTestResponse(
            query=request.query,
            results=results,
            total=len(results),
            took_ms=round(took_ms, 2),
            strategy=request.recall_strategy,
            rerank_used=request.use_rerank
        )
        
    except Exception as e:
        logger.error(f"召回测试失败: {e}")
        raise HTTPException(status_code=500, detail=f"召回测试失败: {str(e)}")


@router.get("/strategies")
async def get_recall_strategies():
    """获取可用的召回策略"""
    return {
        "strategies": [
            {
                "value": "vector",
                "label": "向量检索",
                "description": "基于语义相似度的向量检索"
            },
            {
                "value": "bm25",
                "label": "关键词检索",
                "description": "基于BM25算法的全文检索"
            },
            {
                "value": "hybrid",
                "label": "混合检索",
                "description": "结合向量和关键词的混合检索"
            }
        ],
        "rerank_models": [
            {
                "value": "qwen-rerank",
                "label": "Qwen Rerank",
                "description": "通义千问重排序模型"
            }
        ]
    }
