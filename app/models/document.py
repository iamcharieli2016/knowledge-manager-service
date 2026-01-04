"""
文档模型
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, BigInteger, DateTime, Text, Boolean, JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database.base import Base


class Document(Base):
    """文档表"""
    __tablename__ = "documents"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    file_type: Mapped[str] = mapped_column(String(100), nullable=False, comment="MIME类型")
    md5_hash: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    
    # 所属文件夹
    folder_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("folders.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="所属文件夹ID"
    )
    
    # 文档状态
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False,
        comment="状态: pending, processing, completed, failed, partial_failed"
    )
    
    # 向量化相关
    is_vectorized: Mapped[bool] = mapped_column(Boolean, default=False)
    vectorize_task_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # 元数据
    doc_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, name="metadata")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime, 
        default=datetime.utcnow,
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    def __repr__(self):
        return f"<Document(id={self.id}, filename={self.filename}, status={self.status})>"


class DocumentChunk(Base):
    """文档分块表"""
    __tablename__ = "document_chunks"
    
    # 自增主键（内部使用）
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    # 唯一分块ID（64位雪花ID，双库共享的桥梁）
    chunk_id: Mapped[int] = mapped_column(
        BigInteger,
        unique=True,
        nullable=False,
        index=True,
        comment="唯一分块ID（雪花算法生成，PostgreSQL和Milvus共享）"
    )
    
    document_id: Mapped[int] = mapped_column(Integer, ForeignKey("documents.id"), nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    
    # 分块内容（添加全文检索索引支持BM25）
    content: Mapped[str] = mapped_column(Text, nullable=False)
    
    # 冗余存储folder_id，便于向量检索时过滤
    folder_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        index=True,
        nullable=True,
        comment="所属文件夹ID（冗余字段，便于检索）"
    )
    
    # 已废弃：不再使用Milvus返回的vector_id，改用chunk_id作为唯一标识
    # vector_id字段保留用于向后兼容，新数据应使用chunk_id
    vector_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True, comment="已废弃，使用chunk_id")
    
    # 元数据
    chunk_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True, name="metadata")
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    
    def __repr__(self):
        return f"<DocumentChunk(id={self.id}, document_id={self.document_id}, index={self.chunk_index})>"


class RecallConfig(Base):
    """召回配置表"""
    __tablename__ = "recall_configs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 召回参数
    vector_top_k: Mapped[int] = mapped_column(Integer, default=100)
    bm25_top_k: Mapped[int] = mapped_column(Integer, default=50)
    semantic_top_k: Mapped[int] = mapped_column(Integer, default=20)
    
    # 融合权重
    vector_weight: Mapped[float] = mapped_column(Integer, default=0.6)
    bm25_weight: Mapped[float] = mapped_column(Integer, default=0.3)
    semantic_weight: Mapped[float] = mapped_column(Integer, default=0.1)
    
    # 是否启用
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )
    
    def __repr__(self):
        return f"<RecallConfig(id={self.id}, name={self.name})>"
