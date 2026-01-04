"""
文件夹模型
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, DateTime, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database.base import Base


class Folder(Base):
    """文件夹表"""
    __tablename__ = "folders"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 父文件夹ID（支持嵌套文件夹）
    parent_id: Mapped[Optional[int]] = mapped_column(
        Integer, 
        ForeignKey("folders.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )
    
    # 场景标签（用于分类）
    scene: Mapped[Optional[str]] = mapped_column(
        String(100), 
        nullable=True,
        comment="场景标签，如：research, product, legal, medical等"
    )
    
    # 统计信息
    document_count: Mapped[int] = mapped_column(Integer, default=0)
    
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
    
    # 关系
    # documents = relationship("Document", back_populates="folder", cascade="all, delete-orphan")
    # children = relationship("Folder", backref=backref("parent", remote_side=[id]))
    
    def __repr__(self):
        return f"<Folder(id={self.id}, name={self.name}, scene={self.scene})>"
