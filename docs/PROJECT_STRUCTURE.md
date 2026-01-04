# Project Structure

Complete overview of the Knowledge Manager Service codebase.

---

## 📁 Root Directory

```
knowledge-manager-service/
├── README.md                          # Main project documentation
├── CHANGELOG.md                       # Version history
├── CONSISTENCY_V2_README.md          # Data Consistency V2 guide
├── LICENSE                            # MIT License
├── CONTRIBUTING.md                    # Contribution guidelines
├── QUICK_START.md                     # Quick start guide
├── RELEASE_CHECKLIST.md              # Release preparation checklist
├── GITHUB_READY.md                   # GitHub release readiness doc
│
├── .env.example                       # Environment variables template
├── .gitignore                         # Git ignore rules
├── docker-compose.yml                 # Docker Compose configuration
├── Dockerfile                         # Application container image
├── requirements.txt                   # Python dependencies
├── requirements-dev.txt              # Development dependencies
│
├── start.sh                          # Service startup script
├── verify.sh                         # Deployment verification script
├── run_tests.sh                      # Test execution script
│
├── app/                              # Application source code
├── docs/                             # Documentation
├── scripts/                          # Utility scripts
├── migrations/                       # Database migrations
├── frontend/                         # Web UI (if any)
├── logs/                             # Log files (gitignored)
└── .github/                          # GitHub specific files
```

---

## 🐍 Application Code (`app/`)

### Structure

```
app/
├── __init__.py
├── main.py                           # FastAPI application entry point
├── config.py                         # Configuration management
│
├── api/                              # API layer
│   ├── __init__.py
│   ├── deps.py                       # Dependency injection
│   └── v1/                           # API v1 routes
│       ├── __init__.py
│       ├── documents.py              # Document management endpoints
│       ├── search.py                 # Search endpoints
│       ├── admin.py                  # Admin endpoints
│       └── recall_test.py            # Recall testing endpoints
│
├── core/                             # Core functionality
│   ├── __init__.py
│   ├── config.py                     # Core configuration
│   ├── security.py                   # Security utilities
│   └── database/                     # Database setup
│       ├── __init__.py
│       ├── base.py                   # SQLAlchemy base
│       └── session.py                # Database session management
│
├── models/                           # Data models
│   ├── __init__.py
│   ├── document.py                   # Document & chunk models
│   └── folder.py                     # Folder model
│
├── schemas/                          # Pydantic schemas
│   ├── __init__.py
│   ├── document.py                   # Document schemas
│   ├── search.py                     # Search schemas
│   └── recall.py                     # Recall schemas
│
├── services/                         # Business logic
│   ├── __init__.py
│   │
│   ├── document/                     # Document processing
│   │   ├── __init__.py
│   │   ├── parser.py                 # File parsing (PDF/Word/etc)
│   │   ├── chunker.py                # Text chunking strategies
│   │   └── manager.py                # Document management
│   │
│   ├── vectorize/                    # Vectorization
│   │   ├── __init__.py
│   │   ├── service.py                # Original vectorization service
│   │   ├── service_v2.py             # V2 with data consistency
│   │   └── transaction.py            # Transaction manager
│   │
│   ├── embedding/                    # Embedding services
│   │   ├── __init__.py
│   │   ├── base.py                   # Base embedding client
│   │   └── providers/                # Provider implementations
│   │       ├── __init__.py
│   │       ├── openai.py             # OpenAI embeddings
│   │       ├── zhipu.py              # Zhipu embeddings
│   │       └── qwen.py               # Qwen embeddings (current)
│   │
│   ├── recall/                       # Recall strategies
│   │   ├── __init__.py
│   │   ├── vector_recall.py          # Vector similarity search
│   │   ├── bm25_recall.py            # BM25 keyword search
│   │   ├── hybrid_recall.py          # Hybrid strategies (RRF/weighted)
│   │   └── rerank.py                 # Reranking service
│   │
│   ├── search/                       # Search service
│   │   ├── __init__.py
│   │   └── service.py                # Main search service
│   │
│   └── consistency/                  # Data consistency
│       ├── __init__.py
│       └── checker.py                # Consistency check & repair
│
├── tasks/                            # Background tasks
│   ├── __init__.py
│   ├── celery_app.py                 # Celery application
│   └── document_tasks.py             # Document processing tasks
│
├── utils/                            # Utility functions
│   ├── __init__.py
│   ├── id_generator.py               # Snowflake ID generator
│   ├── milvus_client.py              # Milvus database client
│   ├── minio_client.py               # MinIO storage client
│   ├── redis_client.py               # Redis cache client
│   └── logger.py                     # Logging utilities
│
├── cli/                              # Command-line tools
│   ├── __init__.py
│   └── consistency.py                # Consistency CLI commands
│
└── tests/                            # Test suite
    ├── __init__.py
    ├── conftest.py                   # Pytest configuration
    ├── unit/                         # Unit tests
    │   ├── test_chunker.py
    │   ├── test_vector_recall.py
    │   └── ...
    └── integration/                  # Integration tests
        └── ...
```

