"""
文档相关的Pydantic模型
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class DocumentBase(BaseModel):
    """文档基础模型"""
    filename: str
    file_type: str
    folder_id: Optional[int] = Field(None, description="所属文件夹ID")


class DocumentCreate(DocumentBase):
    """文档创建模型"""
    file_path: str
    file_size: int
    md5_hash: str
    metadata: Optional[Dict[str, Any]] = None


class DocumentUpdate(BaseModel):
    """文档更新模型"""
    status: Optional[str] = None
    is_vectorized: Optional[bool] = None
    vectorize_task_id: Optional[str] = None
    chunk_count: Optional[int] = None
    error_message: Optional[str] = None


class DocumentResponse(DocumentBase):
    """文档响应模型"""
    id: int
    file_path: str
    file_size: int
    md5_hash: str
    status: str
    is_vectorized: bool
    chunk_count: int
    metadata: Optional[Dict[str, Any]] = Field(None, validation_alias="doc_metadata")
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
        populate_by_name = True


class DocumentListResponse(BaseModel):
    """文档列表响应"""
    total: int
    items: List[DocumentResponse]
    page: int
    page_size: int


class UploadResponse(BaseModel):
    """文件上传响应"""
    document_id: int
    filename: str
    status: str
    task_id: Optional[str] = None
    message: str = "文件上传成功"


class ChunkConfig(BaseModel):
    """分块配置"""
    chunk_size: int = Field(default=500, description="分块大小（字符数）")
    chunk_overlap: int = Field(default=50, description="分块重叠（字符数）")


class RecallRequest(BaseModel):
    """召回请求"""
    query: str = Field(..., description="查询文本")
    top_k: int = Field(default=10, description="返回结果数量")
    folder_ids: Optional[List[int]] = Field(default=None, description="限定搜索的文件夹ID列表")
    filters: Optional[Dict[str, Any]] = Field(default=None, description="过滤条件")


class RecallResult(BaseModel):
    """召回结果"""
    document_id: int
    chunk_id: int
    content: str
    score: float
    folder_id: Optional[int] = None
    folder_name: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class RecallResponse(BaseModel):
    """召回响应"""
    query: str
    results: List[RecallResult]
    total: int
    took_ms: float
