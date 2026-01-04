# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-01-04

### 🎉 Initial Release

First public release of Knowledge Manager Service - an enterprise-grade RAG knowledge base management system.

### Core Features

#### Document Management
- Multi-format document parsing (PDF, Word, TXT, Markdown)
- Document upload with MD5 deduplication
- Document listing with pagination and filtering
- Document deletion with cascade cleanup
- MinIO object storage integration

#### Vectorization & Embedding
- Async vectorization using Celery task queue
- Smart text chunking with 4 strategies:
  - Fixed-size chunking
  - Sentence-based chunking
  - Semantic chunking
  - Markdown-aware chunking
- Qwen3 AI model integration (qwen3-embedding-4b, 768-dim)
- Automatic batch processing for API limits

#### Search & Recall
- Vector semantic search using Milvus
- BM25 keyword search with full-text indexing
- Hybrid recall strategies:
  - RRF (Reciprocal Rank Fusion)
  - Weighted combination
  - Max score fusion
- Qwen3 rerank integration (qwen3-rerank-4b)
- Folder-level filtering

#### Data Consistency V2 🎯
- **Snowflake ID Generator**: 64-bit unique IDs for PostgreSQL and Milvus
- **Two-Phase Commit**: Transaction management with automatic rollback
- **Full-Text Indexing**: BM25 optimization with pg_trgm (7x performance improvement)
- **Enhanced Status Management**: Support for `partial_failed` document status
- **Consistency Tools**: CLI and API endpoints for consistency check and repair

#### Infrastructure
- FastAPI async application framework
- PostgreSQL database with async SQLAlchemy
- Milvus vector database (2.3+)
- Redis caching and message broker
- Docker Compose one-command deployment
- Celery background task processing
- Flower monitoring dashboard
- Comprehensive health checks

#### Testing & Quality
- Unit test framework with pytest
- 55%+ code coverage
- Mock testing for external services
- Integration tests
- Code quality checks

### Documentation
- Complete API documentation (Swagger/OpenAPI)
- Architecture design documents
- Deployment guide
- Migration guide
- Quick start guide
- Development guide
- Testing guide

### Installation

```bash
# Run database migration
docker-compose exec postgres psql -U postgres -d knowledge_db \
  -f /app/migrations/add_chunk_id_and_fulltext_index.sql

# Start services
./start.sh

# Verify deployment
./verify.sh
```

---

## Future Releases

### Planned Features
- Authentication & authorization
- User management system
- API rate limiting
- Advanced metrics (P@K, NDCG)
- Multi-tenant support
- GraphQL API
- Web UI dashboard
- Real-time search capabilities
