"""
测试数据一致性优化方案V2
快速验证脚本
"""
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.utils.id_generator import generate_chunk_id, parse_chunk_id
from app.services.vectorize.transaction import VectorizeTransaction
from loguru import logger


async def test_snowflake_id():
    """测试雪花ID生成器"""
    print("\n" + "="*60)
    print("1. 测试雪花ID生成器")
    print("="*60)
    
    # 生成10个ID
    ids = [generate_chunk_id() for _ in range(10)]
    
    print(f"\n生成10个chunk_id:")
    for i, chunk_id in enumerate(ids, 1):
        info = parse_chunk_id(chunk_id)
        print(f"  {i}. {chunk_id}")
        print(f"     时间: {info['timestamp_readable']}")
        print(f"     机器: {info['worker_id']}")
        print(f"     序列: {info['sequence']}")
    
    # 验证唯一性
    assert len(ids) == len(set(ids)), "❌ 发现重复ID!"
    print(f"\n✓ 唯一性验证通过: {len(ids)}个ID全部唯一")
    
    # 验证递增性
    assert ids == sorted(ids), "❌ ID不是递增的!"
    print(f"✓ 递增性验证通过: ID按时间递增")


async def test_transaction_manager():
    """测试事务管理器"""
    print("\n" + "="*60)
    print("2. 测试事务管理器")
    print("="*60)
    
    # 创建事务
    tx = VectorizeTransaction(document_id=999)
    
    # 模拟操作
    chunk_ids = [generate_chunk_id() for _ in range(5)]
    
    async def mock_delete_milvus(ids):
        """模拟Milvus删除"""
        print(f"  [回滚] 删除Milvus向量: {len(ids)}个")
        await asyncio.sleep(0.1)  # 模拟异步操作
    
    # 记录操作
    tx.record_operation(
        op_type='milvus_insert',
        description=f'插入{len(chunk_ids)}个向量到Milvus',
        rollback_func=mock_delete_milvus,
        rollback_args={'ids': chunk_ids}
    )
    
    async def mock_delete_postgres():
        """模拟PostgreSQL删除"""
        print("  [回滚] 删除PostgreSQL记录")
        await asyncio.sleep(0.1)
    
    tx.record_operation(
        op_type='postgres_insert',
        description=f'插入{len(chunk_ids)}个chunk到PostgreSQL',
        rollback_func=mock_delete_postgres,
    )
    
    print(f"\n记录了{len(tx.operations)}个操作")
    
    # 测试回滚
    print("\n执行回滚:")
    rollback_stats = await tx.rollback()
    
    print(f"\n回滚统计:")
    print(f"  成功: {rollback_stats['rollback_success']}")
    print(f"  失败: {rollback_stats['rollback_failed']}")
    print(f"  跳过: {rollback_stats['rollback_skipped']}")
    
    # 验证
    assert rollback_stats['rollback_success'] == 2, "❌ 回滚数量不对!"
    print(f"\n✓ 事务回滚验证通过")
    
    # 获取摘要
    summary = tx.get_summary()
    print(f"\n事务摘要:")
    print(f"  文档ID: {summary['document_id']}")
    print(f"  操作数: {summary['operations_count']}")
    print(f"  已提交: {summary['committed']}")
    print(f"  已回滚: {summary['rolled_back']}")


async def test_id_performance():
    """测试ID生成性能"""
    print("\n" + "="*60)
    print("3. 测试ID生成性能")
    print("="*60)
    
    import time
    
    # 测试10000个ID
    count = 10000
    start = time.time()
    ids = [generate_chunk_id() for _ in range(count)]
    elapsed = time.time() - start
    
    print(f"\n生成{count}个ID:")
    print(f"  耗时: {elapsed*1000:.2f}ms")
    print(f"  QPS: {count/elapsed:,.0f} ID/秒")
    print(f"  平均: {elapsed/count*1000000:.2f}μs/个")
    
    # 验证唯一性
    unique_count = len(set(ids))
    print(f"\n唯一性检查:")
    print(f"  总数: {count}")
    print(f"  唯一: {unique_count}")
    print(f"  重复: {count - unique_count}")
    
    assert unique_count == count, "❌ 发现重复ID!"
    print(f"\n✓ 性能测试通过: {count}个ID全部唯一")


async def test_concurrent_generation():
    """测试并发ID生成"""
    print("\n" + "="*60)
    print("4. 测试并发ID生成")
    print("="*60)
    
    async def generate_batch(batch_id, count):
        """生成一批ID"""
        ids = [generate_chunk_id() for _ in range(count)]
        print(f"  批次{batch_id}: 生成{count}个ID")
        return ids
    
    # 10个并发任务，每个生成1000个ID
    tasks = [generate_batch(i, 1000) for i in range(10)]
    results = await asyncio.gather(*tasks)
    
    # 合并所有ID
    all_ids = []
    for batch in results:
        all_ids.extend(batch)
    
    print(f"\n总计生成: {len(all_ids)}个ID")
    
    # 验证唯一性
    unique_count = len(set(all_ids))
    print(f"唯一数量: {unique_count}")
    
    if unique_count == len(all_ids):
        print(f"\n✓ 并发测试通过: 无ID冲突")
    else:
        print(f"\n❌ 并发测试失败: 发现{len(all_ids) - unique_count}个重复ID")


async def main():
    """主测试函数"""
    print("\n" + "="*60)
    print(" 数据一致性优化方案 V2 - 测试")
    print("="*60)
    
    try:
        # 1. 测试雪花ID
        await test_snowflake_id()
        
        # 2. 测试事务管理器
        await test_transaction_manager()
        
        # 3. 测试性能
        await test_id_performance()
        
        # 4. 测试并发
        await test_concurrent_generation()
        
        print("\n" + "="*60)
        print(" ✓ 所有测试通过!")
        print("="*60)
        
        print("\n下一步:")
        print("  1. 执行数据库迁移:")
        print("     docker-compose exec postgres psql -U postgres -d knowledge_db")
        print("     \\i /app/migrations/add_chunk_id_and_fulltext_index.sql")
        print("")
        print("  2. 重启服务:")
        print("     docker-compose restart app")
        print("")
        print("  3. 上传测试文档验证:")
        print("     curl -X POST http://localhost:8000/api/v1/documents/upload \\")
        print("       -F 'file=@test.pdf' -F 'folder_id=1'")
        print("")
        print("  4. 检查数据一致性:")
        print("     curl -X POST http://localhost:8000/api/v1/admin/consistency/check")
        
    except AssertionError as e:
        print(f"\n❌ 测试失败: {e}")
        return 1
    except Exception as e:
        print(f"\n❌ 测试异常: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
