# 系统架构

本文档详细介绍 Knowledge Manager Service 的系统架构设计。

## 🏗️ 整体架构

### 架构图

```
┌─────────────────────────────────────────────────────────────────┐
│                         Client Layer                             │
│  (Web App / Mobile App / Third-party Services)                  │
└────────────────────────┬────────────────────────────────────────┘
                         │ HTTP/HTTPS
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                      API Gateway Layer                           │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              FastAPI Application                          │  │
│  │  ┌─────────┬─────────┬─────────┬─────────┬─────────┐    │  │
│  │  │Documents│ Search  │ Folders │ Recall  │  Admin  │    │  │
│  │  │   API   │   API   │   API   │  Test   │   API   │    │  │
│  │  └─────────┴─────────┴─────────┴─────────┴─────────┘    │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────┬────────────────────────────────────────┘
                         │
          ┌──────────────┼──────────────┐
          │              │              │
          ▼              ▼              ▼
┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│   Service   │  │   Service   │  │   Service   │
│    Layer    │  │    Layer    │  │    Layer    │
├─────────────┤  ├─────────────┤  ├─────────────┤
│  Document   │  │   Recall    │  │   Vector    │
│  Service    │  │   Service   │  │   Service   │
├─────────────┤  ├─────────────┤  ├─────────────┤
│   Parser    │  │   Vector    │  │  Embedding  │
│   Service   │  │   Recall    │  │   Client    │
├─────────────┤  ├─────────────┤  ├─────────────┤
│  Chunking   │  │    BM25     │  │   Rerank    │
│   Service   │  │   Recall    │  │   Client    │
├─────────────┤  ├─────────────┤  ├─────────────┤
│   Folder    │  │   Hybrid    │  │             │
│   Service   │  │   Recall    │  │             │
└──────┬──────┘  └──────┬──────┘  └──────┬──────┘
       │                │                │
       └────────────────┼────────────────┘
                        │
          ┌─────────────┼─────────────┐
          │             │             │
          ▼             ▼             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Data & Storage Layer                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │PostgreSQL│  │  Milvus  │  │  MinIO   │  │  Redis   │       │
│  │ (Meta)   │  │ (Vector) │  │  (File)  │  │ (Cache)  │       │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘       │
└─────────────────────────────────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Background Task Layer                         │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                   Celery Workers                          │  │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐         │  │
│  │  │ Document   │  │ Embedding  │  │ Indexing   │         │  │
│  │  │ Processing │  │   Task     │  │   Task     │         │  │
│  │  └────────────┘  └────────────┘  └────────────┘         │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────────┐
│                    External Services                             │
│  ┌────────────┐  ┌────────────┐  ┌────────────┐               │
│  │ Qwen API   │  │  OpenAI    │  │  Zhipu AI  │               │
│  │ (Embedding)│  │    API     │  │    API     │               │
│  └────────────┘  └────────────┘  └────────────┘               │
└─────────────────────────────────────────────────────────────────┘
```

## 🔄 数据流设计

### 1. 文档上传流程

```
User → Upload File
  ↓
FastAPI Document API
  ↓
┌─ Check MD5 (Deduplication)
│
├─ Save to MinIO (Object Storage)
│
├─ Save Metadata to PostgreSQL
│   (document_id, filename, status='pending')
│
└─ Trigger Celery Task (Async)
    ↓
  Celery Worker
    ↓
  ┌─ Parse Document (PDF/Word/TXT/MD)
  │
  ├─ Chunk Text (4 strategies available)
  │
  ├─ Generate Embeddings (Qwen API)
  │   └─ Batch processing (50 chunks/request)
  │
  ├─ Store Vectors to Milvus
  │   └─ Snowflake ID for consistency
  │
  ├─ Store Chunks to PostgreSQL
  │   └─ Same Snowflake ID
  │
  ├─ Build BM25 Index (jieba + rank-bm25)
  │
  └─ Update Status to 'completed'
```

