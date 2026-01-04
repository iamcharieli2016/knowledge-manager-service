# 双库数据一致性分析

## 当前架构

### 系统组成
- **PostgreSQL**: 存储文档元数据、分块内容、向量ID引用
- **Milvus**: 存储向量数据
- **MinIO**: 存储原始文件

### 数据流

```
┌─────────────────┐
│  文档上传       │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  PostgreSQL     │  ← 1. 保存文档元数据
│  (Document)     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Celery任务     │  ← 2. 异步处理
└────────┬────────┘
         │
         ├──→ 解析文档
         ├──→ 生成分块
         ├──→ 生成向量
         │
         ▼
┌─────────────────┐
│  Milvus         │  ← 3. 插入向量 (获取vector_id)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  PostgreSQL     │  ← 4. 保存分块 + vector_id
│  (DocumentChunk)│
│  + 更新文档状态  │
└─────────────────┘
```

---

## 🚨 潜在的一致性问题

### 问题1: 写入操作不是原子的

**场景A: Milvus成功，PostgreSQL失败**
```python
# app/services/vectorize/service.py:124-155

# ✅ Milvus插入成功
vector_ids = await self.milvus.insert(...)

# ❌ PostgreSQL保存失败（如网络中断、磁盘满等）
for chunk, vector_id in zip(chunks, vector_ids):
    doc_chunk = DocumentChunk(...)
    db.add(doc_chunk)

await db.commit()  # ← 这里可能失败！
```

**后果：**
- Milvus中有孤立的向量数据
- PostgreSQL中没有对应的chunk记录
- 无法通过document_id查询到这些向量
- 造成资源泄漏

---

**场景B: PostgreSQL事务未提交**
```python
# 假设在commit前系统崩溃
db.add(doc_chunk)
# 系统崩溃或进程被杀死
await db.commit()  # ← 没有执行到
```

**后果：**
- Milvus中有向量数据
- PostgreSQL中事务回滚，无chunk记录
- 数据不一致

---

### 问题2: 删除操作不是原子的

```python
# app/services/document/service.py:208-232

# 1. 删除Milvus向量
await milvus_client.delete_by_document_id(document_id)

# 2. 删除PostgreSQL chunks
for chunk in chunks:
    await db.delete(chunk)

# 3. 删除文档记录
await db.delete(doc)
await db.commit()  # ← 这里可能失败！
```

**可能的问题：**
- Milvus删除成功，但PostgreSQL删除失败 → chunk记录残留
- PostgreSQL删除成功，但Milvus删除失败 → 向量残留
- 部分chunk删除后失败 → 数据部分丢失

---

### 问题3: 异常处理不完整

```python
# app/services/vectorize/service.py:166-178

except Exception as e:
    # ❌ 只更新了文档状态，没有清理Milvus
    document.status = "failed"
    await db.commit()
    # Milvus中的向量数据没有清理！
```

**后果：**
- 失败的向量化会在Milvus中留下垃圾数据
- 多次重试会产生重复向量

---

### 问题4: 并发操作风险

**场景：** 用户快速删除并重新上传同一文档

```
时间线:
T1: 删除文档A (document_id=1)
T2:   └─ 删除Milvus向量 (异步)
T3: 上传文档A (document_id=1, 复用ID)
T4:   └─ 向量化，插入Milvus
T5:       └─ Milvus删除操作完成 ← 删除了新数据！
```

---

### 问题5: 查询不一致

```python
# app/services/recall/vector_recall.py:140-152

# 1. 从Milvus查询 → 返回20个结果
results = await self.milvus.search(...)

# 2. 从PostgreSQL查询chunk内容
chunk = chunk_map.get((doc_id, chunk_id))
if not chunk:
    logger.warning(f"未找到chunk...")  # ← 当前就有这个问题！
```

**实际日志证明：**
```
WARNING - 未找到chunk: document_id=14, chunk_id=1
WARNING - 未找到chunk: document_id=13, chunk_id=0
```

这说明**双库已经不一致了**！

---

## ✅ 改进方案

### 方案1: 两阶段提交（2PC）【推荐】

