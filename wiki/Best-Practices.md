# 最佳实践

本文档总结了使用 Knowledge Manager Service 的最佳实践和经验教训。

## 📄 文档管理

### 1. 文档格式选择

**推荐格式优先级**：

```
1. PDF (矢量文本) ⭐⭐⭐⭐⭐
   - 保留格式，解析准确
   - 适合：论文、报告、书籍

2. Markdown ⭐⭐⭐⭐⭐
   - 纯文本，解析最快
   - 适合：技术文档、笔记

3. Word (DOCX) ⭐⭐⭐⭐
   - 格式丰富，解析稳定
   - 适合：合同、规范文档

4. TXT ⭐⭐⭐
   - 简单快速，无格式
   - 适合：纯文本内容

❌ 避免：
- 扫描版 PDF（OCR 质量不稳定）
- 老版本 DOC（兼容性差）
- 复杂格式的 Excel
```

### 2. 文档大小控制

```python
# 推荐的文档大小
OPTIMAL_SIZE = {
    "min": "1KB",      # 太小的文档信息量不足
    "optimal": "100KB-10MB",  # 最佳范围
    "max": "100MB"     # 系统限制
}

# 大文件处理建议
if file_size > 50 * 1024 * 1024:  # > 50MB
    # 方案1: 拆分文件
    split_large_file(file, chunk_size=10*1024*1024)
    
    # 方案2: 增加超时时间
    task_timeout = 3600  # 1小时
```

### 3. 文档命名规范

```bash
# ✅ 推荐的命名方式
AI_研究报告_2024Q1_v1.0.pdf
产品需求文档_用户系统_20240105.docx
技术文档_API设计_final.md

# ❌ 避免的命名方式
报告.pdf                    # 过于简单
document (1) copy.docx      # 包含特殊字符
非常长的文件名超过一百个字符这样会导致存储和显示问题.pdf
```

### 4. 去重策略

系统通过 MD5 自动去重，但建议：

```python
# 上传前检查重复
import hashlib

def check_duplicate(file_path: str) -> bool:
    """检查文件是否已存在"""
    md5 = hashlib.md5(open(file_path, 'rb').read()).hexdigest()
    
    response = requests.get(
        f"http://localhost:8000/api/v1/documents/?md5={md5}"
    )
    
    return response.json()["total"] > 0

# 使用
if not check_duplicate("new_doc.pdf"):
    upload_file("new_doc.pdf")
else:
    print("文件已存在，跳过上传")
```

## 📁 文件夹组织

### 1. 层级结构设计

```
推荐的文件夹结构（不超过3层）：

企业知识库/
├── 产品文档/
│   ├── 需求文档/
│   ├── 设计文档/
│   └── 测试文档/
├── 技术文档/
│   ├── 后端/
│   ├── 前端/
│   └── 运维/
└── 市场资料/
    ├── 竞品分析/
    └── 行业报告/
```

### 2. 文件夹命名

```bash
# ✅ 清晰的命名
技术文档-后端开发
产品需求-2024Q1
客户案例-金融行业

# ❌ 模糊的命名
文档
新建文件夹
temp
```

### 3. 按场景组织

```python
# 方案1: 按项目组织
folders = {
    "项目A": ["需求", "设计", "开发", "测试"],
    "项目B": ["需求", "设计", "开发", "测试"]
}

# 方案2: 按部门组织
folders = {
    "研发部": ["技术文档", "代码规范"],
    "产品部": ["需求文档", "原型设计"],
    "市场部": ["宣传资料", "案例分析"]
}

# 方案3: 按时间组织
folders = {
    "2024": ["Q1", "Q2", "Q3", "Q4"],
    "2025": ["Q1", "Q2", "Q3", "Q4"]
}
```

## 🔍 搜索优化

### 1. 选择合适的召回策略

```python
# 场景1: 精确匹配关键词
# 示例: "查找包含 'Python 3.11' 的文档"
strategy = "bm25"
response = search(query="Python 3.11", strategy="bm25")

# 场景2: 语义理解
# 示例: "如何提升系统性能？"
strategy = "vector"
response = search(query="如何提升系统性能", strategy="vector")

# 场景3: 综合搜索（推荐）
# 示例: "机器学习算法优化"
strategy = "hybrid"
response = search(
    query="机器学习算法优化",
    strategy="hybrid",
    use_rerank=True  # 启用重排序
)
```

### 2. Top-K 参数调优

```python
# 根据场景选择 top_k

# 场景1: 快速预览（移动端）
top_k = 5

# 场景2: 普通搜索（Web端）
top_k = 10-20

# 场景3: 深度研究（专业用户）
top_k = 50-100

# 示例：动态调整
def dynamic_top_k(query_length: int) -> int:
    """根据查询长度动态调整"""
    if query_length < 10:
        return 10  # 短查询，少量结果
    elif query_length < 50:
        return 20  # 中等查询
    else:
        return 50  # 长查询，需要更多上下文
```