---

## 📚 Documentation (`docs/`)

```
docs/
├── README.md                         # Documentation index
│
├── api/                              # API documentation
│   └── API.md                        # Complete API reference
│
├── architecture/                     # Architecture docs
│   ├── OVERVIEW.md                   # System overview
│   ├── DATA_CONSISTENCY_V2.md        # V2 consistency design
│   └── DATA_CONSISTENCY_ANALYSIS.md  # Problem analysis
│
├── guides/                           # User guides
│   ├── DEPLOYMENT.md                 # Deployment guide
│   ├── QWEN_API.md                   # Qwen API usage
│   ├── MIGRATION_TO_V2.md            # V2 migration guide
│   └── CONSISTENCY_CHECK_GUIDE.md    # Consistency tools
│
├── development/                      # Development docs
│   ├── DEVELOPMENT.md                # Dev setup & guidelines
│   ├── TESTING.md                    # Testing guide
│   ├── CONFIG_ANALYSIS_REPORT.md     # Config analysis
│   ├── CONFIG_USAGE.md               # Config usage
│   ├── DIFY_INSPIRED_FEATURES.md     # Feature inspiration
│   ├── DIFY_INTEGRATION_COMPLETE.md  # Integration details
│   ├── DOCUMENTATION_SUMMARY.md      # Doc summary
│   ├── EMBEDDING_MODEL_FIX.md        # Embedding fixes
│   ├── FOLDER_FEATURE_SUMMARY.md     # Folder features
│   ├── GITHUB_RELEASE_CHECKLIST.md   # Release checklist
│   └── PROJECT_STATUS.md             # Project status
│
└── archive/                          # Archived documents
    └── ...
```

---

## 🛠️ Scripts (`scripts/`)

```
scripts/
├── check_code_quality.sh             # Code quality checker
└── test_consistency_v2.py            # V2 functionality test
```

### Usage

```bash
# Check code quality before release
./scripts/check_code_quality.sh

# Test V2 consistency features
docker-compose exec app python /app/scripts/test_consistency_v2.py
```

---

## 🗄️ Database Migrations (`migrations/`)

```
migrations/
└── add_chunk_id_and_fulltext_index.sql
```

SQL scripts for database schema changes.

### How to Run

```bash
docker-compose exec postgres psql -U postgres -d knowledge_db \
  -f /app/migrations/add_chunk_id_and_fulltext_index.sql
```

---

## 🌐 Frontend (`frontend/`)

Simple web UI for testing and demonstration.

```
frontend/
├── index.html                        # Main page
├── styles.css                        # Styles
└── app.js                            # JavaScript
```

Access at: `http://localhost:8000/frontend/`

---

## 🐙 GitHub Configuration (`.github/`)

```
.github/
└── RELEASE_TEMPLATE.md               # GitHub Release template
```

Future additions:
- Workflows (CI/CD)
- Issue templates
- Pull request templates

---

