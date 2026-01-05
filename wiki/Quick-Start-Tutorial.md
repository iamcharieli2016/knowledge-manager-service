# 快速入门教程

5分钟快速体验 Knowledge Manager Service 的核心功能。

## 🎯 学习目标

完成本教程后，你将学会：

- ✅ 部署并启动系统
- ✅ 上传第一个文档
- ✅ 执行向量搜索
- ✅ 使用混合召回
- ✅ 管理文件夹

## 📋 前提条件

- 已安装 Docker 和 Docker Compose
- 拥有 Qwen API Key ([免费获取](https://dashscope.aliyun.com))

## 🚀 第一步：部署系统

### 1. 克隆并配置

```bash
# 克隆项目
git clone https://github.com/yourusername/knowledge-manager-service.git
cd knowledge-manager-service

# 配置环境变量
cp .env.example .env

# 编辑 .env，设置你的 API Key
vim .env
```

在 `.env` 中设置：

```bash
QWEN_API_KEY=sk-your-actual-api-key-here
RERANK_API_KEY=sk-your-actual-api-key-here
```

### 2. 一键启动

```bash
# 启动所有服务
./start.sh

# 等待服务就绪（约2-3分钟）
# 看到 "✅ All services are ready!" 即可
```

### 3. 验证部署

```bash
# 健康检查
curl http://localhost:8000/health

# 预期输出：
# {"status":"healthy","version":"0.1.0",...}
```

访问 API 文档：http://localhost:8000/docs

## 📄 第二步：上传文档

### 方式一：使用 Swagger UI（推荐新手）

1. 打开 http://localhost:8000/docs
2. 找到 **POST /api/v1/documents/upload**
3. 点击 "Try it out"
4. 选择文件上传
5. 点击 "Execute"

### 方式二：使用 curl

```bash
# 创建测试文档
cat > test.txt << 'EOF'
人工智能（Artificial Intelligence，AI）是计算机科学的一个分支。
它企图了解智能的实质，并生产出一种新的能以人类智能相似的方式做出反应的智能机器。
机器学习是人工智能的核心，是使计算机具有智能的根本途径。
深度学习是机器学习的一个重要分支，通过多层神经网络进行学习。
EOF

# 上传文档
curl -X POST "http://localhost:8000/api/v1/documents/upload" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@test.txt"
```

**响应示例**：

```json
{
  "id": 1,
  "filename": "test.txt",
  "file_type": "text/plain",
  "status": "processing",
  "task_id": "abc-123-def-456",
  "created_at": "2026-01-05T13:00:00"
}
```

### 检查处理状态

```bash
# 查看文档列表
curl http://localhost:8000/api/v1/documents/

# 等待 status 变为 "completed"
# 通常需要 5-30 秒，取决于文档大小
```

## 🔍 第三步：搜索文档

### 1. 向量语义搜索

```bash
curl -X POST "http://localhost:8000/api/v1/search/vector" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "什么是机器学习？",
    "top_k": 5,
    "min_score": 0.5
  }'
```

**响应示例**：

```json
{
  "query": "什么是机器学习？",
  "results": [
    {
      "document_id": 1,
      "chunk_index": 2,
      "content": "机器学习是人工智能的核心，是使计算机具有智能的根本途径。",
      "score": 0.92,
      "metadata": {"filename": "test.txt"}
    }
  ],
  "total": 1,
  "search_type": "vector",
  "took_ms": 45.2
}
```

### 2. BM25 关键词搜索

```bash
curl -X POST "http://localhost:8000/api/v1/search/bm25" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "深度学习",
    "top_k": 5
  }'
```

### 3. 混合召回（推荐）

结合向量和关键词搜索，获得更好的结果：

```bash
curl -X POST "http://localhost:8000/api/v1/search/hybrid" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "人工智能的应用",
    "top_k": 10,
    "fusion_strategy": "rrf"
  }'
```

**融合策略**：
- `rrf`: Reciprocal Rank Fusion（推荐）
- `weighted`: 加权融合
- `max`: 最大分数

## 📁 第四步：文件夹管理

### 1. 创建文件夹

```bash
curl -X POST "http://localhost:8000/api/v1/folders/" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "AI研究",
    "description": "人工智能相关文档"
  }'
```

**响应**：

```json
{
  "id": 1,
  "name": "AI研究",
  "description": "人工智能相关文档"
}
```

### 2. 上传到指定文件夹

```bash
curl -X POST "http://localhost:8000/api/v1/documents/upload?folder_id=1" \
  -F "file=@another_doc.pdf"
```

### 3. 在文件夹中搜索

```bash
curl -X POST "http://localhost:8000/api/v1/search/vector" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "机器学习",
    "folder_ids": [1],
    "top_k": 10
  }'
```

## 🎯 第五步：测试召回效果

使用召回测试接口，对比不同策略：

```bash
curl -X POST "http://localhost:8000/api/v1/recall/test" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "深度学习的原理",
    "recall_strategy": "hybrid",
    "top_k": 5,
    "use_rerank": true
  }'
```

**策略对比**：

| 策略 | 适用场景 | 优点 | 缺点 |
|------|---------|------|------|
| `vector` | 语义理解 | 理解同义词、上下文 | 对关键词不敏感 |
| `bm25` | 精确匹配 | 快速、关键词准确 | 无语义理解 |
| `hybrid` | 综合场景 | 结合两者优势 | 计算量较大 |

## 📊 第六步：监控和管理

### 查看 Celery 任务

访问 Flower 监控：http://localhost:5555

### 查看 MinIO 存储

访问 MinIO 控制台：http://localhost:9003
- 用户名: `minioadmin`
- 密码: `minioadmin`

### 查看数据库

```bash
# 连接 PostgreSQL
docker exec -it kb_postgres psql -U postgres -d knowledge_db

# 查询文档
SELECT id, filename, status FROM documents;

# 查询 chunks
SELECT COUNT(*) FROM document_chunks;
```

## 🧪 实战练习

### 练习1：批量上传

上传多个文档并组织到文件夹：

```bash
# 1. 创建文件夹
folder_id=$(curl -X POST "http://localhost:8000/api/v1/folders/" \
  -H "Content-Type: application/json" \
  -d '{"name": "技术文档"}' | jq -r '.id')

# 2. 批量上传
for file in *.pdf; do
  curl -X POST "http://localhost:8000/api/v1/documents/upload?folder_id=$folder_id" \
    -F "file=@$file"
  sleep 2
done
```

### 练习2：构建问答系统

```python
import requests

def ask_question(question: str) -> str:
    """基于知识库回答问题"""
    
    # 1. 召回相关文档
    response = requests.post(
        "http://localhost:8000/api/v1/search/hybrid",
        json={
            "query": question,
            "top_k": 3,
            "use_rerank": True
        }
    )
    
    results = response.json()["results"]
    
    # 2. 构建上下文
    context = "\n\n".join([r["content"] for r in results])
    
    # 3. 调用 LLM 生成答案（示例）
    # answer = llm.generate(f"基于以下内容回答：{context}\n\n问题：{question}")
    
    return context

# 使用示例
answer = ask_question("什么是深度学习？")
print(answer)
```

### 练习3：性能测试

```bash
# 安装 Apache Bench
# macOS: brew install httpd
# Linux: apt-get install apache2-utils

# 压力测试搜索接口
ab -n 100 -c 10 -p query.json -T application/json \
  http://localhost:8000/api/v1/search/vector

# query.json 内容：
# {"query": "测试查询", "top_k": 10}
```

## ✅ 检查清单

完成教程后，确认你已经：

- [x] 成功启动所有服务
- [x] 上传并处理了第一个文档
- [x] 执行了向量、BM25、混合三种搜索
- [x] 创建了文件夹并组织文档
- [x] 访问了 Swagger UI、Flower、MinIO 控制台
- [x] 理解了不同召回策略的区别

## 🚀 下一步

- 📖 阅读 [开发环境搭建](Development-Setup) 学习本地开发
- 🏗️ 了解 [系统架构](Architecture-Overview) 深入理解设计
- 🎨 查看 [最佳实践](Best-Practices) 优化使用方式
- 🔧 学习 [API 扩展](API-Extensions) 实现自定义功能

## ❓ 常见问题

### Q1: 文档一直显示 "processing" 状态？

**排查步骤**：

```bash
# 1. 检查 Celery Worker 日志
docker-compose logs celery_worker

# 2. 检查 API Key 是否配置正确
docker exec kb_app env | grep QWEN_API_KEY

# 3. 重启 Worker
docker-compose restart celery_worker
```

### Q2: 搜索返回空结果？

**可能原因**：

1. 文档还在处理中（检查 status）
2. 查询相似度太低（降低 min_score）
3. BM25 索引未构建（重建索引）

```bash
# 重建 BM25 索引
curl -X POST http://localhost:8000/api/v1/search/bm25/rebuild
```

### Q3: 如何提高搜索准确率？

**优化建议**：

1. 使用混合召回 + Rerank
2. 调整 top_k 参数（建议 20-50）
3. 优化文档分块策略
4. 使用文件夹过滤减小搜索范围

## 🎉 恭喜！

你已经掌握了 Knowledge Manager Service 的基本使用！

继续探索更多高级功能，或者开始构建你自己的智能应用吧！

---

**相关教程**:
- [生产环境部署](Production-Configuration)
- [性能优化指南](Performance-Optimization)
- [故障排查](Troubleshooting)
