"""
管理员API
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database.base import get_db
from app.services.consistency import consistency_checker

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/consistency/check", summary="检查数据一致性")
async def check_consistency(db: AsyncSession = Depends(get_db)):
    """
    检查PostgreSQL和Milvus的数据一致性
    
    Returns:
        检查结果统计
    """
    results = await consistency_checker.check_all(db)
    
    return {
        "status": "completed",
        "orphan_chunks": results['orphan_chunks'],
        "missing_vector_id": results['missing_vector_id'],
        "inconsistent_documents": results['inconsistent_documents'],
        "has_issues": (
            results['orphan_chunks'] > 0 or 
            results['missing_vector_id'] > 0
        )
    }


@router.post("/consistency/repair", summary="修复数据一致性")
async def repair_consistency(
    dry_run: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """
    修复数据一致性问题
    
    Args:
        dry_run: 是否只是模拟运行（默认true）
        
    Returns:
        修复结果统计
    """
    results = await consistency_checker.repair(db, dry_run=dry_run)
    
    return {
        "status": "completed",
        "dry_run": dry_run,
        "chunks_deleted": results['chunks_deleted'],
        "documents_marked_failed": results['documents_marked_failed'],
        "vectors_deleted": results['vectors_deleted']
    }
