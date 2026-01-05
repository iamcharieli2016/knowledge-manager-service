# 开发环境搭建

本文档介绍如何搭建本地开发环境，进行项目开发和调试。

## 📋 前置要求

### 必需软件

- **Python 3.11+**
  ```bash
  python3 --version
  # Python 3.11.0 or higher
  ```

- **Docker & Docker Compose**
  ```bash
  docker --version
  docker-compose --version
  ```

- **Git**
  ```bash
  git --version
  ```

### 推荐工具

- **IDE**: VSCode / PyCharm
- **API 测试**: Postman / HTTPie / curl
- **数据库客户端**: DBeaver / pgAdmin
- **Redis 客户端**: RedisInsight / Medis

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/yourusername/knowledge-manager-service.git
cd knowledge-manager-service
```

### 2. 创建 Python 虚拟环境

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活虚拟环境
# macOS/Linux:
source venv/bin/activate

# Windows:
venv\Scripts\activate
```

### 3. 安装依赖

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 安装开发依赖（可选）
pip install pytest pytest-cov pytest-asyncio black flake8 isort
```

### 4. 配置环境变量

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件
vim .env  # 或使用你喜欢的编辑器
```

**必需配置**：

```bash
# Qwen API Keys（必需）
QWEN_API_KEY=sk-your-api-key-here
RERANK_API_KEY=sk-your-api-key-here

# 数据库（Docker 会自动配置，本地开发可保持默认）
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5433/knowledge_db

# Milvus
MILVUS_HOST=localhost
MILVUS_PORT=19530

# Redis
REDIS_URL=redis://localhost:6380/0

# MinIO
MINIO_ENDPOINT=localhost:9002
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
```

### 5. 启动依赖服务

使用 Docker Compose 启动数据库、Milvus、Redis 等服务：

```bash
# 启动所有基础服务
docker-compose up -d postgres redis milvus etcd minio-milvus minio

# 检查服务状态
docker-compose ps

# 查看日志
docker-compose logs -f milvus
```

**等待服务就绪**（约 90 秒）：

```bash
# 检查 Milvus
curl http://localhost:9091/healthz

# 检查 PostgreSQL
docker exec kb_postgres pg_isready

# 检查 Redis
docker exec kb_redis redis-cli ping
```

### 6. 初始化数据库

```bash
# 运行数据库迁移（如果有）
# alembic upgrade head

# 或者手动创建表（FastAPI 启动时会自动创建）
```

### 7. 启动应用

#### 方式一：本地运行（推荐用于开发）

```bash
# 启动 FastAPI 应用
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 在另一个终端启动 Celery Worker
celery -A app.tasks.celery_app worker --loglevel=info

# （可选）启动 Flower 监控
celery -A app.tasks.celery_app flower
```

#### 方式二：使用 Docker Compose

```bash
# 启动所有服务（包括应用）
docker-compose up -d

# 查看应用日志
docker-compose logs -f app
```

### 8. 验证安装

访问以下 URL 验证服务：

```bash
# 健康检查
curl http://localhost:8000/health

# Swagger API 文档
open http://localhost:8000/docs

# MinIO 控制台
open http://localhost:9003
# 用户名/密码: minioadmin/minioadmin

# Flower 监控（如果启动了）
open http://localhost:5555
```

## 🔧 开发工具配置

### VSCode 配置

创建 `.vscode/settings.json`：

```json
{
  "python.defaultInterpreterPath": "${workspaceFolder}/venv/bin/python",
  "python.linting.enabled": true,
  "python.linting.flake8Enabled": true,
  "python.formatting.provider": "black",
  "python.formatting.blackArgs": ["--line-length", "120"],
  "editor.formatOnSave": true,
  "python.testing.pytestEnabled": true,
  "python.testing.pytestArgs": [
    "app/tests"
  ]
}
```

