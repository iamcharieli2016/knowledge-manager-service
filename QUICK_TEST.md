# 🧪 文档上传快速测试指南

## ✅ 问题已修复

**问题**: 文档状态一直显示"处理中"  
**原因**: Embedding模型名称配置错误 (`text-embedding-v3` → `qwen3-embedding-4b`)  
**状态**: 🎉 已修复并重启服务

---

## 🚀 立即测试

### 1. 打开前端 (5秒)

```bash
# 如果前端服务未启动
cd /Users/lifenghua/work/jy/project/knowledge-manager-service/frontend
python3 serve.py
```

访问: http://localhost:8080

### 2. 清除配置缓存 (10秒)

在浏览器Console (F12) 中执行：
```javascript
localStorage.clear();
location.reload();
```

### 3. 上传测试文档 (30秒)

1. 点击 **"上传文档"** 按钮
2. 选择任意txt文件
3. 保持默认配置或自定义：
   ```
   分段最大长度: 1024
   分段重叠长度: 50
   启用向量检索: ✅
   Top K: 5
   Score阈值: 0.5
   ```
4. 点击 **"下一步"**
5. 点击 **"开始上传"**

### 4. 验证结果 (5-30秒)

#### 浏览器Console应显示：

```
📝 收集的配置参数: {chunk_size: 1024, chunk_overlap: 50, ...}
✅ 分块配置: {chunk_size: 1024, chunk_overlap: 50, ...}
✅ 检索配置: {enable_vector_search: true, ...}
🚀 开始上传文档...
📄 文件: test.txt (1.23 KB)
🔗 请求URL: http://localhost:8000/api/v1/documents/upload?...
Response status: 200 ✅
✅ 上传成功
```

#### 文档列表应显示：

- **状态变化**: "处理中" → "已完成" (约5-30秒)
- **类型**: TXT
- **文件夹**: (如果指定)
- **大小**: 正确显示

---

## 🔍 如果仍有问题

### 问题1: 状态仍然是"处理中"

**检查Celery日志**:
```bash
cd /Users/lifenghua/work/jy/project/knowledge-manager-service
docker-compose logs --tail=50 celery_worker | grep -i "error\|failed"
```

**可能原因**:
- API Key无效或过期
- Milvus服务未启动
- MinIO服务未启动

### 问题2: 上传失败 (HTTP 4xx/5xx)

**检查后端日志**:
```bash
docker-compose logs --tail=50 app | grep -i "error"
```

**可能原因**:
- 文件格式不支持
- 文件夹ID不存在
- 网络连接问题

### 问题3: "failed to fetch"

**检查API配置**:
```javascript
// 浏览器Console
console.log(localStorage.getItem('api_base_url'))
// 应该是: http://localhost:8000
```

**修复**:
```bash
# 确保后端服务运行在8000端口
curl http://localhost:8000/health
```

---

## 📊 配置参数说明

### 分段设置 (影响分块和检索)

| 参数 | 默认值 | 说明 | 建议 |
|------|--------|------|------|
| 分段最大长度 | 1024 | 每块字符数 | 长文档用1024-2048，短文档用256-512 |
| 分段重叠长度 | 50 | 相邻块重叠 | 通常是chunk_size的5-10% |
| 分段标识符 | `\n\n` | 段落分隔 | 保持默认即可 |

### 检索设置 (影响召回精度)

| 参数 | 默认值 | 说明 | 建议 |
|------|--------|------|------|
| 启用向量检索 | ✅ | 必须开启 | 必选 |
| 启用Rerank | ❌ | 提升精度 | 高精度场景开启 |
| Top K | 5 | 返回结果数 | 5-10适合大多数场景 |
| Score阈值 | 0.5 | 过滤低分 | 0.5为平衡，0.7为严格 |
| 全文检索 | ❌ | BM25 | 精确查询时开启 |

---

## ✅ 验证配置是否生效

### 方法1: 查看数据库

```bash
docker-compose exec app python -c "
from app.core.database.base import SessionLocal
from app.models.document import Document
db = SessionLocal()
doc = db.query(Document).order_by(Document.id.desc()).first()
print(f'最新文档ID: {doc.id}')
print(f'状态: {doc.status}')
print(f'分块数: {doc.chunk_count}')
print(f'检索配置: {doc.metadata.get(\"recall_config\")}')
"
```

### 方法2: API查询

```bash
# 获取最新文档ID
DOC_ID=$(curl -s http://localhost:8000/api/v1/documents | jq '.documents[0].id')

# 查看详情
curl -s http://localhost:8000/api/v1/documents/$DOC_ID | jq '.metadata.recall_config'
```

**预期输出**:
```json
{
  "enable_vector_search": true,
  "enable_rerank": false,
  "default_top_k": 5,
  "score_threshold": 0.5,
  "enable_fulltext": false
}
```

---

## 🎯 成功标准

- ✅ 文档上传不报错
- ✅ 状态在30秒内变为"已完成"
- ✅ Console显示完整的配置信息
- ✅ metadata中正确保存recall_config
- ✅ 文档列表正确显示文件信息

---

## 📚 相关文档

- 完整分析报告: `CONFIG_ANALYSIS_REPORT.md`
- 配置使用说明: `CONFIG_USAGE.md`
- 后端API文档: http://localhost:8000/docs

---

**最后更新**: 2026-01-04  
**状态**: ✅ 配置已修复，可以开始测试
