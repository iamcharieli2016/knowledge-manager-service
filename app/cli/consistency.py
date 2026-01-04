"""
数据一致性检查和修复命令行工具
"""
import asyncio
import click
from loguru import logger

from app.core.database.base import AsyncSessionLocal
from app.services.consistency import consistency_checker


@click.group()
def consistency():
    """数据一致性检查和修复工具"""
    pass


@consistency.command()
def check():
    """检查双库数据一致性"""
    click.echo("🔍 检查PostgreSQL和Milvus的数据一致性...")
    
    async def _check():
        async with AsyncSessionLocal() as db:
            results = await consistency_checker.check_all(db)
            
            click.echo("\n" + "="*60)
            click.echo("📊 检查结果：")
            click.echo("="*60)
            click.echo(f"孤立chunk数量:     {results['orphan_chunks']}")
            click.echo(f"缺失vector_id:     {results['missing_vector_id']}")
            click.echo(f"不一致文档数:      {len(results['inconsistent_documents'])}")
            
            if results['inconsistent_documents']:
                click.echo(f"\n不一致的文档ID: {results['inconsistent_documents']}")
            
            if results['orphan_chunks'] > 0 or results['missing_vector_id'] > 0:
                click.echo("\n⚠️  发现数据不一致问题！")
                click.echo("💡 运行 'python -m app.cli.consistency repair --dry-run' 查看修复方案")
                click.echo("💡 运行 'python -m app.cli.consistency repair' 执行修复")
            else:
                click.echo("\n✅ 数据一致性良好！")
    
    loop = asyncio.get_event_loop()
    loop.run_until_complete(_check())


@consistency.command()
@click.option('--dry-run', is_flag=True, help='模拟运行，不实际修改数据')
def repair(dry_run):
    """修复数据一致性问题"""
    if dry_run:
        click.echo("🔧 模拟修复数据一致性问题（不会实际修改数据）...")
    else:
        click.echo("🔧 修复数据一致性问题...")
        click.confirm('⚠️  此操作会删除不一致的数据，是否继续？', abort=True)
    
    async def _repair():
        async with AsyncSessionLocal() as db:
            results = await consistency_checker.repair(db, dry_run=dry_run)
            
            click.echo("\n" + "="*60)
            click.echo("📊 修复结果：")
            click.echo("="*60)
            click.echo(f"删除的chunk数:     {results['chunks_deleted']}")
            click.echo(f"标记失败的文档:    {results['documents_marked_failed']}")
            click.echo(f"删除的向量数:      {results['vectors_deleted']}")
            
            if dry_run:
                click.echo("\n💡 这是模拟运行结果，未实际修改数据")
                click.echo("💡 运行 'python -m app.cli.consistency repair' 执行实际修复")
            else:
                click.echo("\n✅ 修复完成！")
    
    loop = asyncio.get_event_loop()
    loop.run_until_complete(_repair())


@consistency.command()
@click.argument('document_id', type=int)
def check_document(document_id):
    """检查指定文档的数据一致性"""
    click.echo(f"🔍 检查文档 {document_id} 的数据一致性...")
    
    async def _check_doc():
        from sqlalchemy import select
        from app.models.document import Document, DocumentChunk
        
        async with AsyncSessionLocal() as db:
            # 获取文档信息
            document = await db.get(Document, document_id)
            if not document:
                click.echo(f"❌ 文档不存在: {document_id}")
                return
            
            click.echo(f"\n文档信息:")
            click.echo(f"  ID:           {document.id}")
            click.echo(f"  文件名:       {document.filename}")
            click.echo(f"  状态:         {document.status}")
            click.echo(f"  已向量化:     {document.is_vectorized}")
            click.echo(f"  分块数:       {document.chunk_count}")
            
            # 获取chunks
            query = select(DocumentChunk).where(DocumentChunk.document_id == document_id)
            result = await db.execute(query)
            chunks = result.scalars().all()
            
            click.echo(f"\nPostgreSQL中的chunk:")
            click.echo(f"  数量: {len(chunks)}")
            
            chunks_with_vector = [c for c in chunks if c.vector_id is not None]
            chunks_without_vector = [c for c in chunks if c.vector_id is None]
            
            click.echo(f"  有vector_id: {len(chunks_with_vector)}")
            click.echo(f"  无vector_id: {len(chunks_without_vector)}")
            
            # 检查Milvus
            if chunks_with_vector:
                from app.utils.milvus_client import milvus_client
                
                try:
                    test_vector = [0.0] * 1024
                    results = await milvus_client.search(
                        query_vector=test_vector,
                        top_k=100,
                        filters=f"document_id == {document_id}"
                    )
                    click.echo(f"\nMilvus中的向量:")
                    click.echo(f"  数量: {len(results)}")
                    
                    if len(results) != len(chunks_with_vector):
                        click.echo(f"\n⚠️  数据不一致！")
                        click.echo(f"  PostgreSQL: {len(chunks_with_vector)}个chunk")
                        click.echo(f"  Milvus:     {len(results)}个向量")
                    else:
                        click.echo(f"\n✅ 数据一致！")
                        
                except Exception as e:
                    click.echo(f"\n❌ 检查Milvus失败: {e}")
    
    loop = asyncio.get_event_loop()
    loop.run_until_complete(_check_doc())


if __name__ == '__main__':
    consistency()
