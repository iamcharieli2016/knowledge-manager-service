"""
文件夹相关的Pydantic模型
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class FolderBase(BaseModel):
    """文件夹基础模型"""
    name: str = Field(..., description="文件夹名称")
    description: Optional[str] = Field(None, description="文件夹描述")
    scene: Optional[str] = Field(None, description="场景标签，如：research, product, legal等")


class FolderCreate(FolderBase):
    """文件夹创建模型"""
    parent_id: Optional[int] = Field(None, description="父文件夹ID")


class FolderUpdate(BaseModel):
    """文件夹更新模型"""
    name: Optional[str] = Field(None, description="文件夹名称")
    description: Optional[str] = Field(None, description="文件夹描述")
    scene: Optional[str] = Field(None, description="场景标签")
    parent_id: Optional[int] = Field(None, description="父文件夹ID")


class FolderResponse(FolderBase):
    """文件夹响应模型"""
    id: int
    parent_id: Optional[int] = None
    document_count: int = 0
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class FolderListResponse(BaseModel):
    """文件夹列表响应"""
    total: int
    items: List[FolderResponse]


class FolderTreeNode(FolderResponse):
    """文件夹树节点"""
    children: List["FolderTreeNode"] = []
    
    class Config:
        from_attributes = True


class FolderStatsResponse(BaseModel):
    """文件夹统计信息"""
    folder_id: int
    folder_name: str
    document_count: int
    vectorized_count: int
    total_chunks: int
    scene: Optional[str] = None
