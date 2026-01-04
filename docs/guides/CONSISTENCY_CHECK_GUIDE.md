# 数据一致性检查和修复指南

## 概述

由于系统使用了PostgreSQL和Milvus双库架构，在异常情况下可能出现数据不一致。本指南介绍如何检查和修复这些问题。

---

## 快速开始

### 方式1: 使用API（推荐）

#### 1. 检查一致性

```bash
curl -X POST http://localhost:8000/api/v1/admin/consistency/check
```

**返回示例：**
```json
{
  "status": "completed",
  "orphan_chunks": 15,
  "missing_vector_id": 0,
  "inconsistent_documents": [13, 14],
  "has_issues": true
}
```

#### 2. 模拟修复（不实际修改）

```bash
curl -X POST "http://localhost:8000/api/v1/admin/consistency/repair?dry_run=true"
```

#### 3. 执行实际修复

```bash
curl -X POST "http://localhost:8000/api/v1/admin/consistency/repair?dry_run=false"
```

---

### 方式2: 使用命令行工具

#### 1. 进入容器

```bash
docker-compose exec app bash
```

#### 2. 检查一致性

```bash
python -m app.cli.consistency check
```

**输出示例：**
```
🔍 检查PostgreSQL和Milvus的数据一致性...

============================================================
📊 检查结果：
============================================================
孤立chunk数量:     15
缺失vector_id:     0
不一致文档数:      2

不一致的文档ID: [13, 14]

⚠️  发现数据不一致问题！
💡 运行 'python -m app.cli.consistency repair --dry-run' 查看修复方案
💡 运行 'python -m app.cli.consistency repair' 执行修复
```

#### 3. 模拟修复

```bash
python -m app.cli.consistency repair --dry-run
```

#### 4. 执行实际修复

```bash
python -m app.cli.consistency repair
```

**需要确认：**
```
⚠️  此操作会删除不一致的数据，是否继续? [y/N]:
```

#### 5. 检查单个文档

```bash
python -m app.cli.consistency check-document 14
```

---

## 常见问题

### Q1: 什么情况会导致数据不一致？

**A:** 以下情况可能导致双库不一致：

1. **向量化过程中断**
   - 服务器崩溃
   - 进程被杀死
   - 网络故障

2. **部分操作失败**
   - Milvus插入成功但PostgreSQL失败
   - PostgreSQL提交失败但Milvus已写入

3. **历史遗留问题**
   - 之前的INT32溢出错误
   - 早期版本的bug

---

### Q2: 修复会删除什么数据？

**A:** 修复操作会：

1. **删除孤立的chunk记录**
   - PostgreSQL中有记录但Milvus中无向量的chunk
   - 这些chunk无法被检索，已经是无效数据

2. **标记文档为失败状态**
   - 如果文档的chunks不完整
   - 将`is_vectorized`设置为`false`
   - 将`status`设置为`"failed"`
   - 可以重新上传重新向量化

3. **不会删除**
   - 原始文档文件（MinIO中）
   - Document表记录

---

### Q3: 修复是否安全？

**A:** 是的，修复操作很安全：

1. **建议先使用dry-run模式**
   ```bash
   python -m app.cli.consistency repair --dry-run
   ```
   查看将要执行的操作，不会实际修改数据

2. **修复只删除无效数据**
   - 这些数据已经无法正常使用
   - 删除后可以重新向量化

3. **保留原始文件**
   - 文档文件不会被删除
   - 可以重新处理

---

### Q4: 多久检查一次？

**A:** 建议：

1. **正常情况**
   - 每周检查一次
   - 或在升级后检查

2. **异常情况后立即检查**
   - 服务器异常重启后
   - 数据库迁移后
   - 发现检索异常时

3. **自动化检查**（未来）
   - 可以配置定时任务自动检查
   - 发现问题时发送告警

---

## 修复流程

### 完整修复流程

```bash
# 1. 检查问题
docker-compose exec app python -m app.cli.consistency check

# 2. 模拟修复（查看会做什么）
docker-compose exec app python -m app.cli.consistency repair --dry-run

# 3. 执行修复
docker-compose exec app python -m app.cli.consistency repair

# 4. 再次检查（确认修复成功）
docker-compose exec app python -m app.cli.consistency check

# 5. （可选）重新向量化失败的文档
# 在前端重新上传这些文档
```

---

## 预防措施

### 已实施的改进

1. **向量化失败时自动回滚**
   ```python
   # app/services/vectorize/service.py
   except Exception as e:
       await db.rollback()  # 回滚PostgreSQL
       await self.milvus.delete_by_document_id(document_id)  # 清理Milvus
   ```

2. **使用BigInteger存储vector_id**
   - 避免INT32溢出问题

3. **一致性检查工具**
   - 定期检查和修复

### 未来改进计划

1. **两阶段提交（2PC）**
   - 更强的一致性保证
   - 预计1-2周实现

2. **定期自动检查**
   - Celery定时任务
   - 发现问题自动告警

3. **分布式事务**
   - 长期目标
   - 更完善的事务管理

---

## 监控和告警

### 日志关键字

关注以下日志：

```
WARNING - 未找到chunk: document_id=X, chunk_id=Y
ERROR - 文档向量化失败
INFO - 已清理Milvus孤立向量
```

### 健康检查

定期访问一致性检查API：

```bash
# 添加到监控系统
curl http://localhost:8000/api/v1/admin/consistency/check
```

如果`has_issues: true`，发送告警。

---

## 故障案例和解决方案

### 案例1: 向量化过程中服务重启

**现象：**
```
WARNING - 未找到chunk: document_id=14, chunk_id=1
```

**原因：**
- 向量化过程中Milvus已插入向量
- 但PostgreSQL事务未提交
- 服务重启导致事务回滚

**解决：**
```bash
python -m app.cli.consistency repair
```

### 案例2: INT32溢出历史问题

**现象：**
- 文档状态显示"processing"
- 但实际已有向量数据
- chunk记录缺失

**原因：**
- 历史版本使用INT32存储vector_id
- Milvus返回的64位ID导致溢出

**解决：**
1. 执行一致性修复
2. 重新上传文档
3. 新版本已修复（使用BigInteger）

---

## 总结

### ✅ 已解决的问题

1. 向量化失败时的回滚机制
2. 一致性检查和修复工具
3. API和CLI两种使用方式

### ⚠️ 当前限制

1. 修复会删除不一致的数据（需要重新向量化）
2. 无法恢复已丢失的向量数据
3. 检查过程可能较慢（大量数据时）

### 🔮 未来展望

1. 两阶段提交保证原子性
2. 自动化检查和告警
3. 更完善的事务管理
