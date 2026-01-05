# 常见问题 (FAQ)

本文档收集了用户最常遇到的问题和解决方案。

## 🚀 安装和部署

### Q1: Docker 启动失败，提示端口被占用？

**错误信息**：
```
Error: Bind for 0.0.0.0:5432 failed: port is already allocated
```

**解决方案**：

```bash
# 方案1: 修改 docker-compose.yml 中的端口映射
vim docker-compose.yml

# 找到对应服务，修改端口
postgres:
  ports:
    - "5434:5432"  # 将 5433 改为其他可用端口

# 方案2: 停止占用端口的服务
# 查找占用端口的进程
lsof -i :5432
# 或
netstat -an | grep 5432

# 停止进程
kill -9 <PID>
```

### Q2: Milvus 一直显示 unhealthy？

**问题表现**：
```bash
docker-compose ps
# milvus    ... (unhealthy)
```

**原因和解决**：

```bash
# 1. Milvus 启动需要时间（90-120秒）
# 等待更长时间

# 2. 检查日志
docker-compose logs milvus

# 3. 常见问题：内存不足
# 增加 Docker 内存限制（至少 4GB）

# 4. 重启 Milvus
docker-compose restart etcd minio-milvus milvus

# 5. 检查健康状态
curl http://localhost:9091/healthz
```

### Q3: API 返回 401 Unauthorized？

**错误信息**：
```json
{"detail": "Invalid API-key provided"}
```

**解决方案**：

```bash
# 1. 检查 .env 文件
cat .env | grep QWEN_API_KEY
# 应该看到：QWEN_API_KEY=sk-xxx

# 2. 检查环境变量是否加载
docker-compose exec app env | grep QWEN_API_KEY

# 3. 如果没有，重启服务重新加载环境变量
docker-compose down
docker-compose up -d

# 4. 验证 API Key 是否有效
curl https://dashscope.aliyuncs.com/api/v1/services/embeddings/text-embedding/text-embedding \
  -H "Authorization: Bearer sk-your-key" \
  -H "Content-Type: application/json" \
  -d '{"model":"text-embedding-v3","input":{"texts":["测试"]}}'
```

## 📄 文档管理

### Q4: 上传文档后一直显示 "processing"？

**排查步骤**：

```bash
# 1. 检查 Celery Worker 状态
docker-compose ps celery_worker
# 应该是 "Up"

# 2. 查看 Worker 日志
docker-compose logs celery_worker | tail -50

# 常见错误：
# - API Key 未配置或无效
# - Embedding 服务超时
# - 文档解析失败

# 3. 检查任务队列
docker exec kb_redis redis-cli LLEN celery
# 如果数字一直增长，说明任务积压

# 4. 重启 Worker
docker-compose restart celery_worker

# 5. 手动检查文档状态
curl http://localhost:8000/api/v1/documents/<document_id>
```

### Q5: 支持哪些文档格式？

**当前支持的格式**：

| 格式 | 扩展名 | 解析质量 | 备注 |
|------|--------|----------|------|
| PDF | .pdf | ⭐⭐⭐⭐⭐ | 推荐矢量文本 PDF |
| Word | .docx | ⭐⭐⭐⭐ | 支持 Office 2007+ |
| 文本 | .txt | ⭐⭐⭐⭐⭐ | 纯文本，最快 |
| Markdown | .md | ⭐⭐⭐⭐⭐ | 技术文档推荐 |

**不推荐或不支持**：
- ❌ 扫描版 PDF（需要 OCR）
- ❌ 图片文件（.jpg, .png）
- ❌ 老版本 Word（.doc）
- ❌ Excel 文件（.xlsx, .xls）

### Q6: 如何处理大文件（>50MB）？

**建议方案**：

```python
# 方案1: 拆分大文件
def split_large_file(file_path: str, chunk_size_mb: int = 10):
    """将大文件拆分成小文件"""
    chunk_size = chunk_size_mb * 1024 * 1024
    
    with open(file_path, 'rb') as f:
        chunk_num = 0
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            
            chunk_file = f"{file_path}.part{chunk_num}"
            with open(chunk_file, 'wb') as cf:
                cf.write(chunk)
            
            # 上传分块
            upload_document(chunk_file)
            chunk_num += 1

# 方案2: 增加超时时间
# 修改 docker-compose.yml
celery_worker:
  command: celery -A app.tasks.celery_app worker \
    --loglevel=info \
    --task-time-limit=7200  # 2小时

# 方案3: 使用流式上传
async def upload_large_file(file_path: str):
    async with aiofiles.open(file_path, 'rb') as f:
        async with httpx.AsyncClient(timeout=None) as client:
            await client.post(
                "http://localhost:8000/api/v1/documents/upload",
                files={"file": f},
                timeout=httpx.Timeout(None)
            )
```