### 2. 向量搜索流程

```
User Query → Search API
  ↓
┌─ Generate Query Embedding (Qwen)
│
├─ Vector Search (Milvus)
│   └─ HNSW Index, Top-K retrieval
│
├─ Filter by metadata (document_id, folder_id)
│
├─ Fetch chunk content (PostgreSQL)
│
├─ (Optional) Rerank (Qwen Rerank API)
│
└─ Return Results (JSON)
```

### 3. 混合召回流程

```
User Query → Hybrid Search API
  ↓
┌─ Parallel Execution:
│  ├─ Vector Recall (Milvus)
│  │   └─ Top 100 results
│  │
│  └─ BM25 Recall (PostgreSQL + jieba)
│      └─ Top 50 results
│
├─ Fusion Strategy:
│  ├─ RRF (Reciprocal Rank Fusion)
│  ├─ Weighted Score
│  └─ Max Score
│
├─ (Optional) Rerank
│
└─ Return Top-K Results
```

## 🗄️ 数据库设计

### PostgreSQL 表结构

#### 1. documents 表

```sql
CREATE TABLE documents (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    file_type VARCHAR(50),
    file_size BIGINT,
    md5_hash VARCHAR(32) UNIQUE,
    minio_key VARCHAR(500),
    status VARCHAR(50) DEFAULT 'pending',
    folder_id INTEGER REFERENCES folders(id),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_documents_status ON documents(status);
CREATE INDEX idx_documents_folder_id ON documents(folder_id);
CREATE INDEX idx_documents_md5 ON documents(md5_hash);
```

#### 2. document_chunks 表

```sql
CREATE TABLE document_chunks (
    chunk_id BIGINT PRIMARY KEY,  -- Snowflake ID
    document_id INTEGER REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    content_vector VECTOR(1024),  -- pgvector extension
    metadata JSONB,
    created_at TIMESTAMP DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_chunks_document_id ON document_chunks(document_id);
CREATE INDEX idx_chunks_vector ON document_chunks 
    USING ivfflat (content_vector vector_cosine_ops);
CREATE INDEX idx_chunks_content_gin ON document_chunks 
    USING gin(to_tsvector('chinese', content));  -- 全文索引
```

#### 3. folders 表

```sql
CREATE TABLE folders (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    parent_id INTEGER REFERENCES folders(id),
    created_at TIMESTAMP DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_folders_parent_id ON folders(parent_id);
```

### Milvus Collection 设计

```python
{
    "collection_name": "documents",
    "schema": {
        "fields": [
            {
                "name": "id",
                "type": "INT64",
                "is_primary": True,
                "auto_id": False  # 使用 Snowflake ID
            },
            {
                "name": "document_id",
                "type": "INT64"
            },
            {
                "name": "folder_id",
                "type": "INT64"
            },
            {
                "name": "chunk_index",
                "type": "INT64"
            },
            {
                "name": "embedding",
                "type": "FLOAT_VECTOR",
                "dim": 1024  # qwen3-embedding-4b dimension
            }
        ]
    },
    "index": {
        "type": "HNSW",
        "metric_type": "COSINE",
        "params": {
            "M": 16,
            "efConstruction": 200
        }
    }
}
```

## 🔐 数据一致性设计

### Snowflake ID 算法

```
┌─────────────────────────────────────────────────────────────┐
│  64-bit Snowflake ID                                         │
│  ┌──────────────┬─────────┬─────────┬─────────────────────┐ │
│  │  Timestamp   │ Worker  │Sequence │      Reserved       │ │
│  │   (41 bits)  │(10 bits)│(12 bits)│     (1 bit)         │ │
│  └──────────────┴─────────┴─────────┴─────────────────────┘ │
│  │              │         │         │                       │
│  │              │         │         └─ Sign bit (0)        │
│  │              │         └─ 4096 IDs/ms per worker        │
│  │              └─ 1024 workers max                         │
│  └─ ~69 years from epoch (2020-01-01)                       │
└─────────────────────────────────────────────────────────────┘
```

