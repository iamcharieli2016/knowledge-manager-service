"""
文档管理API路由
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.base import get_db
from app.schemas.document import (
    DocumentResponse,
    DocumentListResponse,
    UploadResponse,
    ChunkConfig
)
from app.services.document.service import document_service
from app.tasks.document_tasks import vectorize_document_task

router = APIRouter()


@router.post("/upload", response_model=UploadResponse, summary="上传文档")
async def upload_document(
    file: UploadFile = File(..., description="要上传的文档文件"),
    auto_vectorize: bool = Query(True, description="是否自动向量化"),
    folder_id: Optional[int] = Query(None, description="所属文件夹ID"),
    # 分块配置
    chunk_size: Optional[int] = Query(None, description="分块大小"),
    chunk_overlap: Optional[int] = Query(None, description="分块重叠"),
    chunk_separator: Optional[str] = Query(None, description="分块分隔符"),
    # 检索配置
    enable_vector_search: Optional[bool] = Query(None, description="启用向量检索"),
    enable_rerank: Optional[bool] = Query(None, description="启用Rerank"),
    default_top_k: Optional[int] = Query(None, description="默认Top K"),
    score_threshold: Optional[float] = Query(None, description="分数阈值"),
    enable_fulltext: Optional[bool] = Query(None, description="启用全文检索"),
    db: AsyncSession = Depends(get_db)
):
    """
    上传文档文件
    
    支持的格式:
    - PDF (.pdf)
    - Word (.docx)
    - 文本 (.txt)
    - Markdown (.md)
    
    参数:
    - file: 文档文件
    - auto_vectorize: 是否自动触发向量化任务（默认True）
    - folder_id: 所属文件夹ID（可选）
    - chunk_size: 分块大小（可选）
    - chunk_overlap: 分块重叠（可选）
    - chunk_separator: 分块分隔符（可选）
    - enable_vector_search: 启用向量检索（可选）
    - enable_rerank: 启用Rerank（可选）
    - default_top_k: 默认Top K（可选）
    - score_threshold: 分数阈值（可选）
    - enable_fulltext: 启用全文检索（可选）
    """
    # 验证文件类型
    allowed_extensions = ["pdf", "docx", "txt", "md"]
    file_ext = file.filename.split(".")[-1].lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式: {file_ext}。支持的格式: {', '.join(allowed_extensions)}"
        )
    
    # 如果指定了folder_id，验证文件夹是否存在
    if folder_id:
        from sqlalchemy import select
        from app.models.folder import Folder
        folder_result = await db.execute(select(Folder).where(Folder.id == folder_id))
        if not folder_result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail=f"文件夹ID {folder_id} 不存在")
    
    # 构建检索配置（保存到metadata）
    recall_config = {}
    if enable_vector_search is not None:
        recall_config['enable_vector_search'] = enable_vector_search
    if enable_rerank is not None:
        recall_config['enable_rerank'] = enable_rerank
    if default_top_k is not None:
        recall_config['default_top_k'] = default_top_k
    if score_threshold is not None:
        recall_config['score_threshold'] = score_threshold
    if enable_fulltext is not None:
        recall_config['enable_fulltext'] = enable_fulltext
    
    # 上传文档
    result = await document_service.upload_file(db, file, folder_id=folder_id)
    
    # 如果有检索配置，更新到document的metadata
    if recall_config and result.document_id:
        from sqlalchemy import select
        from app.models.document import Document
        doc_result = await db.execute(select(Document).where(Document.id == result.document_id))
        doc = doc_result.scalar_one_or_none()
        if doc:
            if doc.doc_metadata is None:
                doc.doc_metadata = {}
            doc.doc_metadata['recall_config'] = recall_config
            await db.commit()
    
    # 如果开启自动向量化，触发Celery任务
    if auto_vectorize and result.document_id:
        task = vectorize_document_task.delay(
            result.document_id,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
        result.task_id = task.id
    
    return result


@router.get("/{document_id}", response_model=DocumentResponse, summary="获取文档详情")
async def get_document(
    document_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取指定文档的详细信息"""
    doc = await document_service.get_document(db, document_id)
    
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    return doc


@router.get("/", response_model=DocumentListResponse, summary="获取文档列表")
async def list_documents(
    skip: int = Query(0, ge=0, description="跳过记录数"),
    limit: int = Query(20, ge=1, le=100, description="返回记录数"),
    status: Optional[str] = Query(None, description="文档状态过滤"),
    folder_id: Optional[int] = Query(None, description="文件夹ID过滤"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取文档列表
    
    支持分页、状态过滤和文件夹过滤
    """
    docs = await document_service.list_documents(db, skip, limit, status, folder_id)
    
    # 获取总数（简化版，实际应该单独查询count）
    total = len(docs)
    
    return DocumentListResponse(
        total=total,
        items=docs,
        page=skip // limit + 1,
        page_size=limit
    )


@router.delete("/{document_id}", summary="删除文档")
async def delete_document(
    document_id: int,
    db: AsyncSession = Depends(get_db)
):
    """删除指定文档"""
    success = await document_service.delete_document(db, document_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    return {"message": "文档删除成功", "document_id": document_id}


@router.get("/{document_id}/status", summary="获取文档处理状态")
async def get_document_status(
    document_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取文档处理状态
    
    状态说明:
    - pending: 等待处理
    - processing: 处理中
    - completed: 已完成
    - failed: 失败
    """
    doc = await document_service.get_document(db, document_id)
    
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    return {
        "document_id": doc.id,
        "filename": doc.filename,
        "status": doc.status,
        "is_vectorized": doc.is_vectorized,
        "chunk_count": doc.chunk_count,
        "error_message": doc.error_message
    }