### Q7: 文档重复上传怎么办？

**系统行为**：

```python
# 系统通过 MD5 自动去重
# 相同文件会返回已存在的文档

# 示例：
upload("document.pdf")  # 返回 document_id=1
upload("document.pdf")  # 返回相同的 document_id=1（不会重复处理）

# 如果需要强制重新上传：
# 1. 删除旧文档
curl -X DELETE http://localhost:8000/api/v1/documents/1

# 2. 重新上传
upload("document.pdf")  # 会创建新的 document_id=2
```

## 🔍 搜索问题

### Q8: 搜索返回空结果？

**排查步骤**：

```bash
# 1. 检查文档是否处理完成
curl http://localhost:8000/api/v1/documents/
# 确认 status 为 "completed"

# 2. 降低相似度阈值
curl -X POST http://localhost:8000/api/v1/search/vector \
  -d '{"query": "测试", "min_score": 0.0}'  # 将 min_score 设为 0

# 3. 增加 top_k
curl -X POST http://localhost:8000/api/v1/search/vector \
  -d '{"query": "测试", "top_k": 50}'  # 增加召回数量

# 4. 检查 Milvus 中的数据
docker exec kb_app python3 << EOF
from app.utils.milvus_client import milvus_client
stats = milvus_client.get_collection_stats()
print(f"Milvus 中有 {stats['row_count']} 条记录")
EOF

# 5. 重建 BM25 索引
curl -X POST http://localhost:8000/api/v1/search/bm25/rebuild
```

### Q9: 哪种搜索策略最好？

**策略对比**：

```python
# 1. Vector Search（向量搜索）
适用场景：
✅ 语义理解："如何提升性能？" vs "性能优化方法"
✅ 同义词匹配："机器学习" vs "ML"
✅ 跨语言理解（未来）
❌ 精确关键词："Python 3.11.0"

# 2. BM25 Search（关键词搜索）
适用场景：
✅ 精确匹配："error code 500"
✅ 专有名词："TensorFlow"
✅ 版本号："v2.1.0"
❌ 语义理解："怎么做" vs "如何实现"

# 3. Hybrid Search（混合搜索）⭐ 推荐
适用场景：
✅ 综合搜索
✅ 生产环境
✅ 不确定查询类型
性能：略慢但更准确

# 实践建议：
default_strategy = "hybrid"  # 默认使用混合

# 特殊场景才切换：
if is_exact_match_query(query):
    strategy = "bm25"
elif is_semantic_query(query):
    strategy = "vector"
```

### Q10: Rerank 什么时候使用？

**使用决策树**：

```python
def should_use_rerank(
    top_k: int,
    use_case: str,
    latency_requirement: str
) -> bool:
    """判断是否应该使用 Rerank"""
    
    # 1. 数据量小，不需要
    if top_k < 10:
        return False
    
    # 2. 对延迟敏感，不推荐
    if latency_requirement == "realtime":  # < 100ms
        return False
    
    # 3. 批量处理，成本高
    if use_case == "batch_processing":
        return False
    
    # 4. 其他情况推荐使用
    return True

# 示例：
# 搜索框（用户交互） -> use_rerank=True
# API 批量查询 -> use_rerank=False
# 移动端（网络慢） -> use_rerank=False
```

## ⚡ 性能问题

### Q11: 搜索速度慢怎么优化？

**优化checklist**：

```bash
# 1. 检查 Milvus 索引
# 确保已创建 HNSW 索引

# 2. 减小搜索范围
# 使用 folder_ids 或 document_ids 过滤
curl -X POST http://localhost:8000/api/v1/search/vector \
  -d '{"query": "test", "folder_ids": [1, 2], "top_k": 10}'

# 3. 禁用 Rerank（如果不需要）
curl -X POST http://localhost:8000/api/v1/recall/test \
  -d '{"query": "test", "use_rerank": false}'

# 4. 使用缓存
# 实现应用层缓存（Redis）

# 5. 调整 top_k
# 更小的 top_k = 更快的响应
top_k = 10  # 而不是 100

# 6. 数据库连接池
# 检查 docker-compose.yml 中的配置
environment:
  - DATABASE_POOL_SIZE=20
```

### Q12: 内存占用过高？

**排查和优化**：

