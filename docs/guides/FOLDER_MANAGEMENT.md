# 文件夹管理功能指南

## 📋 功能概述

文件夹管理功能允许您按场景对文档进行分类管理，支持：
- 创建多级文件夹结构
- 场景标签（research, product, legal等）
- 按文件夹上传和检索文档
- 文件夹级别的统计信息
- 向量检索时按文件夹过滤

## 🏗️ 数据库设计

### Folders 表
```sql
CREATE TABLE folders (
    id INTEGER PRIMARY KEY,
    name VARCHAR(255) UNIQUE NOT NULL,
    description TEXT,
    parent_id INTEGER REFERENCES folders(id) ON DELETE CASCADE,
    scene VARCHAR(100),  -- 场景标签
    document_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Documents 表（新增字段）
```sql
ALTER TABLE documents ADD COLUMN folder_id INTEGER REFERENCES folders(id) ON DELETE SET NULL;
```

### Document_Chunks 表（新增字段）
```sql
ALTER TABLE document_chunks ADD COLUMN folder_id INTEGER;  -- 冗余字段，便于检索
```

## 🚀 快速开始

### 1. 运行数据库迁移

```bash
# 应用文件夹功能迁移
docker exec kb_app alembic upgrade add_folder_support
```

### 2. 创建文件夹

```bash
# 创建研究类文件夹
curl -X POST "http://localhost:8000/api/v1/folders/" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "AI研究资料",
    "description": "人工智能相关研究论文和资料",
    "scene": "research"
  }'

# 响应
{
  "id": 1,
  "name": "AI研究资料",
  "description": "人工智能相关研究论文和资料",
  "scene": "research",
  "parent_id": null,
  "document_count": 0,
  "created_at": "2024-12-30T10:00:00Z",
  "updated_at": "2024-12-30T10:00:00Z"
}
```

### 3. 上传文档到文件夹

```bash
# 上传文档到指定文件夹
curl -X POST "http://localhost:8000/api/v1/documents/upload?folder_id=1" \
  -F "file=@research_paper.pdf"

# 响应
{
  "document_id": 10,
  "filename": "research_paper.pdf",
  "status": "pending",
  "task_id": "abc-123-def",
  "message": "文件上传成功"
}
```

### 4. 按文件夹检索

```bash
# 在特定文件夹中搜索
curl -X POST "http://localhost:8000/api/v1/search/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "机器学习算法",
    "top_k": 10,
    "folder_ids": [1, 2],
    "use_rerank": true
  }'
```

## 📚 API 参考

### 文件夹管理API

#### 1. 创建文件夹

```http
POST /api/v1/folders/
Content-Type: application/json

{
  "name": "folder_name",
  "description": "folder description",
  "scene": "research|product|legal|medical",
  "parent_id": null
}
```

#### 2. 获取文件夹列表

```http
GET /api/v1/folders/?skip=0&limit=100&scene=research
```

**查询参数**:
- `skip`: 跳过记录数（默认0）
- `limit`: 返回记录数（默认100）
- `scene`: 按场景过滤
- `parent_id`: 按父文件夹过滤

#### 3. 获取文件夹树

```http
GET /api/v1/folders/tree
```

返回树形结构的文件夹列表。

#### 4. 获取文件夹详情

```http
GET /api/v1/folders/{folder_id}
```

#### 5. 更新文件夹

```http
PUT /api/v1/folders/{folder_id}
Content-Type: application/json

{
  "name": "new_name",
  "description": "new description",
  "scene": "product"
}
```

#### 6. 删除文件夹

```http
DELETE /api/v1/folders/{folder_id}?force=false
```

**查询参数**:
- `force`: 是否强制删除（即使有文档）。false时如有文档则报错，true时将文档的folder_id设为null。

#### 7. 获取文件夹统计

```http
GET /api/v1/folders/{folder_id}/stats
```

**响应**:
```json
{
  "folder_id": 1,
  "folder_name": "AI研究资料",
  "document_count": 25,
  "vectorized_count": 20,
  "total_chunks": 500,
  "scene": "research"
}
```

#### 8. 获取文件夹中的文档

```http
GET /api/v1/folders/{folder_id}/documents?skip=0&limit=20
```

### 文档管理API（更新）

#### 上传文档（支持folder_id）

```http
POST /api/v1/documents/upload?folder_id=1&auto_vectorize=true
Content-Type: multipart/form-data

file: <file_data>
```

#### 列出文档（支持folder_id过滤）

```http
GET /api/v1/documents/?folder_id=1&status=completed
```

### 搜索API（更新）

#### 语义搜索（支持folder_ids过滤）

```http
POST /api/v1/search/
Content-Type: application/json