### 3. 使用过滤器

```python
# ✅ 推荐：使用文件夹过滤
response = search(
    query="API设计",
    folder_ids=[1, 2, 3],  # 限制在特定文件夹
    top_k=20
)

# ✅ 推荐：使用文档过滤
response = search(
    query="系统架构",
    document_ids=[10, 20, 30],  # 限制在特定文档
    top_k=10
)

# 性能提升：
# - 减少搜索范围
# - 提高相关性
# - 降低延迟
```

### 4. Rerank 使用建议

```python
# 何时使用 Rerank？

# ✅ 推荐使用：
scenarios = [
    "用户直接交互的搜索场景",
    "需要高精度的问答系统",
    "数据量较大时（top_k > 20）",
    "混合召回结果排序"
]

# ❌ 不推荐使用：
scenarios = [
    "批量处理任务（成本高）",
    "实时性要求极高（增加延迟）",
    "已有很好的相关性（性价比低）"
]

# 最佳实践
response = search(
    query="问题",
    strategy="hybrid",
    top_k=50,           # 先召回较多结果
    use_rerank=True,    # 使用 Rerank 精排
    rerank_top_k=10     # 只返回 top 10
)
```

## ⚡ 性能优化

### 1. 批量操作

```python
# ❌ 避免：逐个上传
for file in files:
    upload_document(file)
    time.sleep(1)  # 太慢！

# ✅ 推荐：批量上传
async def batch_upload(files: List[str], batch_size: int = 10):
    """批量上传文档"""
    for i in range(0, len(files), batch_size):
        batch = files[i:i+batch_size]
        tasks = [upload_document(f) for f in batch]
        await asyncio.gather(*tasks)
        
batch_upload(files)
```

### 2. 缓存策略

```python
# 实现查询缓存
import hashlib
from functools import lru_cache

class SearchCache:
    def __init__(self, ttl: int = 3600):
        self.cache = {}
        self.ttl = ttl
    
    def get_cache_key(self, query: str, **kwargs) -> str:
        """生成缓存键"""
        key_str = f"{query}:{sorted(kwargs.items())}"
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def get(self, query: str, **kwargs):
        """获取缓存"""
        key = self.get_cache_key(query, **kwargs)
        if key in self.cache:
            result, timestamp = self.cache[key]
            if time.time() - timestamp < self.ttl:
                return result
        return None
    
    def set(self, query: str, result, **kwargs):
        """设置缓存"""
        key = self.get_cache_key(query, **kwargs)
        self.cache[key] = (result, time.time())

# 使用
cache = SearchCache(ttl=1800)  # 30分钟缓存

def search_with_cache(query: str, **kwargs):
    # 先查缓存
    cached = cache.get(query, **kwargs)
    if cached:
        return cached
    
    # 调用API
    result = api_search(query, **kwargs)
    
    # 存入缓存
    cache.set(query, result, **kwargs)
    return result
```

### 3. 连接池优化

```python
# 使用连接池
import httpx

# ✅ 推荐：复用连接
async with httpx.AsyncClient(
    timeout=30.0,
    limits=httpx.Limits(
        max_keepalive_connections=20,
        max_connections=100
    )
) as client:
    # 多个请求复用连接
    tasks = [
        client.post("/api/v1/search/", json=query)
        for query in queries
    ]
    results = await asyncio.gather(*tasks)

# ❌ 避免：每次创建新连接
for query in queries:
    async with httpx.AsyncClient() as client:
        await client.post("/api/v1/search/", json=query)
```

### 4. 数据预热

```bash
# 系统启动后，预热常用查询
curl -X POST http://localhost:8000/api/v1/search/vector \
  -d '{"query": "常见问题1", "top_k": 10}'

curl -X POST http://localhost:8000/api/v1/search/vector \
  -d '{"query": "常见问题2", "top_k": 10}'

# 预热 BM25 索引
curl -X POST http://localhost:8000/api/v1/search/bm25/rebuild
```

## 🔐 安全实践

### 1. API Key 管理

```bash
# ✅ 推荐：使用环境变量
export QWEN_API_KEY=sk-xxx
docker-compose up -d

# ✅ 推荐：使用密钥管理服务
# AWS Secrets Manager, HashiCorp Vault, etc.

# ❌ 避免：硬编码
QWEN_API_KEY = "sk-xxx"  # 不要这样做！

# ❌ 避免：提交到 Git
git add .env  # .env 应该在 .gitignore 中
```

### 2. 数据访问控制