### 两阶段提交

```python
async def insert_with_consistency(chunks):
    """两阶段提交保证一致性"""
    
    # Phase 1: 生成 Snowflake IDs
    chunk_ids = [generate_snowflake_id() for _ in chunks]
    
    try:
        # Phase 2a: 插入 PostgreSQL
        await db.execute(
            "INSERT INTO document_chunks ..."
        )
        
        # Phase 2b: 插入 Milvus
        await milvus_client.insert(
            collection_name="documents",
            data=[{"id": id, ...} for id in chunk_ids]
        )
        
        # 提交事务
        await db.commit()
        
    except Exception as e:
        # 回滚 PostgreSQL
        await db.rollback()
        
        # 删除 Milvus 中的数据
        await milvus_client.delete(
            expr=f"id in {chunk_ids}"
        )
        
        raise e
```

## 🚀 性能优化策略

### 1. 数据库优化

- **PostgreSQL**
  - 使用连接池 (asyncpg)
  - GIN 索引加速全文检索 (7x faster)
  - 分区表（未来）

- **Milvus**
  - HNSW 索引
  - 合理的 M 和 efConstruction 参数
  - 批量插入 (batch_size=100)

### 2. 缓存策略

- **Redis 缓存**
  - 热门查询结果 (TTL: 1小时)
  - Embedding 结果 (TTL: 24小时)
  - BM25 索引缓存

### 3. 异步处理

- **Celery 任务队列**
  - 文档解析异步化
  - Embedding 批量生成
  - 最大并发数: 4 workers

### 4. 批处理优化

```python
# Embedding 批处理
BATCH_SIZE = 50
for i in range(0, len(chunks), BATCH_SIZE):
    batch = chunks[i:i+BATCH_SIZE]
    embeddings = await embedding_client.embed(batch)
```

## 🔌 扩展性设计

### 1. 插件化架构

```python
# 可插拔的 Embedding Provider
class EmbeddingProvider(ABC):
    @abstractmethod
    async def embed(self, texts: List[str]) -> List[List[float]]:
        pass

# 实现
class QwenProvider(EmbeddingProvider):
    async def embed(self, texts):
        # Qwen implementation
        pass

class OpenAIProvider(EmbeddingProvider):
    async def embed(self, texts):
        # OpenAI implementation
        pass
```

### 2. 策略模式

```python
# 可扩展的召回策略
class RecallStrategy(ABC):
    @abstractmethod
    async def recall(self, query, top_k):
        pass

# 实现不同策略
class VectorRecall(RecallStrategy): ...
class BM25Recall(RecallStrategy): ...
class HybridRecall(RecallStrategy): ...
```

## 📊 监控指标

### 关键指标

1. **性能指标**
   - API 响应时间 (P50, P95, P99)
   - 向量检索延迟
   - Embedding 生成时间

2. **业务指标**
   - 文档上传成功率
   - 搜索准确率 (Precision@K)
   - 任务队列长度

3. **资源指标**
   - CPU 使用率
   - 内存使用率
   - 磁盘 I/O
   - 网络带宽

## 🔮 未来演进

### 短期计划 (3个月)

- [ ] 添加用户认证和权限管理
- [ ] 实现多租户隔离
- [ ] 优化大文件处理

### 中期计划 (6个月)

- [ ] 实现分布式部署
- [ ] 添加 GraphQL API
- [ ] 支持更多文档格式

### 长期计划 (12个月)

- [ ] AI 驱动的智能问答
- [ ] 知识图谱集成
- [ ] 多语言支持

---

**相关文档**:
- [数据流设计](Data-Flow-Design)
- [数据一致性](Data-Consistency)
- [性能优化](Performance-Optimization)
