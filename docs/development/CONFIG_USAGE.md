# 文档配置参数完整说明

## 🎯 配置已修复

前端现在会正确收集并传递所有配置参数到后端。

## 📋 配置参数分类

### 1. 分块配置（Chunk Config）

这些参数控制文档如何被分割成小块：

| 参数 | 前端ID | 默认值 | 说明 | 传递到后端 |
|------|--------|--------|------|-----------|
| 分段模式 | `chunk-mode` | `auto` | 自动/自定义分段规则 | ❌ 仅前端使用 |
| 分段最大长度 | `chunk-size` | `1024` | 每个分块的最大字符数 | ✅ 传递 |
| 分段重叠长度 | `chunk-overlap` | `50` | 相邻分块重叠字符数 | ✅ 传递 |
| 分段标识符 | `chunk-separator` | `\n\n` | 用于识别段落边界 | ✅ 传递 |
| 文本预处理 | `enable-preprocessing` | `true` | 去除多余空格等 | ❌ 仅前端使用 |

**后端使用**: 这些参数在向量化任务中使用，控制文档如何分块。

### 2. 索引配置（Index Config）

| 参数 | 前端ID | 默认值 | 说明 | 传递到后端 |
|------|--------|--------|------|-----------|
| 索引方式 | `index-mode` | `high-quality` | 高质量/经济模式 | ❌ 仅前端显示 |
| Embedding模型 | `embedding-model` | `text-embedding-3-large` | 向量模型 | ❌ 暂未实现 |

**说明**: embedding_model参数需要后端扩展支持，目前使用配置文件中的默认模型。

### 3. 检索配置（Recall Config）

这些参数保存到文档的metadata中，在召回/检索时使用：

| 参数 | 前端ID | 默认值 | 说明 | 保存位置 |
|------|--------|--------|------|----------|
| 启用向量检索 | `enable-vector-search` | `true` | 是否使用向量相似度检索 | ✅ metadata.recall_config |
| 启用Rerank | `enable-rerank` | `false` | 是否使用Rerank模型 | ✅ metadata.recall_config |
| Top K | `default-top-k` | `5` | 返回最相关的前K个结果 | ✅ metadata.recall_config |
| Score阈值 | `score-threshold` | `0.5` | 过滤低相关度结果(0-1) | ✅ metadata.recall_config |
| 启用全文检索 | `enable-fulltext` | `false` | 是否使用BM25全文检索 | ✅ metadata.recall_config |

**后端保存位置**: `document.metadata['recall_config']`

## 🔄 数据流

### 上传流程

```
用户填写配置
    ↓
前端收集配置 (app.js)
    ↓
构建URL参数
    ↓
POST /api/v1/documents/upload?chunk_size=1024&enable_vector_search=true&...
    ↓
后端接收参数 (documents.py)
    ├─→ 分块参数 → 传递给Celery任务
    └─→ 检索参数 → 保存到document.metadata
```

### 向量化流程

```
Celery任务接收 document_id + chunk_config
    ↓
从MinIO下载文件
    ↓
解析文档内容
    ↓
使用chunk_config分块
    ↓
生成向量并存储到Milvus
```

### 检索流程

```
用户发起检索请求
    ↓
从document.metadata读取recall_config
    ↓
应用配置进行检索：
    ├─→ enable_vector_search: 是否使用向量检索
    ├─→ enable_rerank: 是否使用Rerank
    ├─→ default_top_k: 返回结果数量
    ├─→ score_threshold: 分数阈值
    └─→ enable_fulltext: 是否使用BM25
```

## 🧪 测试验证

### 1. 检查前端配置收集

在浏览器Console中应该看到：

```javascript
📝 收集的配置参数: {
  chunk_mode: "auto",
  chunk_size: 1024,
  chunk_overlap: 50,
  chunk_separator: "\n\n",
  enable_preprocessing: true,
  index_mode: "high-quality",
  embedding_model: "text-embedding-3-large",
  enable_vector_search: true,
  enable_rerank: false,
  default_top_k: 5,
  score_threshold: 0.5,
  enable_fulltext: false
}

✅ 分块配置: {
  chunk_size: 1024,
  chunk_overlap: 50,
  chunk_separator: "\n\n"
}

✅ 检索配置: {
  enable_vector_search: true,
  enable_rerank: false,
  default_top_k: 5,
  score_threshold: 0.5,
  enable_fulltext: false
}

🚀 开始上传文档...
📄 文件: test.txt (1.23 KB)
🔗 请求URL: http://localhost:8000/api/v1/documents/upload?auto_vectorize=true&chunk_size=1024&...
📦 URL参数: {...}
```

### 2. 验证后端接收

查看后端日志：

```bash
docker-compose logs --tail=20 app
```

应该看到参数被正确接收。

### 3. 验证metadata保存

上传文档后查询：

```bash
curl http://localhost:8000/api/v1/documents/{document_id} | jq '.metadata'
```

应该看到：

```json
{
  "recall_config": {
    "enable_vector_search": true,
    "enable_rerank": false,
    "default_top_k": 5,
    "score_threshold": 0.5,
    "enable_fulltext": false
  }
}
```

## 📝 使用示例

### 示例1：快速上传（使用默认配置）

直接点击"开始上传"，使用所有默认值。

### 示例2：自定义分块大小

1. 修改"分段最大长度"为 `512`
2. 修改"分段重叠长度"为 `100`
3. 点击"开始上传"

结果：文档会被分成更小的块（512字符），相邻块重叠100字符。

### 示例3：启用Rerank提升检索精度

1. 勾选"启用 Rerank 模型"
2. 设置"Top K"为 `10`
3. 点击"开始上传"

结果：检索时会先返回10个结果，然后用Rerank模型重新排序，提升精度。

### 示例4：精确查询场景

1. 勾选"启用全文检索（BM25）"
2. 设置"Score 阈值"为 `0.7`（更严格）
3. 点击"开始上传"

结果：检索时结合关键词匹配和向量检索，只返回高相关度结果。

## ⚙️ 高级配置建议

### 场景1：长文档（如论文、报告）

```
chunk_size: 1024-2048
chunk_overlap: 100-200
enable_vector_search: true
enable_rerank: true
default_top_k: 10
```

### 场景2：短文档（如FAQ、知识点）

```
chunk_size: 256-512
chunk_overlap: 50
enable_vector_search: true
enable_fulltext: true
default_top_k: 5
```

### 场景3：代码文档

```
chunk_size: 512
chunk_overlap: 50
chunk_separator: "\n\n" (保留代码块结构)
enable_vector_search: true
default_top_k: 3
```

## 🔍 故障排查

### 问题1：配置没有传递到后端

**检查**：查看浏览器Console中的请求URL
**解决**：确认localStorage中api_base_url正确（http://localhost:8000）

### 问题2：metadata为空

**检查**：`curl http://localhost:8000/api/v1/documents/{id} | jq '.metadata'`
**解决**：确认后端已重启并应用新代码

### 问题3：向量化失败

**检查**：`docker-compose logs celery_worker`
**解决**：确认chunk_size和chunk_overlap参数合理（chunk_size > chunk_overlap）

## 📚 相关文件

- **前端配置页面**: `frontend/index.html` (line 307-446)
- **前端配置收集**: `frontend/app.js` (line 507-580)
- **后端API**: `app/api/v1/documents.py` (line 21-115)
- **Celery任务**: `app/tasks/document_tasks.py` (line 38-42)
- **向量化服务**: `app/services/vectorize/service.py` (line 35-40)

---

**修复日期**: 2025-12-31
**状态**: ✅ 已完成
**验证**: 配置参数正确收集和传递