```python
# 实现基于文件夹的权限控制
class FolderPermission:
    def __init__(self, user_id: int):
        self.user_id = user_id
    
    def can_access(self, folder_id: int) -> bool:
        """检查用户是否有权访问文件夹"""
        # 从数据库查询权限
        permissions = db.query(
            f"SELECT * FROM folder_permissions "
            f"WHERE user_id={self.user_id} AND folder_id={folder_id}"
        )
        return len(permissions) > 0
    
    def filter_results(self, results: List[dict]) -> List[dict]:
        """过滤用户无权访问的结果"""
        return [
            r for r in results
            if self.can_access(r["folder_id"])
        ]

# 使用
perm = FolderPermission(user_id=123)
results = search(query="...")
filtered = perm.filter_results(results)
```

### 3. 输入验证

```python
from pydantic import BaseModel, validator

class SearchRequest(BaseModel):
    query: str
    top_k: int = 10
    
    @validator('query')
    def validate_query(cls, v):
        """验证查询内容"""
        if len(v) < 2:
            raise ValueError("查询至少需要2个字符")
        if len(v) > 500:
            raise ValueError("查询不能超过500个字符")
        # 防止 SQL 注入
        forbidden = ["';", "--", "/*", "*/"]
        if any(f in v for f in forbidden):
            raise ValueError("查询包含非法字符")
        return v
    
    @validator('top_k')
    def validate_top_k(cls, v):
        """验证 top_k 范围"""
        if v < 1 or v > 100:
            raise ValueError("top_k 必须在 1-100 之间")
        return v
```

## 📊 监控和日志

### 1. 关键指标监控

```python
# 使用 Prometheus 暴露指标
from prometheus_client import Counter, Histogram

# 搜索请求计数
search_requests = Counter(
    'search_requests_total',
    'Total search requests',
    ['strategy', 'status']
)

# 搜索延迟
search_latency = Histogram(
    'search_duration_seconds',
    'Search request duration',
    ['strategy']
)

# 在代码中使用
@search_latency.labels(strategy='vector').time()
def vector_search(query: str):
    try:
        result = do_search(query)
        search_requests.labels(strategy='vector', status='success').inc()
        return result
    except Exception:
        search_requests.labels(strategy='vector', status='error').inc()
        raise
```

### 2. 结构化日志

```python
import structlog

logger = structlog.get_logger()

# ✅ 推荐：结构化日志
logger.info(
    "search_completed",
    query=query,
    strategy="hybrid",
    top_k=10,
    took_ms=45.2,
    results_count=8,
    user_id=123
)

# ❌ 避免：非结构化日志
print(f"Search completed: {query}")
```

### 3. 错误追踪

```python
import sentry_sdk

# 集成 Sentry
sentry_sdk.init(
    dsn="your-sentry-dsn",
    traces_sample_rate=0.1,
    environment="production"
)

# 自动捕获异常
try:
    result = search(query)
except Exception as e:
    sentry_sdk.capture_exception(e)
    raise
```

## 🔄 数据备份

### 1. 定期备份

```bash
#!/bin/bash
# backup.sh - 每日备份脚本

DATE=$(date +%Y%m%d)
BACKUP_DIR=/backups/$DATE

# 备份 PostgreSQL
docker exec kb_postgres pg_dump -U postgres knowledge_db > \
    $BACKUP_DIR/postgres_$DATE.sql

# 备份 MinIO（使用 mc 工具）
mc mirror kb-minio/documents $BACKUP_DIR/minio/

# 备份 Milvus（导出集合）
# 使用 Milvus 备份工具

# 压缩备份
tar -czf $BACKUP_DIR.tar.gz $BACKUP_DIR/
```

### 2. 恢复流程

```bash
#!/bin/bash
# restore.sh - 恢复脚本

BACKUP_DATE=20260105

# 恢复 PostgreSQL
docker exec -i kb_postgres psql -U postgres knowledge_db < \
    /backups/$BACKUP_DATE/postgres_$BACKUP_DATE.sql

# 恢复 MinIO
mc mirror /backups/$BACKUP_DATE/minio/ kb-minio/documents

# 恢复 Milvus
# 使用 Milvus 备份工具导入
```

## ✅ 检查清单

在生产环境部署前，确认：

### 基础设置
- [ ] 已设置正确的 API Keys
- [ ] 已配置 .gitignore，不提交敏感信息
- [ ] 已修改默认密码（PostgreSQL, Redis, MinIO）
- [ ] 已启用 HTTPS

### 性能优化
- [ ] 已配置合适的 Worker 数量
- [ ] 已启用缓存
- [ ] 已创建数据库索引
- [ ] 已配置连接池

### 监控运维
- [ ] 已配置日志收集
- [ ] 已启用监控告警
- [ ] 已设置备份计划
- [ ] 已准备恢复流程

### 安全加固
- [ ] 已实施访问控制
- [ ] 已启用输入验证
- [ ] 已配置防火墙
- [ ] 已限制 API 速率

---

**相关文档**:
- [生产环境配置](Production-Configuration)
- [性能调优](Performance-Tuning)
- [安全实践](Security-Best-Practices)
- [监控告警](Monitoring)
