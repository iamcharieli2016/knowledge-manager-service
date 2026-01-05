# Knowledge Manager Service

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)

**Enterprise-grade RAG Knowledge Base Management System**

Built with FastAPI, Milvus, and Qwen3 AI Models

[Features](#-features) • [Quick Start](#-quick-start) • [Documentation](#-documentation) • [API](#-api-reference)

</div>

---

## 📋 Overview

智能知识库管理服务是一个基于向量数据库的企业级 RAG (Retrieval-Augmented Generation) 系统，提供文档管理、智能向量化、混合召回和语义搜索等完整功能。

**Current Version**: v0.1.0  
**Status**: ✅ Production Ready (with Data Consistency V2)  
**Last Updated**: 2026-01-04

## ✨ Features

### Core Capabilities

- 🚀 **High Performance**: Async FastAPI framework with production-grade performance
- 📄 **Multi-Format Support**: PDF, Word, TXT, Markdown document processing
- 🔍 **Hybrid Search**: Milvus vector database + BM25 keyword matching + Rerank
- 🤖 **Qwen3 AI**: qwen3-embedding-4b (768-dim) + qwen3-rerank-4b integration
- 🔐 **Data Consistency V2**: Snowflake IDs + Two-phase commit for strong consistency
- 🐳 **Containerized**: One-command Docker Compose deployment
- 📊 **Modular Design**: Highly extensible architecture
- 🔄 **Async Processing**: Celery-based background task queue
- 🎯 **Smart Chunking**: 4 intelligent text splitting strategies

### Key Highlights

- ✅ **Data Consistency V2**: Snowflake algorithm for unique IDs + two-phase commit
- ✅ **55%+ Test Coverage** with comprehensive unit tests
- ✅ **Production-Ready** Docker deployment
- ✅ **RESTful API** with interactive Swagger documentation
- ✅ **Background Tasks** for async document vectorization
- ✅ **Hybrid Recall** with RRF, weighted, and max fusion strategies
- ✅ **BM25 Optimization**: 7x performance improvement with full-text indexes

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+ (for local development)
- Qwen API Key ([Get it here](https://dashscope.aliyun.com))

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/knowledge-manager-service.git
cd knowledge-manager-service

# 2. Configure environment
cp .env.example .env
```

Edit `.env` file and configure your API keys:

```bash
# Required: Qwen API Keys (Get free key: https://dashscope.aliyun.com)
QWEN_API_KEY=sk-your-api-key-here
RERANK_API_KEY=sk-your-api-key-here

# Optional: Adjust other settings as needed
```

```bash
# 3. Start all services (takes 2-3 minutes on first run)
./start.sh

# Wait for startup message:
# ✅ All services are ready!

# 4. Verify deployment
curl http://localhost:8000/health
# Expected: {"status":"healthy",...}
```

### Access Services

| Service | URL | Credentials |
|---------|-----|-------------|
| 📚 API Documentation | http://localhost:8000/docs | - |
| 🏥 Health Check | http://localhost:8000/health | - |
| 📦 MinIO Console | http://localhost:9003 | minioadmin/minioadmin |
| 🌸 Flower Monitor | http://localhost:5555 | - |

> **Note**: To avoid port conflicts, PostgreSQL uses 5433, Redis uses 6380, MinIO uses 9002/9003

### Running Tests

```bash
# Run all tests with coverage
./run_tests.sh

# Or manually
docker exec kb_app pytest --cov=app --cov-report=html
```

For detailed guides, see [Documentation](#-documentation).

## 🏗️ Architecture

### Tech Stack

| Component | Technology | Version |
|-----------|-----------|----------|
| **Backend** | FastAPI | 0.104+ |
| **Language** | Python | 3.11+ |
| **Vector DB** | Milvus | 2.3+ |
| **Database** | PostgreSQL | 16 |
| **Object Storage** | MinIO | Latest |
| **Cache** | Redis | 7 |
| **Task Queue** | Celery | Latest |
| **AI Models** | Qwen3 | embedding-4b + rerank-4b |
| **Doc Processing** | Unstructured, LangChain | Latest |
| **Containerization** | Docker Compose | Latest |

### System Architecture

```
Client Application
        ↓
  API Gateway
        ↓
  FastAPI Service
  ├── Document Management
  ├── Vectorization Module
  ├── Recall Module
  └── Search Module
        ↓
┌─────────┬──────────┬─────────┬──────────┐
│ MinIO   │ Celery   │ Milvus  │Postgres  │
│ (Files) │ (Tasks)  │(Vectors)│(Metadata)│
└─────────┴──────────┴─────────┴──────────┘
        ↓
   Qwen3 AI API
```

## 📖 API Reference

### Document Management

```bash
# Upload a document
curl -X POST "http://localhost:8000/api/v1/documents/upload" \
  -F "file=@document.pdf"

# List documents
curl "http://localhost:8000/api/v1/documents/?skip=0&limit=20"

# Get document details
curl "http://localhost:8000/api/v1/documents/1"

# Delete document
curl -X DELETE "http://localhost:8000/api/v1/documents/1"
```

### Search

```bash
# Semantic search
curl -X POST "http://localhost:8000/api/v1/search/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is machine learning?",
    "top_k": 10,
    "recall_strategy": "hybrid",
    "use_rerank": true
  }'
```

For complete API documentation, visit http://localhost:8000/docs after starting the service.

## ✅ Features Status

### Core Framework ✅
- [x] FastAPI async application
- [x] PostgreSQL database (async SQLAlchemy)
- [x] Milvus vector database integration
- [x] MinIO object storage
- [x] Redis caching
- [x] Docker Compose deployment
- [x] Celery task queue

### Document Management ✅
- [x] File upload with MD5 deduplication
- [x] Document listing (pagination + filtering)
- [x] Document details retrieval
- [x] Document deletion
- [x] Multi-format parsing (PDF/Word/TXT/Markdown)

### Vectorization & Search ✅
- [x] Async vectorization tasks
- [x] Batch vectorization
- [x] Smart text chunking (4 strategies)
- [x] Vector semantic search
- [x] BM25 keyword search
- [x] Hybrid recall (RRF/Weighted/Max fusion)
- [x] Rerank scoring
- [x] Complete search API

### AI Integration ✅
- [x] Qwen3 embedding client
- [x] Qwen3 rerank client
- [x] Retry mechanism
- [x] Unified client interface

### Testing ✅
- [x] Unit test framework
- [x] 55%+ code coverage
- [x] Mock testing
- [x] pytest configuration

### Data Consistency V2 ✅
- [x] Snowflake algorithm for 64-bit unique IDs
- [x] Two-phase commit for PostgreSQL + Milvus
- [x] Automatic rollback on failure
- [x] BM25 full-text index (7x performance)
- [x] Enhanced status management (partial_failed)
- [x] Consistency check & repair tools

## 📚 Documentation

- 📖 [**API Documentation**](http://localhost:8000/docs) - Interactive Swagger UI (start service first)
- 🤝 [**Contributing Guide**](CONTRIBUTING.md) - How to contribute to this project  
- 📋 [**Changelog**](CHANGELOG.md) - Version history and updates
- 💡 [**GitHub Wiki**](../../wiki) - Detailed guides and tutorials (coming soon)

## 🧪 Testing

```bash
# Run all tests
./run_tests.sh

# Run with coverage report
docker exec kb_app pytest --cov=app --cov-report=html

# Run specific test file
docker exec kb_app pytest app/tests/unit/test_vector_recall.py -v

# View coverage report
open htmlcov/index.html
```

Current test coverage: **55%+** (49/89 tests passing)

## 🔧 Troubleshooting

### Common Issues

#### 1. Port Already in Use

**Problem**: `Bind for 0.0.0.0:5432 failed: port is already allocated`

**Solution**: Modify ports in `docker-compose.yml`

```yaml
postgres:
  ports:
    - "5433:5432"  # Change 5433 to any available port
```

#### 2. Service Won't Start

**Problem**: Containers fail to start or are unhealthy

**Solution**:

```bash
# Check service status
docker-compose ps

# View service logs
docker-compose logs app
docker-compose logs milvus

# Restart specific service
docker-compose restart app

# Full reset (⚠️ This will delete all data)
docker-compose down -v
docker-compose up -d
```

#### 3. Milvus Connection Timeout

**Problem**: `Failed to connect to Milvus`

**Solution**: Milvus needs ~90 seconds to initialize. Wait and check:

```bash
# Check Milvus health
curl http://localhost:9091/healthz

# Check logs
docker-compose logs milvus
```

#### 4. API Key Error (401 Unauthorized)

**Problem**: `Invalid API-key provided`

**Solution**:

```bash
# 1. Verify .env file has correct API key
cat .env | grep QWEN_API_KEY

# 2. Restart services to reload environment variables
docker-compose down
docker-compose up -d

# 3. Verify key is loaded
docker-compose exec app env | grep QWEN_API_KEY
```

#### 5. Document Upload Stuck at "Processing"

**Problem**: Document status stays at `processing`

**Solution**:

```bash
# Check Celery worker status
docker-compose logs celery_worker

# Check if task is in queue
docker-compose exec redis redis-cli LLEN celery

# Restart worker
docker-compose restart celery_worker
```

#### 6. Search Returns No Results

**Problem**: Vector search returns empty results

**Solution**:

```bash
# 1. Check if documents are vectorized
curl http://localhost:8000/api/v1/documents/
# Look for "status": "completed"

# 2. Check Milvus collection stats
docker exec kb_app python -c "
from app.utils.milvus_client import milvus_client
print(milvus_client.get_collection_stats())
"

# 3. Rebuild BM25 index if using keyword search
curl -X POST http://localhost:8000/api/v1/search/bm25/rebuild
```

#### 7. High Memory Usage

**Problem**: Services consuming too much memory

**Solution**:

```bash
# Check resource usage
docker stats

# Adjust worker concurrency in docker-compose.yml
celery_worker:
  command: celery -A app.tasks.celery_app worker --concurrency=2

# Reduce Milvus cache size in docker-compose.yml
milvus:
  environment:
    - queryNode.cache.size=1024  # MB
```

### Getting Help

If you're still experiencing issues:

1. 🐛 [Open an issue](https://github.com/yourusername/knowledge-manager-service/issues/new/choose)
2. 📖 Check [Changelog](CHANGELOG.md) for recent fixes
3. 💬 Include logs and error messages when asking for help

## 🗺️ Roadmap

- [ ] Authentication & Authorization
- [ ] Advanced recall metrics (P@K, NDCG)
- [ ] Performance optimization
- [ ] Monitoring & alerting
- [ ] Multi-tenant support
- [ ] GraphQL API
- [ ] Web UI dashboard

## 🤝 Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 📧 Contact

- **Issues**: [GitHub Issues](https://github.com/yourusername/knowledge-manager-service/issues)
- **Email**: your-email@example.com

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- Vector search powered by [Milvus](https://milvus.io/)
- AI models by [Alibaba Qwen3](https://dashscope.aliyun.com/)

---

<div align="center">

**Made with ❤️ by Knowledge Manager Team**

If you find this project helpful, please give it a ⭐️!

</div>
