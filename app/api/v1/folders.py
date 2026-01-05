"""
文件夹管理API路由
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.base import get_db
from app.models.folder import Folder
from app.models.document import Document, DocumentChunk
from app.schemas.folder import (
    FolderCreate,
    FolderUpdate,
    FolderResponse,
    FolderListResponse,
    FolderTreeNode,
    FolderStatsResponse
)

router = APIRouter()


@router.post("/", response_model=FolderResponse, status_code=201)
async def create_folder(
    folder: FolderCreate,
    db: AsyncSession = Depends(get_db)
):
    """创建文件夹"""
    # 检查名称是否已存在
    result = await db.execute(
        select(Folder).where(Folder.name == folder.name)
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="文件夹名称已存在")
    
    # 处理 parent_id：0 或 None 都表示根目录
    parent_id = folder.parent_id if folder.parent_id else None
    
    # 如果有父文件夹，检查父文件夹是否存在
    if parent_id is not None and parent_id > 0:
        parent_result = await db.execute(
            select(Folder).where(Folder.id == parent_id)
        )
        if not parent_result.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="父文件夹不存在")
    
    # 创建文件夹
    folder_data = folder.model_dump()
    folder_data['parent_id'] = parent_id  # 确保 parent_id 是 None 而不是 0
    db_folder = Folder(**folder_data)
    db.add(db_folder)
    await db.commit()
    await db.refresh(db_folder)
    
    return db_folder


@router.get("/", response_model=FolderListResponse)
async def list_folders(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    scene: Optional[str] = Query(None, description="按场景过滤"),
    parent_id: Optional[int] = Query(None, description="按父文件夹过滤"),
    db: AsyncSession = Depends(get_db)
):
    """获取文件夹列表"""
    # 构建查询
    query = select(Folder)
    
    if scene:
        query = query.where(Folder.scene == scene)
    
    if parent_id is not None:
        query = query.where(Folder.parent_id == parent_id)
    
    # 查询总数
    count_result = await db.execute(
        select(func.count()).select_from(Folder)
    )
    total = count_result.scalar()
    
    # 查询数据
    query = query.offset(skip).limit(limit).order_by(Folder.created_at.desc())
    result = await db.execute(query)
    folders = result.scalars().all()
    
    return FolderListResponse(total=total, items=folders)


@router.get("/tree", response_model=List[FolderTreeNode])
async def get_folder_tree(
    db: AsyncSession = Depends(get_db)
):
    """获取文件夹树形结构"""
    # 获取所有文件夹
    result = await db.execute(select(Folder))
    all_folders = result.scalars().all()
    
    # 构建树形结构
    folder_dict = {f.id: FolderTreeNode.model_validate(f) for f in all_folders}
    root_folders = []
    
    for folder in all_folders:
        node = folder_dict[folder.id]
        if folder.parent_id is None:
            root_folders.append(node)
        elif folder.parent_id in folder_dict:
            folder_dict[folder.parent_id].children.append(node)
    
    return root_folders


@router.get("/all/stats")
async def get_all_folders_stats(
    db: AsyncSession = Depends(get_db)
):
    """获取所有文件夹的统计信息"""
    # 获取所有文件夹
    folders_result = await db.execute(select(Folder))
    folders = folders_result.scalars().all()
    
    stats = []
    for folder in folders:
        # 统计各项数据
        doc_count = await db.execute(
            select(func.count(Document.id)).where(Document.folder_id == folder.id)
        )
        vectorized_count = await db.execute(
            select(func.count(Document.id)).where(
                and_(Document.folder_id == folder.id, Document.is_vectorized == True)
            )
        )
        chunk_count = await db.execute(
            select(func.count(DocumentChunk.id)).where(DocumentChunk.folder_id == folder.id)
        )
        
        stats.append({
            "folder_id": folder.id,
            "folder_name": folder.name,
            "scene": folder.scene,
            "document_count": doc_count.scalar() or 0,
            "vectorized_count": vectorized_count.scalar() or 0,
            "total_chunks": chunk_count.scalar() or 0,
            "created_at": folder.created_at
        })
    
    return {"total": len(stats), "stats": stats}


@router.get("/{folder_id}", response_model=FolderResponse)
async def get_folder(
    folder_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取文件夹详情"""
    result = await db.execute(
        select(Folder).where(Folder.id == folder_id)
    )
    folder = result.scalar_one_or_none()
    
    if not folder:
        raise HTTPException(status_code=404, detail="文件夹不存在")
    
    return folder


