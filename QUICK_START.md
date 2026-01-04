# 🚀 快速开始指南

欢迎使用知识库管理系统！本指南将帮助您快速启动并体验系统的核心功能。

---

## 📋 前提条件

确保已安装以下工具：

- ✅ **Docker & Docker Compose** (推荐)
  ```bash
  docker --version
  docker-compose --version
  ```

- ✅ **Python 3.9+** (本地开发)
  ```bash
  python3 --version
  ```

---

## ⚡ 5分钟快速启动

### 方式1: Docker（推荐）

**一键启动所有服务**：

```bash
# 1. 进入项目目录
cd knowledge-manager-service

# 2. 启动所有服务（后端、MinIO、Milvus、Redis等）
docker-compose up -d

# 3. 等待服务启动（约30秒）
docker-compose ps

# 4. 查看日志（可选）
docker-compose logs -f app

# 5. 访问服务
# - API文档: http://localhost:8000/docs
# - MinIO控制台: http://localhost:9001 (账号: minioadmin/minioadmin)
```

**启动前端界面**：

```bash
# 在新终端中
cd frontend
./start.sh
# 或
python3 -m http.server 8080

# 访问: http://localhost:8080
```

### 方式2: 本地开发

**启动依赖服务**：

```bash
# 只启动MinIO和Milvus
docker-compose up -d minio milvus etcd redis
```

**启动后端**：

```bash
# 安装依赖
pip install -r requirements.txt

# 运行数据库迁移
alembic upgrade head

# 启动API服务
python -m uvicorn app.main:app --reload --port 8000
```

**启动前端**：

```bash
cd frontend
./start.sh
```

---

## 🎯 体验核心功能

### 1️⃣ 创建文件夹

**Web界面方式**：

1. 访问 http://localhost:8080
2. 点击「创建文件夹」
3. 填写：
   - 名称: `AI研究`
   - 描述: `人工智能相关文档`
   - 场景: `research`
4. 点击创建

**API方式**：

```bash
curl -X POST http://localhost:8000/api/v1/folders/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "AI研究",
    "description": "人工智能相关文档",
    "scene": "research"
  }'
```

### 2️⃣ 上传文档

**Web界面方式**：

1. 切换到「文档」页面
2. 点击「上传文档」
3. 选择文件夹: `AI研究`
4. 选择PDF/DOCX/TXT文件
5. 勾选「自动向量化」
6. 点击上传

**API方式**：

```bash
curl -X POST "http://localhost:8000/api/v1/documents/upload?folder_id=1&auto_vectorize=true" \
  -F "file=@your_document.pdf"
```

### 3️⃣ 召回测试

**Web界面方式**：

1. 切换到「召回测试」页面
2. 输入查询: `什么是机器学习？`
3. 选择策略: `混合检索`
4. 设置Top-K: `5`
5. 点击「运行测试」
6. 查看结果和分数

**API方式**：

```bash
curl -X POST http://localhost:8000/api/v1/recall/test \
  -H "Content-Type: application/json" \
  -d '{
    "query": "什么是机器学习？",
    "recall_strategy": "hybrid",
    "top_k": 5
  }'
```

### 4️⃣ 查看统计

**Web界面方式**：

- 在「文件夹」页面顶部查看统计卡片
- 查看总文件夹数、总文档数、已向量化数、总分块数

**API方式**：

```bash
# 所有文件夹统计
curl http://localhost:8000/api/v1/folders/all/stats

# 单个文件夹统计
curl http://localhost:8000/api/v1/folders/1/stats
```

---

## 📊 验证系统状态

### 检查服务状态

```bash
# Docker方式
docker-compose ps

# 应该看到所有服务状态为 Up
```

### 测试API连接

```bash
# 健康检查
curl http://localhost:8000/

# 应返回:
# {
#   "message": "欢迎使用知识库管理服务",
#   "version": "2.1.0",
#   "docs": "/docs"
# }
```

### 测试MinIO连接

```bash
# 访问MinIO控制台
open http://localhost:9001

# 登录: minioadmin / minioadmin
# 检查是否有 knowledge-base bucket
```

### 测试Milvus连接