## 🔑 Key Files Explained

### `main.py`
FastAPI application initialization, middleware setup, and route registration.

### `config.py`
Environment variable loading and application configuration.

### `models/document.py`
- `Document`: Document metadata
- `DocumentChunk`: Text chunks with unique IDs
- Database schema definitions

### `service_v2.py`
Enhanced vectorization service with:
- Snowflake ID generation
- Two-phase commit
- Automatic rollback
- Transaction management

### `id_generator.py`
Snowflake algorithm implementation:
- 64-bit unique IDs
- Timestamp-based
- Distributed-ready
- 4096 IDs per millisecond

### `milvus_client.py`
Milvus vector database wrapper:
- Collection management
- Vector insertion
- Similarity search
- Batch operations

### `vector_recall.py`
Vector-based recall:
- Query embedding
- Similarity search
- Result filtering
- Folder-level filtering

### `bm25_recall.py`
Keyword-based recall:
- Full-text search
- TF-IDF scoring
- PostgreSQL optimization

### `hybrid_recall.py`
Hybrid recall strategies:
- RRF (Reciprocal Rank Fusion)
- Weighted combination
- Max score

---

## 📊 Data Flow

### Document Upload Flow
```
Client → API → Document Manager → MinIO (storage)
                     ↓
              Celery Task (async)
                     ↓
              Vectorization V2
               ↓            ↓
         PostgreSQL      Milvus
        (metadata)     (vectors)
```

### Search Flow
```
Client → API → Search Service
                     ↓
              Recall Strategies
         ┌──────┴──────┬──────┐
         ↓             ↓       ↓
    Vector BM25    Semantic
      (Milvus)  (PostgreSQL) (LLM)
         └──────┬──────┴──────┘
                ↓
         Hybrid Fusion
                ↓
            Rerank
                ↓
             Client
```

### V2 Transaction Flow
```
Generate Snowflake ID
         ↓
Phase 1: Prepare
  ├─ Insert Milvus (with ID)
  └─ Prepare PostgreSQL (with ID)
         ↓
Phase 2: Commit
  └─ PostgreSQL commit
         ↓
    Success ✓

(If error)
         ↓
    Rollback
  ├─ PostgreSQL rollback
  └─ Milvus delete
```

---

## 🧪 Testing Structure

```
app/tests/
├── conftest.py                       # Fixtures and config
├── unit/
│   ├── test_chunker.py
│   ├── test_vector_recall.py
│   ├── test_bm25_recall.py
│   ├── test_hybrid_recall.py
│   ├── test_document_parser.py
│   └── ...
└── integration/
    └── ...
```

Run tests:
```bash
./run_tests.sh
```

---

## 🔧 Configuration Files

### `docker-compose.yml`
Services:
- `app` - FastAPI application
- `celery_worker` - Background task worker
- `postgres` - PostgreSQL database
- `redis` - Cache and message broker
- `milvus` - Vector database
- `minio` - Object storage
- `flower` - Celery monitoring

### `.env.example`
Environment variables template with placeholders.

### `requirements.txt`
Python dependencies:
- FastAPI
- SQLAlchemy
- Celery
- Milvus SDK
- And more...

---

## 📈 Future Additions

Planned structure improvements:
- `app/middleware/` - Custom middleware
- `app/exceptions/` - Custom exceptions
- `.github/workflows/` - CI/CD pipelines
- `docker/` - Additional Docker configs
- `k8s/` - Kubernetes manifests
- `monitoring/` - Prometheus/Grafana configs

---

## 🤝 Contributing

When adding new features:
1. Follow the existing structure
2. Add tests in `app/tests/`
3. Update documentation in `docs/`
4. Update CHANGELOG.md
5. Run quality checks

See [CONTRIBUTING.md](../CONTRIBUTING.md) for details.

---

## 📞 Questions?

- Check existing documentation in `docs/`
- Review code comments in source files
- Open an issue on GitHub

---

**Last Updated**: 2026-01-04  
**Version**: v0.1.0