```bash
# 1. 检查各服务内存使用
docker stats

# 2. 常见内存占用大户：
# - Milvus（向量索引）
# - PostgreSQL（连接和缓存）
# - Celery Worker（处理大文件）

# 3. 优化 Milvus 内存
# 修改 docker-compose.yml
milvus:
  environment:
    - CACHE_SIZE=2048  # 降低缓存大小（MB）

# 4. 优化 Celery 并发
celery_worker:
  command: celery -A app.tasks.celery_app worker \
    --concurrency=2 \  # 降低并发数
    --max-tasks-per-child=100  # 定期回收 worker

# 5. 限制 PostgreSQL 连接
postgres:
  command: postgres -c max_connections=50

# 6. 定期清理
# 删除旧文档和向量
```

## 🔧 运维问题

### Q13: 如何备份数据？

**完整备份方案**：

```bash
#!/bin/bash
# 备份脚本

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups/$DATE"
mkdir -p $BACKUP_DIR

echo "开始备份..."

# 1. 备份 PostgreSQL
echo "备份数据库..."
docker exec kb_postgres pg_dump -U postgres knowledge_db \
  > $BACKUP_DIR/database.sql

# 2. 备份 MinIO 文件
echo "备份文件存储..."
docker run --rm -v /backups:/backup \
  --network knowledge-manager-service_default \
  minio/mc mirror kb-minio/documents /backup/$DATE/minio/

# 3. 备份配置
echo "备份配置文件..."
cp .env $BACKUP_DIR/
cp docker-compose.yml $BACKUP_DIR/

# 4. 导出 Milvus 数据（可选）
# 使用 Milvus Backup 工具

# 5. 压缩备份
echo "压缩备份..."
tar -czf $BACKUP_DIR.tar.gz $BACKUP_DIR/
rm -rf $BACKUP_DIR/

echo "备份完成: $BACKUP_DIR.tar.gz"
```

### Q14: 如何升级系统？

**升级步骤**：

```bash
# 1. 备份数据（重要！）
./backup.sh

# 2. 停止服务
docker-compose down

# 3. 拉取最新代码
git pull origin main

# 4. 更新 Docker 镜像
docker-compose pull

# 5. 数据库迁移（如果有）
docker-compose run app alembic upgrade head

# 6. 重启服务
docker-compose up -d

# 7. 验证
curl http://localhost:8000/health
docker-compose ps

# 8. 检查日志
docker-compose logs -f app
```

### Q15: 生产环境部署建议？

**生产环境检查清单**：

```yaml
# 1. 安全配置
✅ 修改默认密码
✅ 启用 HTTPS
✅ 配置防火墙
✅ 使用密钥管理服务

# 2. 性能优化
✅ 调整 Worker 数量
✅ 启用缓存
✅ 配置连接池
✅ 创建数据库索引

# 3. 高可用
✅ 使用负载均衡
✅ 数据库主从复制
✅ MinIO 集群模式
✅ Milvus 集群模式

# 4. 监控运维
✅ 配置监控告警
✅ 日志收集和分析
✅ 定期备份
✅ 灾难恢复计划

# 5. 资源规划
✅ CPU: 8 核+
✅ 内存: 16GB+
✅ 磁盘: 500GB+ SSD
✅ 网络: 1Gbps+
```

## 🐛 错误代码

### 常见错误和解决方案

#### E001: Connection Refused

```bash
# 错误：requests.exceptions.ConnectionError: Connection refused

# 原因：服务未启动或端口错误
# 解决：
docker-compose ps  # 检查服务状态
docker-compose up -d  # 启动服务
```

#### E002: Timeout Error

```bash
# 错误：TimeoutError: Task timeout

# 原因：任务执行时间过长
# 解决：增加超时时间
celery_worker:
  command: celery -A app.tasks.celery_app worker \
    --task-time-limit=3600
```

#### E003: Out of Memory

```bash
# 错误：MemoryError or OOM Killed

# 原因：内存不足
# 解决：
# 1. 增加 Docker 内存限制
# 2. 减少并发数
# 3. 优化内存配置
```

## 📞 获取帮助

如果以上答案没有解决你的问题：

1. **查看文档**
   - [开发指南](Development-Setup)
   - [架构文档](Architecture-Overview)
   - [最佳实践](Best-Practices)

2. **搜索已有问题**
   - [GitHub Issues](https://github.com/yourusername/knowledge-manager-service/issues)

3. **提问**
   - [GitHub Discussions](https://github.com/yourusername/knowledge-manager-service/discussions)

4. **报告 Bug**
   - [提交 Issue](https://github.com/yourusername/knowledge-manager-service/issues/new/choose)

---

**最后更新**: 2026-01-05
