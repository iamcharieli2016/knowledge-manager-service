"""
检索搜索API路由
"""
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.base import get_db
from app.services.recall.vector_recall import vector_recall_service
from app.services.recall.bm25_recall import bm25_recall_service
from app.services.recall.hybrid_recall import hybrid_recall_service
from app.services.recall.rerank_service import rerank_service

router = APIRouter()


class SearchRequest(BaseModel):
    """搜索请求"""
    query: str = Field(..., description="搜索查询文本", min_length=1)
    top_k: int = Field(default=10, description="返回结果数量", ge=1, le=100)
    min_score: float = Field(default=0.0, description="最小相似度分数", ge=0.0, le=1.0)
    document_ids: Optional[List[int]] = Field(default=None, description="限制搜索的文档ID列表")
    folder_ids: Optional[List[int]] = Field(default=None, description="限制搜索的文件夹ID列表")


class VectorSearchRequest(SearchRequest):
    """向量搜索请求"""
    pass


class HybridSearchRequest(SearchRequest):
    """混合搜索请求"""
    vector_top_k: int = Field(default=100, description="向量召回数量", ge=1, le=500)
    bm25_top_k: int = Field(default=50, description="BM25召回数量", ge=1, le=200)
    vector_weight: float = Field(default=0.6, description="向量权重", ge=0.0, le=1.0)
    bm25_weight: float = Field(default=0.4, description="BM25权重", ge=0.0, le=1.0)
    fusion_method: str = Field(default="rrf", description="融合方法: rrf, weighted, max")
    use_rerank: bool = Field(default=True, description="是否使用Rerank重排序")


class SearchResult(BaseModel):
    """搜索结果项"""
    document_id: int
    chunk_index: int
    content: str
    score: float
    metadata: Dict[str, Any] = {}


class SearchResponse(BaseModel):
    """搜索响应"""
    query: str
    results: List[SearchResult]
    total: int
    search_type: str  # "vector", "bm25", "hybrid"
    took_ms: float  # 搜索耗时（毫秒）


