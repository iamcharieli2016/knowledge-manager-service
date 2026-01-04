"""
文档管理服务
"""
import hashlib
from datetime import datetime
from typing import List, Optional
from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from loguru import logger

from app.models.document import Document, DocumentChunk
from app.schemas.document import (
    DocumentCreate,
    DocumentUpdate,
    DocumentResponse,
    UploadResponse,
    ChunkConfig
)
from app.utils.minio_client import minio_client


class DocumentService:
    """文档管理服务"""
    
    @staticmethod
    def calculate_md5(content: bytes) -> str:
        """计算文件MD5"""
        return hashlib.md5(content).hexdigest()
    
    @staticmethod
    async def check_duplicate(db: AsyncSession, md5_hash: str) -> Optional[Document]:
        """检查文件是否重复"""
        query = select(Document).where(Document.md5_hash == md5_hash)
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    async def upload_file(
        self,
        db: AsyncSession,
        file: UploadFile,
        folder_id: Optional[int] = None,
        chunk_config: Optional[ChunkConfig] = None
    ) -> UploadResponse:
        """
        上传文件
        
        Args:
            db: 数据库会话
            file: 上传的文件
            folder_id: 所属文件夹ID
            chunk_config: 分块配置
            
        Returns:
            UploadResponse: 上传响应
        """
        try:
            # 1. 读取文件内容
            content = await file.read()
            file_size = len(content)
            
            # 2. 计算MD5
            md5_hash = self.calculate_md5(content)
            
            # 3. 检查重复
            existing_doc = await self.check_duplicate(db, md5_hash)
            if existing_doc:
                logger.info(f"文件已存在: {file.filename}")
                return UploadResponse(
                    document_id=existing_doc.id,
                    filename=existing_doc.filename,
                    status="exists",
                    message="文件已存在"
                )
            
            # 4. 上传到MinIO
            timestamp = datetime.now().strftime("%Y%m%d")
            object_name = f"{timestamp}/{md5_hash}_{file.filename}"
            file_path = await minio_client.upload_file(
                content,
                object_name,
                file.content_type or "application/octet-stream"
            )
            
            # 5. 保存文件元数据到数据库
            doc = Document(
                filename=file.filename,
                file_path=file_path,
                file_size=file_size,
                file_type=file.content_type or "application/octet-stream",
                md5_hash=md5_hash,
                folder_id=folder_id,
                status="pending",
                metadata={"original_name": file.filename}
            )
            
            db.add(doc)
            await db.commit()
            await db.refresh(doc)
            
            # 如果指定了文件夹，更新文件夹的文档计数
            if folder_id:
                from app.models.folder import Folder
                folder_query = select(Folder).where(Folder.id == folder_id)
                folder_result = await db.execute(folder_query)
                folder = folder_result.scalar_one_or_none()
                if folder:
                    folder.document_count += 1
                    await db.commit()
            
            logger.info(f"文件上传成功: {file.filename}, ID: {doc.id}, Folder: {folder_id}")
            
            # 6. 触发异步向量化任务（这里先返回，实际应该调用Celery任务）
            # 文件上传成功，返回响应
            # 向量化任务将由API层触发
            
            return UploadResponse(
                document_id=doc.id,
                filename=doc.filename,
                status="pending",
                task_id=None,  # 由API层设置
                message="文件上传成功"
            )
            
        except Exception as e:
            logger.error(f"文件上传失败: {e}")
            raise
    
    async def get_document(
        self,
        db: AsyncSession,
        document_id: int
    ) -> Optional[DocumentResponse]:
        """获取文档详情"""
        query = select(Document).where(Document.id == document_id)
        result = await db.execute(query)
        doc = result.scalar_one_or_none()
        
        if doc:
            return DocumentResponse.model_validate(doc)
        return None
    
    async def list_documents(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 20,
        status: Optional[str] = None,
        folder_id: Optional[int] = None
    ) -> List[DocumentResponse]:
        """获取文档列表"""
        query = select(Document)
        
        if status:
            query = query.where(Document.status == status)
        
        if folder_id is not None:
            query = query.where(Document.folder_id == folder_id)
        
        query = query.offset(skip).limit(limit).order_by(Document.created_at.desc())
        result = await db.execute(query)
        docs = result.scalars().all()
        
        return [DocumentResponse.model_validate(doc) for doc in docs]
    
    async def update_document(
        self,
        db: AsyncSession,
        document_id: int,
        update_data: DocumentUpdate
    ) -> Optional[DocumentResponse]:
        """更新文档"""
        query = select(Document).where(Document.id == document_id)
        result = await db.execute(query)
        doc = result.scalar_one_or_none()
        
        if not doc:
            return None
        
        update_dict = update_data.model_dump(exclude_unset=True)
        for key, value in update_dict.items():
            setattr(doc, key, value)
        
        await db.commit()
        await db.refresh(doc)
        
        return DocumentResponse.model_validate(doc)
    
    async def delete_document(
        self,
        db: AsyncSession,
        document_id: int
    ) -> bool:
        """删除文档"""
        from app.models.document import DocumentChunk
        from app.models.folder import Folder
        
        query = select(Document).where(Document.id == document_id)
        result = await db.execute(query)
        doc = result.scalar_one_or_none()
        
        if not doc:
            return False
        
        # 保存文件夹ID用于后续更新计数
        folder_id = doc.folder_id
        
        # 1. 删除Milvus中的向量
        if doc.is_vectorized:
            try:
                from app.utils.milvus_client import milvus_client
                await milvus_client.delete_by_document_id(document_id)
            except Exception as e:
                logger.warning(f"删除Milvus向量失败: {e}")
        
        # 2. 删除DocumentChunk记录
        chunks_query = select(DocumentChunk).where(DocumentChunk.document_id == document_id)
        chunks_result = await db.execute(chunks_query)
        chunks = chunks_result.scalars().all()
        for chunk in chunks:
            await db.delete(chunk)
        
        # 3. 删除MinIO中的文件
        try:
            object_name = doc.file_path.split("/", 1)[1]  # 移除bucket名称
            await minio_client.delete_file(object_name)
        except Exception as e:
            logger.warning(f"删除MinIO文件失败: {e}")
        
        # 4. 删除数据库记录
        await db.delete(doc)
        await db.commit()
        
        # 5. 更新文件夹的文档计数
        if folder_id:
            folder_query = select(Folder).where(Folder.id == folder_id)
            folder_result = await db.execute(folder_query)
            folder = folder_result.scalar_one_or_none()
            if folder and folder.document_count > 0:
                folder.document_count -= 1
                await db.commit()
        
        logger.info(f"文档删除成功: ID={document_id}, Folder: {folder_id}, Chunks: {len(chunks)}")
        return True


# 创建全局服务实例
document_service = DocumentService()
