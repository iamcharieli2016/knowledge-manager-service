"""
文档服务单元测试
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from io import BytesIO

from app.services.document.service import DocumentService
from app.models.document import Document
from app.schemas.document import UploadResponse


@pytest.mark.asyncio
class TestDocumentService:
    """文档服务测试类"""
    
    def setup_method(self):
        """测试前准备"""
        self.service = DocumentService()
    
    def test_calculate_md5(self):
        """测试MD5计算"""
        content = b"test content"
        md5_hash = self.service.calculate_md5(content)
        
        assert isinstance(md5_hash, str)
        assert len(md5_hash) == 32
        # MD5固定值
        assert md5_hash == "9a0364b9e99bb480dd25e1f0284c8555"
    
    @pytest.mark.asyncio
    async def test_check_duplicate_not_found(self, db_session):
        """测试重复检查 - 不存在"""
        result = await self.service.check_duplicate(
            db_session,
            "nonexistent_md5_hash"
        )
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_check_duplicate_found(self, db_session):
        """测试重复检查 - 已存在"""
        # 创建测试文档
        doc = Document(
            filename="test.pdf",
            file_path="test/path",
            file_size=1024,
            file_type="application/pdf",
            md5_hash="test_hash_123"
        )
        db_session.add(doc)
        await db_session.commit()
        
        # 检查重复
        result = await self.service.check_duplicate(
            db_session,
            "test_hash_123"
        )
        
        assert result is not None
        assert result.md5_hash == "test_hash_123"
        assert result.filename == "test.pdf"
    
    @pytest.mark.asyncio
    @patch('app.services.document.service.minio_client')
    async def test_upload_file_success(self, mock_minio, db_session):
        """测试文件上传成功"""
        # Mock文件
        mock_file = MagicMock()
        mock_file.filename = "test.pdf"
        mock_file.content_type = "application/pdf"
        mock_file.read = AsyncMock(return_value=b"test content")
        
        # Mock MinIO上传
        mock_minio.upload_file = AsyncMock(
            return_value="documents/20241229/test_hash_test.pdf"
        )
        
        # 执行上传
        result = await self.service.upload_file(db_session, mock_file)
        
        # 验证结果
        assert isinstance(result, UploadResponse)
        assert result.filename == "test.pdf"
        assert result.status in ["pending", "exists"]
        assert result.file_id > 0
        
        # 验证MinIO被调用
        mock_minio.upload_file.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('app.services.document.service.minio_client')
    async def test_upload_duplicate_file(self, mock_minio, db_session):
        """测试上传重复文件"""
        # 先创建一个文档
        doc = Document(
            filename="test.pdf",
            file_path="test/path",
            file_size=12,
            file_type="application/pdf",
            md5_hash="9a0364b9e99bb480dd25e1f0284c8555"  # "test content"的MD5
        )
        db_session.add(doc)
        await db_session.commit()
        
        # Mock文件（相同内容）
        mock_file = MagicMock()
        mock_file.filename = "test2.pdf"
        mock_file.content_type = "application/pdf"
        mock_file.read = AsyncMock(return_value=b"test content")
        
        # 执行上传
        result = await self.service.upload_file(db_session, mock_file)
        
        # 验证返回已存在
        assert result.status == "exists"
        assert result.message == "文件已存在"
        assert result.file_id == doc.id
        
        # MinIO不应该被调用
        mock_minio.upload_file.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_get_document_not_found(self, db_session):
        """测试获取不存在的文档"""
        result = await self.service.get_document(db_session, 9999)
        assert result is None
    
    @pytest.mark.asyncio
    async def test_get_document_success(self, db_session):
        """测试获取文档成功"""
        # 创建测试文档
        doc = Document(
            filename="test.pdf",
            file_path="test/path",
            file_size=1024,
            file_type="application/pdf",
            md5_hash="test_hash"
        )
        db_session.add(doc)
        await db_session.commit()
        await db_session.refresh(doc)
        
        # 获取文档
        result = await self.service.get_document(db_session, doc.id)
        
        assert result is not None
        assert result.id == doc.id
        assert result.filename == "test.pdf"
    
    @pytest.mark.asyncio
    async def test_list_documents(self, db_session):
        """测试获取文档列表"""
        # 创建多个测试文档
        for i in range(5):
            doc = Document(
                filename=f"test{i}.pdf",
                file_path=f"test/path{i}",
                file_size=1024,
                file_type="application/pdf",
                md5_hash=f"hash_{i}",
                status="completed" if i % 2 == 0 else "pending"
            )
            db_session.add(doc)
        
        await db_session.commit()
        
        # 获取所有文档
        result = await self.service.list_documents(db_session, skip=0, limit=10)
        assert len(result) == 5
        
        # 按状态过滤
        result = await self.service.list_documents(
            db_session,
            skip=0,
            limit=10,
            status="completed"
        )
        assert len(result) == 3  # 0, 2, 4
    
    @pytest.mark.asyncio
    @patch('app.services.document.service.minio_client')
    async def test_delete_document(self, mock_minio, db_session):
        """测试删除文档"""
        # 创建测试文档
        doc = Document(
            filename="test.pdf",
            file_path="documents/test.pdf",
            file_size=1024,
            file_type="application/pdf",
            md5_hash="test_hash"
        )
        db_session.add(doc)
        await db_session.commit()
        doc_id = doc.id
        
        # Mock MinIO删除
        mock_minio.delete_file = AsyncMock(return_value=True)
        
        # 删除文档
        result = await self.service.delete_document(db_session, doc_id)
        
        assert result is True
        
        # 验证数据库中已删除
        deleted_doc = await self.service.get_document(db_session, doc_id)
        assert deleted_doc is None
        
        # 验证MinIO被调用
        mock_minio.delete_file.assert_called_once()
