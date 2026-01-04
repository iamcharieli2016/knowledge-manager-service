"""
文档处理Celery任务
"""
from typing import List, Optional
from loguru import logger
from celery import Task, group

from app.tasks.celery_app import celery_app
from app.core.database.base import get_db
# from app.services.vectorize.service import vectorize_service  # 旧版本
from app.services.vectorize.service_v2 import vectorize_service_v2 as vectorize_service  # V2版本
from app.services.document.chunker import ChunkConfig


class CallbackTask(Task):
    """支持回调的任务基类"""
    
    def on_success(self, retval, task_id, args, kwargs):
        """任务成功回调"""
        logger.info(f"任务成功: task_id={task_id}, result={retval}")
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """任务失败回调"""
        logger.error(f"任务失败: task_id={task_id}, error={exc}")
    
    def on_retry(self, exc, task_id, args, kwargs, einfo):
        """任务重试回调"""
        logger.warning(f"任务重试: task_id={task_id}, error={exc}")


@celery_app.task(
    name="vectorize_document",
    base=CallbackTask,
    bind=True,
    max_retries=3,
    default_retry_delay=60
)
def vectorize_document_task(
    self,
    document_id: int,
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None
):
    """
    向量化单个文档任务
    
    Args:
        document_id: 文档ID
        chunk_size: 分块大小（可选）
        chunk_overlap: 分块重叠（可选）
        
    Returns:
        处理结果
    """
    try:
        logger.info(f"Celery任务开始: vectorize_document, document_id={document_id}")
        
        # 构建分块配置
        chunk_config = None
        if chunk_size or chunk_overlap:
            chunk_config = ChunkConfig(
                chunk_size=chunk_size or 512,
                chunk_overlap=chunk_overlap or 50
            )
        
        # 执行向量化
        # 注意：由于Celery任务是同步的，需要使用同步方式获取数据库会话
        import asyncio
        from app.core.database.base import AsyncSessionLocal
        
        async def _vectorize():
            async with AsyncSessionLocal() as db:
                result = await vectorize_service.vectorize_document(
                    document_id=document_id,
                    db=db,
                    chunk_config=chunk_config
                )
                return result
        
        # 运行异步函数
        # 使用新的事件循环避免与现有循环冲突
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # 如果已有运行中的循环，创建新循环
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            result = loop.run_until_complete(_vectorize())
        except RuntimeError:
            # 如果没有事件循环，创建新的
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            result = loop.run_until_complete(_vectorize())
        
        if result['success']:
            logger.info(
                f"文档向量化成功: document_id={document_id}, "
                f"chunks={result['chunk_count']}"
            )
        else:
            logger.error(
                f"文档向量化失败: document_id={document_id}, "
                f"error={result.get('error')}"
            )
            # 如果失败，触发重试
            raise Exception(result.get('error', '向量化失败'))
        
        return result
        
    except Exception as exc:
        logger.error(f"向量化任务异常: document_id={document_id}, error={str(exc)}")
        # 重试任务
        raise self.retry(exc=exc)


@celery_app.task(
    name="batch_vectorize_documents",
    base=CallbackTask,
    bind=True
)
def batch_vectorize_documents_task(
    self,
    document_ids: List[int],
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None
):
    """
    批量向量化文档任务
    
    Args:
        document_ids: 文档ID列表
        chunk_size: 分块大小
        chunk_overlap: 分块重叠
        
    Returns:
        批量处理结果
    """
    try:
        logger.info(f"批量向量化任务开始: {len(document_ids)}个文档")
        
        # 创建子任务组（并行处理）
        job = group(
            vectorize_document_task.s(
                doc_id,
                chunk_size,
                chunk_overlap
            ) for doc_id in document_ids
        )
        
        # 执行任务组
        result = job.apply_async()
        
        # 等待所有任务完成
        results = result.get()
        
        # 统计结果
        success_count = sum(1 for r in results if r.get('success'))
        failed_count = len(results) - success_count
        
        logger.info(
            f"批量向量化完成: 总数={len(document_ids)}, "
            f"成功={success_count}, 失败={failed_count}"
        )
        
        return {
            'total': len(document_ids),
            'success_count': success_count,
            'failed_count': failed_count,
            'results': results
        }
        
    except Exception as exc:
        logger.error(f"批量向量化任务失败: {str(exc)}")
        raise


@celery_app.task(
    name="update_document_vectors",
    base=CallbackTask,
    bind=True,
    max_retries=3
)
def update_document_vectors_task(
    self,
    document_id: int,
    chunk_size: Optional[int] = None,
    chunk_overlap: Optional[int] = None
):
    """
    更新文档向量任务（重新向量化）
    
    Args:
        document_id: 文档ID
        chunk_size: 分块大小
        chunk_overlap: 分块重叠
        
    Returns:
        处理结果
    """
    try:
        logger.info(f"更新文档向量任务开始: document_id={document_id}")
        
        # 构建分块配置
        chunk_config = None
        if chunk_size or chunk_overlap:
            chunk_config = ChunkConfig(
                chunk_size=chunk_size or 512,
                chunk_overlap=chunk_overlap or 50
            )
        
        import asyncio
        from app.core.database.base import AsyncSessionLocal
        
        async def _update():
            async with AsyncSessionLocal() as db:
                result = await vectorize_service.update_document_vectors(
                    document_id=document_id,
                    db=db,
                    chunk_config=chunk_config
                )
                return result
        
        result = asyncio.run(_update())
        
        if result['success']:
            logger.info(f"文档向量更新成功: document_id={document_id}")
        else:
            logger.error(
                f"文档向量更新失败: document_id={document_id}, "
                f"error={result.get('error')}"
            )
            raise Exception(result.get('error', '更新失败'))
        
        return result
        
    except Exception as exc:
        logger.error(f"更新向量任务异常: {str(exc)}")
        raise self.retry(exc=exc)


@celery_app.task(name="check_vectorize_status")
def check_vectorize_status_task(document_id: int):
    """
    检查文档向量化状态任务
    
    Args:
        document_id: 文档ID
        
    Returns:
        状态信息
    """
    import asyncio
    from app.core.database.base import AsyncSessionLocal
    
    async def _check():
        async with AsyncSessionLocal() as db:
            status = await vectorize_service.get_vectorize_status(
                document_id=document_id,
                db=db
            )
            return status
    
    return asyncio.run(_check())


# 定期任务示例（可选）
@celery_app.task(name="cleanup_failed_documents")
def cleanup_failed_documents_task():
    """
    清理失败的文档（定期任务）
    可以通过Celery Beat调度
    """
    logger.info("执行清理失败文档任务")
    # TODO: 实现清理逻辑
    pass


# Celery Beat调度配置（可选）
celery_app.conf.beat_schedule = {
    'cleanup-failed-documents': {
        'task': 'cleanup_failed_documents',
        'schedule': 3600.0,  # 每小时执行一次
    },
}