```python
async def vectorize_document(self, document_id: int, db: AsyncSession):
    """使用两阶段提交保证一致性"""
    milvus_vector_ids = None
    
    try:
        # === 阶段1: 准备阶段 ===
        
        # 1.1 生成向量
        vectors = await self.embedding.embed_texts(texts)
        
        # 1.2 插入Milvus (准备阶段)
        milvus_vector_ids = await self.milvus.insert(
            document_ids=[document_id] * len(chunks),
            chunk_ids=list(range(len(chunks))),
            vectors=vectors
        )
        
        # 1.3 准备PostgreSQL数据 (不提交)
        for i, (chunk, vector_id) in enumerate(zip(chunks, milvus_vector_ids)):
            doc_chunk = DocumentChunk(
                document_id=document_id,
                chunk_index=i,
                content=chunk.content,
                vector_id=vector_id,
                ...
            )
            db.add(doc_chunk)
        
        document.status = "completed"
        document.is_vectorized = True
        
        # === 阶段2: 提交阶段 ===
        
        # 2.1 提交PostgreSQL事务
        await db.commit()
        
        # 2.2 如果PostgreSQL成功，Milvus数据自动生效
        logger.info("双库写入成功")
        
        return {'success': True, 'vector_ids': list(milvus_vector_ids)}
        
    except Exception as e:
        logger.error(f"向量化失败: {e}")
        
        # === 回滚阶段 ===
        
        # 回滚PostgreSQL
        await db.rollback()
        
        # 回滚Milvus - 删除已插入的向量
        if milvus_vector_ids:
            try:
                await self.milvus.delete_by_vector_ids(milvus_vector_ids)
                logger.info(f"已清理Milvus孤立向量: {len(milvus_vector_ids)}个")
            except Exception as cleanup_error:
                logger.error(f"清理Milvus失败: {cleanup_error}")
                # 记录到清理队列，稍后异步清理
                await self._schedule_cleanup(milvus_vector_ids)
        
        # 更新文档状态
        try:
            document = await db.get(Document, document_id)
            if document:
                document.status = "failed"
                document.error_message = str(e)
                await db.commit()
        except Exception as db_error:
            logger.error(f"更新状态失败: {db_error}")
        
        return {'success': False, 'error': str(e)}
```

---

### 方案2: 补偿事务（SAGA）

```python
class VectorizeTransaction:
    """向量化事务管理器"""
    
    def __init__(self):
        self.operations = []
    
    async def execute(self, document_id: int, db: AsyncSession):
        """执行事务并记录所有操作"""
        try:
            # 执行向量化流程
            result = await self._do_vectorize(document_id, db)
            return result
        except Exception as e:
            # 失败时执行补偿操作
            await self._compensate()
            raise
    
    async def _do_vectorize(self, document_id: int, db: AsyncSession):
        """执行向量化"""
        # 1. 插入Milvus
        vector_ids = await self.milvus.insert(...)
        self.operations.append({
            'type': 'milvus_insert',
            'vector_ids': vector_ids,
            'compensate': lambda: self.milvus.delete_by_vector_ids(vector_ids)
        })
        
        # 2. 插入PostgreSQL
        for chunk in chunks:
            db.add(chunk)
        await db.commit()
        self.operations.append({
            'type': 'postgres_insert',
            'document_id': document_id,
            'compensate': lambda: self._delete_chunks(db, document_id)
        })
        
        return {'success': True}
    
    async def _compensate(self):
        """执行补偿操作（反向回滚）"""
        for op in reversed(self.operations):
            try:
                await op['compensate']()
                logger.info(f"补偿操作成功: {op['type']}")
            except Exception as e:
                logger.error(f"补偿操作失败: {op['type']}, {e}")
```

---

### 方案3: 最终一致性 + 定期校验

```python
class ConsistencyChecker:
    """数据一致性检查器"""
    
    async def check_and_repair(self, db: AsyncSession):
        """检查并修复双库不一致"""
        
        # 1. 查找PostgreSQL中有vector_id但Milvus中不存在的chunk
        orphan_chunks = await self._find_orphan_chunks(db)
        logger.info(f"发现孤立chunk: {len(orphan_chunks)}个")
        
        # 2. 查找Milvus中有向量但PostgreSQL中没有chunk的记录
        orphan_vectors = await self._find_orphan_vectors(db)
        logger.info(f"发现孤立向量: {len(orphan_vectors)}个")
        
        # 3. 修复策略
        for chunk in orphan_chunks:
            # 选项A: 删除chunk记录
            await db.delete(chunk)
            # 选项B: 重新向量化
            # await self._revectorize_chunk(chunk)
        
        for vector_id in orphan_vectors:
            # 删除孤立向量
            await self.milvus.delete_by_vector_ids([vector_id])
        
        await db.commit()
        logger.info("一致性修复完成")
    
    async def _find_orphan_chunks(self, db: AsyncSession) -> List[DocumentChunk]:
        """查找孤立的chunk记录"""
        # 查询所有有vector_id的chunk
        query = select(DocumentChunk).where(
            DocumentChunk.vector_id.isnot(None)
        )
        result = await db.execute(query)
        chunks = result.scalars().all()
        
        # 批量检查Milvus中是否存在
        vector_ids = [chunk.vector_id for chunk in chunks]
        existing_ids = await self.milvus.check_existence(vector_ids)
        
        # 找出不存在的
        orphans = [
            chunk for chunk in chunks 
            if chunk.vector_id not in existing_ids
        ]
        
        return orphans
```