@router.post("/vector", response_model=SearchResponse, summary="向量搜索")
async def vector_search(
    request: VectorSearchRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    向量语义搜索
    
    基于向量相似度进行检索，适合语义理解场景。
    
    参数:
    - query: 搜索查询文本
    - top_k: 返回结果数量
    - min_score: 最小相似度分数阈值
    - document_ids: 限制搜索范围的文档ID列表（可选）
    """
    import time
    start_time = time.time()
    
    try:
        # 构建过滤条件
        filters = {}
        if request.document_ids:
            filters['document_id'] = request.document_ids
        if request.folder_ids:
            filters['folder_id'] = request.folder_ids
        
        # 执行向量召回
        results = await vector_recall_service.recall(
            query=request.query,
            db=db,
            top_k=request.top_k,
            min_score=request.min_score,
            filters=filters if filters else None
        )
        
        # 转换为响应格式
        search_results = [
            SearchResult(
                document_id=r.document_id,
                chunk_index=r.chunk_index,
                content=r.content,
                score=r.score,
                metadata=r.metadata
            )
            for r in results
        ]
        
        took_ms = (time.time() - start_time) * 1000
        
        return SearchResponse(
            query=request.query,
            results=search_results,
            total=len(search_results),
            search_type="vector",
            took_ms=took_ms
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"向量搜索失败: {str(e)}")


@router.post("/bm25", response_model=SearchResponse, summary="BM25关键词搜索")
async def bm25_search(
    request: SearchRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    BM25关键词搜索
    
    基于词频统计的传统检索方法，适合精确关键词匹配。
    
    参数:
    - query: 搜索查询文本
    - top_k: 返回结果数量
    - min_score: 最小BM25分数阈值
    - document_ids: 限制搜索范围的文档ID列表（可选）
    """
    import time
    start_time = time.time()
    
    try:
        # BM25暂不支持folder_ids过滤，仅使用document_ids
        # TODO: 后续可以先查询folder下的所有document_ids再传入
        results = await bm25_recall_service.recall(
            query=request.query,
            db=db,
            top_k=request.top_k,
            min_score=request.min_score,
            document_ids=request.document_ids
        )
        
        # 转换为响应格式
        search_results = [
            SearchResult(
                document_id=r.document_id,
                chunk_index=r.chunk_index,
                content=r.content,
                score=r.score,
                metadata=r.metadata
            )
            for r in results
        ]
        
        took_ms = (time.time() - start_time) * 1000
        
        return SearchResponse(
            query=request.query,
            results=search_results,
            total=len(search_results),
            search_type="bm25",
            took_ms=took_ms
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"BM25搜索失败: {str(e)}")


@router.post("/hybrid", response_model=SearchResponse, summary="混合搜索（推荐）")
async def hybrid_search(
    request: HybridSearchRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    混合搜索（推荐）
    
    结合向量召回和BM25召回，使用RRF/加权等方法融合，并可选使用Rerank重排序。
    这是最推荐的搜索方式，能够获得最佳的检索效果。
    
    参数:
    - query: 搜索查询文本
    - top_k: 最终返回结果数量
    - vector_top_k: 向量召回候选数量（默认100）
    - bm25_top_k: BM25召回候选数量（默认50）
    - fusion_method: 融合方法 (rrf/weighted/max，推荐rrf)
    - use_rerank: 是否使用Rerank重排序（默认True，强烈推荐）
    - vector_weight: 向量权重（仅weighted方法有效）
    - bm25_weight: BM25权重（仅weighted方法有效）
    """
    import time
    start_time = time.time()
    
    try:
        # 构建过滤条件
        filters = {}
        if request.document_ids:
            filters['document_id'] = request.document_ids
        if request.folder_ids:
            filters['folder_id'] = request.folder_ids
        
        # 执行混合召回
        hybrid_results = await hybrid_recall_service.recall(
            query=request.query,
            db=db,
            top_k=request.top_k * 2 if request.use_rerank else request.top_k,  # Rerank前多召回一些
            vector_top_k=request.vector_top_k,
            bm25_top_k=request.bm25_top_k,
            vector_weight=request.vector_weight,
            bm25_weight=request.bm25_weight,
            fusion_method=request.fusion_method,
            min_score=request.min_score,
            filters=filters
        )
        
        # 如果启用Rerank，进行重排序
        if request.use_rerank and hybrid_results:
            rerank_results = await rerank_service.rerank(
                query=request.query,
                results=hybrid_results,
                top_k=request.top_k
            )
            
            # 转换为响应格式
            search_results = [
                SearchResult(
                    document_id=r.document_id,
                    chunk_index=r.chunk_index,
                    content=r.content,
                    score=r.rerank_score,  # 使用Rerank分数
                    metadata={
                        **r.metadata,
                        'rerank_score': r.rerank_score,
                        'original_score': r.original_score
                    }
                )
                for r in rerank_results
            ]
        else:
            # 不使用Rerank，直接返回混合召回结果
            search_results = [
                SearchResult(
                    document_id=r.document_id,
                    chunk_index=r.chunk_index,
                    content=r.content,
                    score=r.final_score,
                    metadata={
                        **r.metadata,
                        'vector_score': r.vector_score,
                        'bm25_score': r.bm25_score
                    }
                )
                for r in hybrid_results[:request.top_k]
            ]
        
        took_ms = (time.time() - start_time) * 1000
        
        return SearchResponse(
            query=request.query,
            results=search_results,
            total=len(search_results),
            search_type=f"hybrid_{request.fusion_method}{'_rerank' if request.use_rerank else ''}",
            took_ms=took_ms
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"混合搜索失败: {str(e)}")


@router.post("/rebuild-bm25-index", summary="重建BM25索引")
async def rebuild_bm25_index(
    document_ids: Optional[List[int]] = Query(None, description="指定文档ID，为空则重建全部"),
    db: AsyncSession = Depends(get_db)
):
    """
    重建BM25索引
    
    当添加新文档或更新文档后，需要重建BM25索引以使其生效。
    
    参数:
    - document_ids: 指定要索引的文档ID列表（可选，为空则索引全部文档）
    """
    try:
        await bm25_recall_service.build_index(db, document_ids)
        
        stats = bm25_recall_service.get_index_stats()
        
        return {
            "message": "BM25索引重建成功",
            "stats": stats
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"重建索引失败: {str(e)}")


@router.get("/bm25-index-stats", summary="获取BM25索引统计")
async def get_bm25_index_stats():
    """
    获取BM25索引统计信息
    
    返回当前索引的状态、文档数量等信息。
    """
    stats = bm25_recall_service.get_index_stats()
    return stats
