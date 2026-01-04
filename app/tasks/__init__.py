"""
Celery任务模块
"""
from app.tasks.celery_app import celery_app
from app.tasks.document_tasks import (
    vectorize_document_task,
    batch_vectorize_documents_task,
    update_document_vectors_task,
    check_vectorize_status_task,
    cleanup_failed_documents_task,
)

__all__ = [
    'celery_app',
    'vectorize_document_task',
    'batch_vectorize_documents_task',
    'update_document_vectors_task',
    'check_vectorize_status_task',
    'cleanup_failed_documents_task',
]
