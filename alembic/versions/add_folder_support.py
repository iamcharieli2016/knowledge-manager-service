"""add folder support

Revision ID: add_folder_support
Revises: 
Create Date: 2024-12-30

添加文件夹管理功能支持
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'add_folder_support'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """升级数据库"""
    # 创建folders表
    op.create_table(
        'folders',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('parent_id', sa.Integer(), nullable=True),
        sa.Column('scene', sa.String(length=100), nullable=True, 
                  comment='场景标签，如：research, product, legal, medical等'),
        sa.Column('document_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('CURRENT_TIMESTAMP')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, 
                  server_default=sa.text('CURRENT_TIMESTAMP'), 
                  onupdate=sa.text('CURRENT_TIMESTAMP')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['parent_id'], ['folders.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_folders_id', 'folders', ['id'])
    op.create_index('ix_folders_name', 'folders', ['name'], unique=True)
    op.create_index('ix_folders_parent_id', 'folders', ['parent_id'])
    
    # 在documents表中添加folder_id字段
    op.add_column('documents', 
        sa.Column('folder_id', sa.Integer(), nullable=True, comment='所属文件夹ID')
    )
    op.create_index('ix_documents_folder_id', 'documents', ['folder_id'])
    op.create_foreign_key(
        'fk_documents_folder_id',
        'documents', 'folders',
        ['folder_id'], ['id'],
        ondelete='SET NULL'
    )
    
    # 在document_chunks表中添加folder_id字段（冗余字段用于检索）
    op.add_column('document_chunks',
        sa.Column('folder_id', sa.Integer(), nullable=True, 
                  comment='所属文件夹ID（冗余字段，便于检索）')
    )
    op.create_index('ix_document_chunks_folder_id', 'document_chunks', ['folder_id'])


def downgrade() -> None:
    """回滚数据库"""
    # 删除document_chunks表的folder_id字段
    op.drop_index('ix_document_chunks_folder_id', 'document_chunks')
    op.drop_column('document_chunks', 'folder_id')
    
    # 删除documents表的folder_id字段
    op.drop_constraint('fk_documents_folder_id', 'documents', type_='foreignkey')
    op.drop_index('ix_documents_folder_id', 'documents')
    op.drop_column('documents', 'folder_id')
    
    # 删除folders表
    op.drop_index('ix_folders_parent_id', 'folders')
    op.drop_index('ix_folders_name', 'folders')
    op.drop_index('ix_folders_id', 'folders')
    op.drop_table('folders')