```bash
# 使用Python测试
python3 << EOF
from pymilvus import connections, utility
connections.connect(host="localhost", port="19530")
print("Milvus连接成功!")
print("Collections:", utility.list_collections())
connections.disconnect()
EOF
```

---

## 🎨 前端界面导览

### 页面结构

```
知识库管理系统
├── 📁 文件夹 (默认页)
│   ├── 统计卡片
│   ├── 文件夹网格
│   └── 创建按钮
├── 📄 文档
│   ├── 文件夹筛选
│   ├── 文档表格
│   └── 上传按钮
├── 🔍 召回测试
│   ├── 测试配置
│   └── 结果展示
└── ⚙️ 设置
    └── API配置
```

### 操作流程

**完整工作流程**：

```
1. 创建文件夹 → 2. 上传文档 → 3. 等待向量化 → 4. 召回测试
```

**时间估计**：
- 创建文件夹: 5秒
- 上传文档: 10-30秒（取决于文件大小）
- 向量化: 30-120秒（取决于文档长度）
- 召回测试: 1-3秒

---

## 🔧 常见问题

### Q1: 前端无法连接后端

**症状**: API连接失败，状态显示「未连接」

**解决**:
```bash
# 1. 确认后端已启动
curl http://localhost:8000/

# 2. 检查CORS配置
# 编辑 app/main.py 确保有:
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. 重启后端
docker-compose restart app
```

### Q2: 文档上传失败

**症状**: 上传文档后提示失败

**解决**:
```bash
# 1. 检查MinIO服务
docker-compose ps minio

# 2. 检查bucket是否存在
# 访问 http://localhost:9001 查看

# 3. 查看后端日志
docker-compose logs app | grep -i error
```

### Q3: 召回测试无结果

**症状**: 运行测试后无结果返回

**解决**:
```bash
# 1. 确认文档已向量化
curl http://localhost:8000/api/v1/documents/ | jq '.items[] | {id, filename, is_vectorized}'

# 2. 检查Milvus服务
docker-compose ps milvus

# 3. 查看向量数据
python3 << EOF
from pymilvus import connections, Collection
connections.connect(host="localhost", port="19530")
col = Collection("knowledge_base")
print(f"向量数量: {col.num_entities}")
connections.disconnect()
EOF
```

### Q4: 向量化一直处于pending状态

**症状**: 文档状态长时间停留在pending

**解决**:
```bash
# 1. 检查Celery worker
docker-compose logs celery_worker

# 2. 重启worker
docker-compose restart celery_worker

# 3. 手动触发向量化
curl -X POST http://localhost:8000/api/v1/documents/{document_id}/vectorize
```

---

## 📝 下一步

恭喜！您已成功启动知识库管理系统。现在可以：

1. **📚 阅读完整文档**
   - [API文档](docs/api/API.md)
   - [文件夹管理指南](docs/guides/FOLDER_MANAGEMENT.md)
   - [前端使用说明](frontend/README.md)

2. **🔬 深入探索功能**
   - 批量上传文档
   - 测试不同召回策略
   - 使用API进行集成

3. **🛠️ 进行二次开发**
   - 自定义分段逻辑
   - 添加新的embedding模型
   - 扩展前端功能

4. **🚀 部署到生产环境**
   - 配置生产环境变量
   - 使用HTTPS
   - 配置反向代理

---

## 📞 获取帮助

遇到问题？

- 📖 查看 [完整文档](docs/)
- 🐛 提交 [Issue](https://github.com/yourusername/knowledge-manager-service/issues)
- 💬 加入讨论组

---

## 🎉 开始使用吧！

**推荐学习路径**：

```
Day 1: 基础操作
  ↓
├─ 启动系统
├─ 创建文件夹
├─ 上传文档
└─ 召回测试

Day 2: API集成
  ↓
├─ 阅读API文档
├─ 编写测试脚本
└─ 集成到应用

Day 3: 深度定制
  ↓
├─ 修改配置
├─ 扩展功能
└─ 性能优化
```

**Happy Coding! 🚀**

---

**文档版本**: v1.0.0  
**最后更新**: 2024-12-30  
**适用版本**: Knowledge Manager Service v2.1.0