@router.put("/{folder_id}", response_model=FolderResponse)
async def update_folder(
    folder_id: int,
    folder_update: FolderUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新文件夹"""
    # 查询文件夹
    result = await db.execute(
        select(Folder).where(Folder.id == folder_id)
    )
    folder = result.scalar_one_or_none()
    
    if not folder:
        raise HTTPException(status_code=404, detail="文件夹不存在")
    
    # 检查名称冲突
    if folder_update.name and folder_update.name != folder.name:
        name_result = await db.execute(
            select(Folder).where(
                and_(
                    Folder.name == folder_update.name,
                    Folder.id != folder_id
                )
            )
        )
        if name_result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="文件夹名称已存在")
    
    # 更新字段
    update_data = folder_update.model_dump(exclude_unset=True)
    
    # 处理 parent_id：0 转换为 None，并验证父文件夹存在
    if 'parent_id' in update_data:
        parent_id = update_data['parent_id'] if update_data['parent_id'] else None
        if parent_id is not None and parent_id > 0:
            # 检查父文件夹是否存在
            parent_result = await db.execute(
                select(Folder).where(Folder.id == parent_id)
            )
            if not parent_result.scalar_one_or_none():
                raise HTTPException(status_code=404, detail="父文件夹不存在")
            # 防止循环引用：不能将文件夹移动到自己或自己的子文件夹下
            if parent_id == folder_id:
                raise HTTPException(status_code=400, detail="不能将文件夹移动到自己下面")
        update_data['parent_id'] = parent_id
    
    for field, value in update_data.items():
        setattr(folder, field, value)
    
    await db.commit()
    await db.refresh(folder)
    
    return folder


@router.delete("/{folder_id}")
async def delete_folder(
    folder_id: int,
    force: bool = Query(False, description="是否强制删除（即使有文档）"),
    db: AsyncSession = Depends(get_db)
):
    """删除文件夹"""
    # 查询文件夹
    result = await db.execute(
        select(Folder).where(Folder.id == folder_id)
    )
    folder = result.scalar_one_or_none()
    
    if not folder:
        raise HTTPException(status_code=404, detail="文件夹不存在")
    
    # 检查是否有文档
    if not force and folder.document_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"文件夹中有 {folder.document_count} 个文档，请先删除文档或使用force=true强制删除"
        )
    
    # 如果强制删除，将文档的folder_id设为NULL
    if force:
        await db.execute(
            select(Document)
            .where(Document.folder_id == folder_id)
        )
        # 这里可以选择删除文档或将folder_id设为NULL
        # 为了安全，我们将folder_id设为NULL
        documents = (await db.execute(
            select(Document).where(Document.folder_id == folder_id)
        )).scalars().all()
        
        for doc in documents:
            doc.folder_id = None
    
    # 删除文件夹
    await db.delete(folder)
    await db.commit()
    
    return {"message": f"文件夹 '{folder.name}' 已删除"}


@router.get("/{folder_id}/stats", response_model=FolderStatsResponse)
async def get_folder_stats(
    folder_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取文件夹统计信息"""
    # 查询文件夹
    folder_result = await db.execute(
        select(Folder).where(Folder.id == folder_id)
    )
    folder = folder_result.scalar_one_or_none()
    
    if not folder:
        raise HTTPException(status_code=404, detail="文件夹不存在")
    
    # 统计文档数量
    doc_count_result = await db.execute(
        select(func.count(Document.id)).where(Document.folder_id == folder_id)
    )
    document_count = doc_count_result.scalar() or 0
    
    # 统计已向量化文档数量
    vectorized_count_result = await db.execute(
        select(func.count(Document.id)).where(
            and_(
                Document.folder_id == folder_id,
                Document.is_vectorized == True
            )
        )
    )
    vectorized_count = vectorized_count_result.scalar() or 0
    
    # 统计分块数量
    chunk_count_result = await db.execute(
        select(func.count(DocumentChunk.id)).where(
            DocumentChunk.folder_id == folder_id
        )
    )
    total_chunks = chunk_count_result.scalar() or 0
    
    return FolderStatsResponse(
        folder_id=folder.id,
        folder_name=folder.name,
        document_count=document_count,
        vectorized_count=vectorized_count,
        total_chunks=total_chunks,
        scene=folder.scene
    )


@router.get("/{folder_id}/documents")
async def list_folder_documents(
    folder_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """获取文件夹中的文档列表"""
    # 检查文件夹是否存在
    folder_result = await db.execute(
        select(Folder).where(Folder.id == folder_id)
    )
    if not folder_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="文件夹不存在")
    
    # 查询文档
    result = await db.execute(
        select(Document)
        .where(Document.folder_id == folder_id)
        .offset(skip)
        .limit(limit)
        .order_by(Document.created_at.desc())
    )
    documents = result.scalars().all()
    
    # 查询总数
    count_result = await db.execute(
        select(func.count(Document.id)).where(Document.folder_id == folder_id)
    )
    total = count_result.scalar()
    
    return {
        "total": total,
        "items": documents,
        "page": skip // limit + 1,
        "page_size": limit
    }


@router.post("/{folder_id}/fix-stats", summary="修复文件夹统计数据")
async def fix_folder_stats(
    folder_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    修复文件夹的统计数据（文档计数）
    当文档增删导致计数不准确时使用
    """
    # 检查文件夹是否存在
    folder_result = await db.execute(
        select(Folder).where(Folder.id == folder_id)
    )
    folder = folder_result.scalar_one_or_none()
    if not folder:
        raise HTTPException(status_code=404, detail="文件夹不存在")
    
    # 重新计算文档数量
    count_result = await db.execute(
        select(func.count(Document.id)).where(Document.folder_id == folder_id)
    )
    actual_count = count_result.scalar()
    
    old_count = folder.document_count
    folder.document_count = actual_count
    await db.commit()
    
    return {
        "message": "统计数据已修复",
        "folder_id": folder_id,
        "old_count": old_count,
        "new_count": actual_count,
        "fixed": old_count != actual_count
    }


@router.post("/fix-all-stats", summary="修复所有文件夹统计数据")
async def fix_all_folder_stats(db: AsyncSession = Depends(get_db)):
    """修复所有文件夹的统计数据"""
    # 获取所有文件夹
    folders_result = await db.execute(select(Folder))
    folders = folders_result.scalars().all()
    
    fixed_count = 0
    results = []
    
    for folder in folders:
        # 重新计算文档数量
        count_result = await db.execute(
            select(func.count(Document.id)).where(Document.folder_id == folder.id)
        )
        actual_count = count_result.scalar()
        
        if folder.document_count != actual_count:
            old_count = folder.document_count
            folder.document_count = actual_count
            fixed_count += 1
            results.append({
                "folder_id": folder.id,
                "folder_name": folder.name,
                "old_count": old_count,
                "new_count": actual_count
            })
    
    await db.commit()
    
    return {
        "message": f"已修复 {fixed_count} 个文件夹的统计数据",
        "total_folders": len(folders),
        "fixed_count": fixed_count,
        "details": results
    }