{
  "query": "search query",
  "top_k": 10,
  "folder_ids": [1, 2, 3],
  "recall_strategy": "hybrid",
  "use_rerank": true
}
```

**folder_ids参数说明**:
- 指定要搜索的文件夹ID列表
- 如果为null或空，则搜索所有文档
- 向量检索时会自动过滤这些文件夹的chunk

## 💡 使用场景

### 场景1: 多部门文档管理

```bash
# 1. 创建部门文件夹
curl -X POST "http://localhost:8000/api/v1/folders/" \
  -H "Content-Type: application/json" \
  -d '{"name": "研发部", "scene": "research"}'

curl -X POST "http://localhost:8000/api/v1/folders/" \
  -H "Content-Type: application/json" \
  -d '{"name": "产品部", "scene": "product"}'

curl -X POST "http://localhost:8000/api/v1/folders/" \
  -H "Content-Type: application/json" \
  -d '{"name": "法务部", "scene": "legal"}'

# 2. 上传部门文档
curl -X POST "http://localhost:8000/api/v1/documents/upload?folder_id=1" \
  -F "file=@tech_doc.pdf"

curl -X POST "http://localhost:8000/api/v1/documents/upload?folder_id=2" \
  -F "file=@product_spec.docx"

# 3. 按部门搜索
curl -X POST "http://localhost:8000/api/v1/search/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "产品需求",
    "folder_ids": [2],  # 只搜索产品部
    "top_k": 10
  }'
```

### 场景2: 项目管理

```bash
# 1. 创建项目文件夹
curl -X POST "http://localhost:8000/api/v1/folders/" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "AI助手项目",
    "description": "智能客服AI助手项目文档",
    "scene": "product"
  }'

# 2. 创建子文件夹
curl -X POST "http://localhost:8000/api/v1/folders/" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "需求文档",
    "parent_id": 1,
    "scene": "product"
  }'

curl -X POST "http://localhost:8000/api/v1/folders/" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "技术文档",
    "parent_id": 1,
    "scene": "research"
  }'

# 3. 获取项目文件夹树
curl "http://localhost:8000/api/v1/folders/tree"
```

### 场景3: 知识分类

```bash
# 创建知识分类文件夹
CATEGORIES=("机器学习" "深度学习" "自然语言处理" "计算机视觉")

for category in "${CATEGORIES[@]}"; do
  curl -X POST "http://localhost:8000/api/v1/folders/" \
    -H "Content-Type: application/json" \
    -d "{
      \"name\": \"$category\",
      \"scene\": \"research\"
    }"
done

# 批量上传分类文档
curl -X POST "http://localhost:8000/api/v1/documents/upload?folder_id=1" \
  -F "file=@ml_paper1.pdf"

curl -X POST "http://localhost:8000/api/v1/documents/upload?folder_id=1" \
  -F "file=@ml_paper2.pdf"
```

## 🔍 高级检索

### 1. 多文件夹联合检索

```bash
curl -X POST "http://localhost:8000/api/v1/search/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "神经网络架构",
    "folder_ids": [1, 2, 3],  # 搜索多个文件夹
    "top_k": 20,
    "recall_strategy": "hybrid"
  }'
```

### 2. 场景过滤 + 文件夹过滤

```python
import httpx

# 先获取指定场景的所有文件夹
async with httpx.AsyncClient() as client:
    # 获取research场景的所有文件夹
    folders_response = await client.get(
        "http://localhost:8000/api/v1/folders/",
        params={"scene": "research", "limit": 100}
    )
    folders = folders_response.json()
    folder_ids = [f["id"] for f in folders["items"]]
    
    # 在这些文件夹中搜索
    search_response = await client.post(
        "http://localhost:8000/api/v1/search/",
        json={
            "query": "transformer模型",
            "folder_ids": folder_ids,
            "top_k": 10
        }
    )
```

### 3. 按文件夹聚合结果

```python
from collections import defaultdict

# 搜索结果
results = search_response.json()["results"]

# 按文件夹聚合
folder_results = defaultdict(list)
for result in results:
    folder_id = result.get("folder_id")
    folder_results[folder_id].append(result)

# 显示每个文件夹的结果
for folder_id, docs in folder_results.items():
    print(f"文件夹 {folder_id}: {len(docs)} 个结果")