**定时任务配置：**
```python
# app/tasks/consistency_tasks.py

from celery import shared_task

@shared_task(name="check_consistency")
def check_consistency_task():
    """定期检查双库一致性"""
    checker = ConsistencyChecker()
    
    async def _run():
        async with AsyncSessionLocal() as db:
            await checker.check_and_repair(db)
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(_run())

# 配置：每天凌晨3点执行
# celery beat schedule:
# 'check-consistency': {
#     'task': 'check_consistency',
#     'schedule': crontab(hour=3, minute=0),
# }
```

---

### 方案4: 幂等性设计

```python
async def vectorize_document(self, document_id: int, db: AsyncSession):
    """幂等的向量化操作"""
    
    # 1. 检查是否已经向量化
    document = await db.get(Document, document_id)
    if document.is_vectorized:
        logger.info(f"文档已向量化，跳过: {document_id}")
        return {'success': True, 'message': 'already_vectorized'}
    
    # 2. 查找是否有残留的chunk
    existing_chunks = await db.execute(
        select(DocumentChunk).where(DocumentChunk.document_id == document_id)
    )
    chunks = existing_chunks.scalars().all()
    
    if chunks:
        # 清理残留数据
        logger.warning(f"发现残留chunk，清理中: {len(chunks)}个")
        
        # 清理Milvus
        vector_ids = [c.vector_id for c in chunks if c.vector_id]
        if vector_ids:
            await self.milvus.delete_by_vector_ids(vector_ids)
        
        # 清理PostgreSQL
        for chunk in chunks:
            await db.delete(chunk)
        await db.commit()
    
    # 3. 执行向量化
    # ... 正常流程
```

---

## 📊 推荐的综合方案

### 短期优化（立即实施）

1. **添加回滚逻辑**
   ```python
   # 在vectorize_service中添加Milvus清理
   except Exception as e:
       if milvus_vector_ids:
           await self.milvus.delete_by_vector_ids(milvus_vector_ids)
   ```

2. **添加一致性检查命令**
   ```bash
   # 手动执行检查修复
   python manage.py check-consistency --fix
   ```

3. **删除操作使用事务**
   ```python
   async def delete_document(self, db: AsyncSession, document_id: int):
       async with db.begin():  # 显式事务
           # 所有操作在同一事务中
           ...
   ```

### 中期优化（1-2周内）

1. **实现两阶段提交逻辑**
2. **添加定期一致性检查任务**
3. **添加监控告警**

### 长期优化（1-2个月内）

1. **引入分布式事务管理器**（如Seata）
2. **实现事件溯源模式**
3. **添加数据版本控制**

---

## 🎯 立即行动清单

### ✅ 优先级P0（必须修复）

1. 向量化失败时清理Milvus数据
2. 删除操作添加事务保护
3. 添加一致性检查工具

### ⚠️ 优先级P1（应该修复）

1. 实现两阶段提交
2. 添加幂等性检查
3. 定期一致性校验任务

### 💡 优先级P2（可选优化）

1. 引入分布式事务
2. 事件溯源
3. 完整的补偿事务框架

---

## 总结

**当前状态：** ❌ **无法保证双库数据一致性**

**主要问题：**
1. 写入不是原子操作
2. 异常处理不完整
3. 缺少回滚机制
4. 无定期检查修复

**推荐方案：**
- 短期：添加回滚逻辑 + 一致性检查工具
- 中期：实现两阶段提交
- 长期：分布式事务管理

**现状证明：**
日志中的WARNING已证实双库存在不一致！