创建 `.vscode/launch.json`：

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "FastAPI",
      "type": "python",
      "request": "launch",
      "module": "uvicorn",
      "args": [
        "app.main:app",
        "--reload",
        "--host",
        "0.0.0.0",
        "--port",
        "8000"
      ],
      "jinja": true,
      "justMyCode": true,
      "env": {
        "PYTHONPATH": "${workspaceFolder}"
      }
    },
    {
      "name": "Pytest",
      "type": "python",
      "request": "launch",
      "module": "pytest",
      "args": [
        "app/tests",
        "-v"
      ],
      "console": "integratedTerminal",
      "justMyCode": true
    }
  ]
}
```

### PyCharm 配置

1. **设置 Python 解释器**
   - `Settings` → `Project` → `Python Interpreter`
   - 选择 `venv/bin/python`

2. **配置 Run Configuration**
   - `Run` → `Edit Configurations`
   - 添加 FastAPI 运行配置
   - Module: `uvicorn`
   - Parameters: `app.main:app --reload`

3. **启用代码格式化**
   - `Settings` → `Tools` → `Black`
   - 勾选 `On code reformat`

## 🧪 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest app/tests/unit/test_vector_recall.py

# 运行带覆盖率的测试
pytest --cov=app --cov-report=html

# 查看覆盖率报告
open htmlcov/index.html
```

## 🐛 调试技巧

### 1. 使用 Python 调试器

在代码中添加断点：

```python
import pdb; pdb.set_trace()  # Python 3.6-
# 或
breakpoint()  # Python 3.7+
```

### 2. 查看日志

```bash
# 应用日志
tail -f logs/app.log

# Celery Worker 日志
docker-compose logs -f celery_worker

# 数据库日志
docker-compose logs -f postgres
```

### 3. 连接数据库

```bash
# 使用 psql
docker exec -it kb_postgres psql -U postgres -d knowledge_db

# 查询示例
SELECT * FROM documents LIMIT 10;
```

### 4. 检查 Redis

```bash
# 连接 Redis
docker exec -it kb_redis redis-cli

# 查看队列
LLEN celery
KEYS *
```

### 5. 调试 Milvus

```python
# 在 Python 中调试 Milvus
from app.utils.milvus_client import milvus_client

# 获取集合统计
stats = milvus_client.get_collection_stats()
print(stats)

# 查询向量
results = milvus_client.collection.query(
    expr="document_id == 1",
    output_fields=["*"]
)
```

## 🔄 常用开发命令

```bash
# 格式化代码
black app/
isort app/

# 代码检查
flake8 app/

# 类型检查
mypy app/

# 重启服务
docker-compose restart app celery_worker

# 清理 Docker 资源
docker-compose down -v  # ⚠️ 会删除所有数据
docker system prune -a

# 查看容器资源使用
docker stats
```

## 📚 下一步

- 阅读 [项目结构](Project-Structure) 了解代码组织
- 查看 [代码规范](Code-Style-Guide) 了解编码标准
- 学习 [测试指南](Testing-Guide) 编写测试
- 浏览 [API 设计](API-Design) 了解接口设计

## ❓ 常见问题

### Q1: 端口被占用怎么办？

修改 `docker-compose.yml` 中的端口映射：

```yaml
ports:
  - "5434:5432"  # 改为其他可用端口
```

### Q2: 如何重置开发环境？

```bash
# 停止并删除所有容器和数据卷
docker-compose down -v

# 删除虚拟环境
rm -rf venv

# 重新开始
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
docker-compose up -d
```

### Q3: 如何更新依赖？

```bash
# 更新单个包
pip install --upgrade package-name

# 更新所有依赖
pip install --upgrade -r requirements.txt

# 生成新的 requirements.txt
pip freeze > requirements.txt
```

### Q4: 本地运行时如何热重载？

使用 `--reload` 参数：

```bash
uvicorn app.main:app --reload
```

文件修改后会自动重启服务。

---

**下一篇**: [项目结构](Project-Structure)