```

## 📊 向量化流程

### 向量化时folder_id的处理

1. **文档上传**: 指定folder_id
2. **向量化任务**: 
   - 从Document表读取folder_id
   - 在创建DocumentChunk时，冗余存储folder_id
3. **Milvus存储**:
   - 在Milvus schema中包含folder_id字段
   - 支持按folder_id过滤检索

### Milvus Schema更新

```python
# 需要在Milvus collection schema中添加folder_id字段
from pymilvus import FieldSchema, CollectionSchema

fields = [
    FieldSchema(name="id", dtype=DataType.INT64, is_primary=True),
    FieldSchema(name="document_id", dtype=DataType.INT64),
    FieldSchema(name="chunk_index", dtype=DataType.INT64),
    FieldSchema(name="folder_id", dtype=DataType.INT64),  # 新增
    FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=768),
    FieldSchema(name="content", dtype=DataType.VARCHAR, max_length=65535),
    FieldSchema(name="metadata", dtype=DataType.JSON)
]
```

## ⚙️ 配置说明

### 环境变量

无需额外环境变量，使用现有数据库连接。

### 数据库迁移

```bash
# 查看迁移状态
docker exec kb_app alembic current

# 应用迁移
docker exec kb_app alembic upgrade add_folder_support

# 回滚迁移（如需要）
docker exec kb_app alembic downgrade -1
```

## 🎯 最佳实践

### 1. 文件夹命名规范

- 使用清晰的中文名称
- 避免特殊字符
- 保持简洁（建议20字以内）

### 2. 场景标签使用

推荐的场景标签：
- `research`: 研究资料、论文、技术文档
- `product`: 产品文档、需求文档
- `legal`: 法律文件、合同
- `medical`: 医疗资料
- `financial`: 财务文档
- `hr`: 人力资源文档
- `operations`: 运营文档

### 3. 文件夹层级

- 建议不超过3层嵌套
- 每个文件夹文档数量控制在1000以内
- 超过1000个文档考虑拆分文件夹

### 4. 检索优化

- 明确场景时，使用folder_ids过滤
- 跨场景搜索时，不指定folder_ids
- 结合scene标签快速定位文件夹

## 🐛 故障排查

### 问题1: 文件夹创建失败

```bash
# 错误: 文件夹名称已存在
# 解决: 使用唯一的文件夹名称或查询现有文件夹
curl "http://localhost:8000/api/v1/folders/" | jq '.items[] | {id, name}'
```

### 问题2: 文档上传时folder_id不存在

```bash
# 错误: 文件夹ID 999 不存在
# 解决: 先验证文件夹是否存在
curl "http://localhost:8000/api/v1/folders/999"
```

### 问题3: 删除文件夹时有文档

```bash
# 错误: 文件夹中有文档
# 解决1: 先删除或移动文档
curl -X DELETE "http://localhost:8000/api/v1/documents/1"

# 解决2: 强制删除（文档folder_id设为null）
curl -X DELETE "http://localhost:8000/api/v1/folders/1?force=true"
```

## 📈 性能优化

### 1. 索引优化

```sql
-- 文件夹索引
CREATE INDEX idx_folders_scene ON folders(scene);
CREATE INDEX idx_folders_parent_id ON folders(parent_id);

-- 文档索引
CREATE INDEX idx_documents_folder_id ON documents(folder_id);

-- 分块索引
CREATE INDEX idx_chunks_folder_id ON document_chunks(folder_id);
```

### 2. 查询优化

- 使用文件夹统计API而不是实时count
- 缓存文件夹树结构
- 分页查询大量文档

### 3. 向量检索优化

- folder_ids不要太多（建议<10个）
- 结合其他过滤条件缩小范围
- 使用合适的top_k值

## 🔄 数据迁移

### 为现有文档分配文件夹

```python
import asyncio
from app.core.database.base import AsyncSessionLocal
from app.models.document import Document
from app.models.folder import Folder
from sqlalchemy import select

async def migrate_documents():
    async with AsyncSessionLocal() as db:
        # 1. 创建默认文件夹
        default_folder = Folder(
            name="未分类文档",
            description="历史文档默认分类",
            scene="general"
        )
        db.add(default_folder)
        await db.commit()
        await db.refresh(default_folder)
        
        # 2. 更新所有未分类文档
        result = await db.execute(
            select(Document).where(Document.folder_id == None)
        )
        documents = result.scalars().all()
        
        for doc in documents:
            doc.folder_id = default_folder.id
        
        await db.commit()
        print(f"已迁移 {len(documents)} 个文档")

# 运行迁移
asyncio.run(migrate_documents())
```

## 📚 相关文档

- [API Reference](../api/API.md)
- [Deployment Guide](./DEPLOYMENT.md)
- [Development Guide](../development/DEVELOPMENT.md)

---

**Last Updated**: 2024-12-30
