"""
MinIO对象存储客户端
"""
from minio import Minio
from minio.error import S3Error
from io import BytesIO
from typing import Optional
from loguru import logger
from app.core.config import settings


class MinIOClient:
    """MinIO客户端封装"""
    
    def __init__(self):
        self.client = Minio(
            settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE
        )
        self.bucket = settings.MINIO_BUCKET
        self._ensure_bucket()
    
    def _ensure_bucket(self):
        """确保bucket存在"""
        try:
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
                logger.info(f"创建MinIO bucket: {self.bucket}")
        except S3Error as e:
            logger.error(f"MinIO bucket检查失败: {e}")
            raise
    
    async def upload_file(
        self, 
        file_data: bytes, 
        object_name: str,
        content_type: str = "application/octet-stream"
    ) -> str:
        """
        上传文件到MinIO
        
        Args:
            file_data: 文件字节数据
            object_name: 对象名称（路径）
            content_type: 内容类型
            
        Returns:
            str: 对象路径
        """
        try:
            file_stream = BytesIO(file_data)
            self.client.put_object(
                self.bucket,
                object_name,
                file_stream,
                length=len(file_data),
                content_type=content_type
            )
            logger.info(f"文件上传成功: {object_name}")
            return f"{self.bucket}/{object_name}"
        except S3Error as e:
            logger.error(f"文件上传失败: {e}")
            raise
    
    async def download_file(self, object_name: str) -> bytes:
        """
        从MinIO下载文件
        
        Args:
            object_name: 对象名称
            
        Returns:
            bytes: 文件字节数据
        """
        try:
            response = self.client.get_object(self.bucket, object_name)
            data = response.read()
            response.close()
            response.release_conn()
            logger.info(f"文件下载成功: {object_name}")
            return data
        except S3Error as e:
            logger.error(f"文件下载失败: {e}")
            raise
    
    async def delete_file(self, object_name: str) -> bool:
        """
        删除MinIO中的文件
        
        Args:
            object_name: 对象名称
            
        Returns:
            bool: 是否成功
        """
        try:
            self.client.remove_object(self.bucket, object_name)
            logger.info(f"文件删除成功: {object_name}")
            return True
        except S3Error as e:
            logger.error(f"文件删除失败: {e}")
            return False
    
    async def file_exists(self, object_name: str) -> bool:
        """
        检查文件是否存在
        
        Args:
            object_name: 对象名称
            
        Returns:
            bool: 是否存在
        """
        try:
            self.client.stat_object(self.bucket, object_name)
            return True
        except S3Error:
            return False
    
    async def get_presigned_url(
        self, 
        object_name: str, 
        expires: int = 3600
    ) -> str:
        """
        获取预签名URL
        
        Args:
            object_name: 对象名称
            expires: 过期时间（秒）
            
        Returns:
            str: 预签名URL
        """
        try:
            from datetime import timedelta
            url = self.client.presigned_get_object(
                self.bucket,
                object_name,
                expires=timedelta(seconds=expires)
            )
            return url
        except S3Error as e:
            logger.error(f"获取预签名URL失败: {e}")
            raise


# 创建全局MinIO客户端实例
minio_client = MinIOClient()
