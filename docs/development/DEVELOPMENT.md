# Development Guide

Guide for developers working on Knowledge Manager Service.

## 🛠️ Development Setup

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- Git
- IDE (VS Code, PyCharm recommended)

### Local Environment Setup

```bash
# 1. Clone repository
git clone https://github.com/yourusername/knowledge-manager-service.git
cd knowledge-manager-service

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your configuration

# 5. Start services
./start.sh

# 6. Run tests
./run_tests.sh
```

### IDE Configuration

**VS Code** (`settings.json`):
```json
{
  "python.linting.enabled": true,
  "python.linting.flake8Enabled": true,
  "python.formatting.provider": "black",
  "editor.formatOnSave": true,
  "python.testing.pytestEnabled": true
}
```

**PyCharm**:
- Set Python interpreter to venv
- Enable pytest as test runner
- Configure black as formatter

## 📁 Project Structure

```
knowledge-manager-service/
├── app/
│   ├── api/              # API endpoints
│   │   └── v1/          # Version 1 routes
│   ├── clients/         # External API clients
│   │   ├── embedding/   # Embedding providers
│   │   └── rerank/      # Rerank providers
│   ├── core/            # Core configurations
│   ├── models/          # Database models
│   ├── schemas/         # Pydantic schemas
│   ├── services/        # Business logic
│   │   ├── document/    # Document management
│   │   ├── recall/      # Search and recall
│   │   └── vectorization/  # Vector processing
│   ├── tasks/           # Celery tasks
│   ├── tests/           # Test suite
│   │   ├── unit/        # Unit tests
│   │   └── integration/ # Integration tests
│   ├── utils/           # Utilities
│   └── main.py          # Application entry
├── docs/                # Documentation
├── scripts/             # Helper scripts
├── docker-compose.yml   # Docker configuration
├── requirements.txt     # Python dependencies
└── README.md           # Main documentation
```

## 🔧 Development Workflow

### 1. Create Feature Branch

```bash
git checkout -b feature/your-feature
```

### 2. Develop with Hot Reload

```bash
# Start services with hot reload
docker-compose up -d

# Watch logs
docker-compose logs -f app

# Application reloads automatically on code changes
```

### 3. Write Tests

```bash
# Run tests in watch mode
pytest --watch

# Or run specific tests
pytest app/tests/unit/test_your_module.py -v
```

### 4. Format Code

```bash
# Format with black
black app/

# Sort imports
isort app/

# Check style
flake8 app/
```

### 5. Commit Changes

```bash
git add .
git commit -m "feat(module): add new feature"
git push origin feature/your-feature
```

## 🏗️ Architecture Patterns

### Service Layer Pattern

```python
# app/services/document/service.py
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession

class DocumentService:
    """Business logic for document management"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create_document(
        self,
        filename: str,
        content: bytes
    ) -> Document:
        """Create new document"""
        # Business logic here
        pass
```

### Repository Pattern

```python
# app/repositories/document.py
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

class DocumentRepository:
    """Data access for documents"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, doc_id: int) -> Optional[Document]:
        """Get document by ID"""
        result = await self.db.execute(
            select(Document).where(Document.id == doc_id)
        )
        return result.scalar_one_or_none()
```

### Dependency Injection

```python
# app/api/v1/documents.py
from fastapi import APIRouter, Depends
from app.core.database import get_db
from app.services.document import DocumentService

router = APIRouter()

def get_document_service(
    db: AsyncSession = Depends(get_db)
) -> DocumentService:
    return DocumentService(db)

@router.post("/upload")
async def upload_document(
    file: UploadFile,
    service: DocumentService = Depends(get_document_service)
):
    return await service.upload(file)
```

## 📝 Code Style Guidelines

### Python Style

Follow PEP 8 with these additions:

```python
# Use type hints
def process_text(text: str, max_length: int = 512) -> List[str]:
    """Process text into chunks."""
    pass

# Use dataclasses for data structures
from dataclasses import dataclass

@dataclass
class SearchResult:
    document_id: int
    score: float
    content: str

# Use async/await for I/O
async def fetch_embedding(text: str) -> List[float]:
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json={"text": text})
        return response.json()["embedding"]

# Use context managers
async with session.begin():
    await session.add(document)
    await session.flush()
```

### Naming Conventions

- **Classes**: PascalCase (`DocumentService`)
- **Functions**: snake_case (`get_document_by_id`)
- **Constants**: UPPER_CASE (`MAX_CHUNK_SIZE`)
- **Private**: prefix with `_` (`_internal_method`)

### Docstrings

Use Google style:

```python
def calculate_similarity(
    vector1: List[float],
    vector2: List[float],
    metric: str = "cosine"
) -> float:
    """Calculate similarity between two vectors.
    
    Args:
        vector1: First vector
        vector2: Second vector
        metric: Similarity metric ("cosine" or "euclidean")
        
    Returns:
        Similarity score between 0 and 1
        
    Raises:
        ValueError: If vectors have different dimensions
        
    Example:
        >>> v1 = [1.0, 0.0, 0.0]
        >>> v2 = [0.0, 1.0, 0.0]
        >>> calculate_similarity(v1, v2)
        0.0
    """
    pass
```

## 🧪 Testing Guidelines

### Test Structure

```python
import pytest
from unittest.mock import Mock, AsyncMock, patch

@pytest.fixture
def mock_db():
    """Mock database session"""
    return AsyncMock()

@pytest.fixture
def document_service(mock_db):
    """Create document service with mocked dependencies"""
    return DocumentService(db=mock_db)

class TestDocumentService:
    """Test suite for DocumentService"""
    
    @pytest.mark.asyncio
    async def test_create_document(self, document_service):
        """Test document creation"""
        # Arrange
        filename = "test.pdf"
        content = b"test content"
        
        # Act
        result = await document_service.create_document(
            filename=filename,
            content=content
        )
        
        # Assert
        assert result.filename == filename
        assert result.status == "pending"
```

### Test Categories

1. **Unit Tests**: Test individual components in isolation
2. **Integration Tests**: Test component interactions
3. **E2E Tests**: Test complete workflows

### Running Tests

```bash
# All tests
pytest

# With coverage
pytest --cov=app --cov-report=html

# Specific file
pytest app/tests/unit/test_document_service.py

# Specific test
pytest app/tests/unit/test_document_service.py::TestDocumentService::test_create

# With verbose output
pytest -v -s

# Stop on first failure
pytest -x

# Run in parallel
pytest -n auto
```

## 🔍 Debugging

### Local Debugging

```python
# Use breakpoint()
def process_document(doc):
    breakpoint()  # Debugger stops here
    result = do_something(doc)
    return result

# Or use pdb
import pdb; pdb.set_trace()
```

### Docker Debugging

```bash
# View logs
docker-compose logs -f app

# Execute commands in container
docker-compose exec app python

# Run Python debugger
docker-compose exec app python -m pdb app/main.py
```

### Remote Debugging (VS Code)

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: Remote Attach",
      "type": "python",
      "request": "attach",
      "connect": {
        "host": "localhost",
        "port": 5678
      },
      "pathMappings": [
        {
          "localRoot": "${workspaceFolder}/app",
          "remoteRoot": "/app/app"
        }
      ]
    }
  ]
}
```

## 📊 Database Migrations

### Alembic Commands

```bash
# Create migration
docker-compose exec app alembic revision --autogenerate -m "Add new field"

# Apply migrations
docker-compose exec app alembic upgrade head

# Rollback migration
docker-compose exec app alembic downgrade -1

# View history
docker-compose exec app alembic history

# View current version
docker-compose exec app alembic current
```

### Migration Best Practices

1. Always review auto-generated migrations
2. Test migrations on dev database first
3. Add data migrations when needed
4. Document breaking changes

## 🚀 Performance Optimization

### Async Best Practices

```python
# Good: Concurrent execution
results = await asyncio.gather(
    fetch_embedding(text1),
    fetch_embedding(text2),
    fetch_embedding(text3)
)

# Bad: Sequential execution
result1 = await fetch_embedding(text1)
result2 = await fetch_embedding(text2)
result3 = await fetch_embedding(text3)
```

### Database Query Optimization

```python
# Good: Single query with joins
documents = await db.execute(
    select(Document)
    .options(joinedload(Document.chunks))
    .where(Document.id.in_(doc_ids))
)

# Bad: N+1 queries
for doc_id in doc_ids:
    doc = await db.get(Document, doc_id)
    chunks = await db.execute(
        select(Chunk).where(Chunk.document_id == doc_id)
    )
```

### Caching

```python
from functools import lru_cache
from app.core.cache import redis_client

# Memory cache
@lru_cache(maxsize=1000)
def get_config(key: str) -> dict:
    return config[key]

# Redis cache
async def get_document_cached(doc_id: int) -> Optional[Document]:
    # Try cache first
    cached = await redis_client.get(f"doc:{doc_id}")
    if cached:
        return json.loads(cached)
    
    # Fetch from database
    doc = await db.get(Document, doc_id)
    
    # Cache result
    await redis_client.setex(
        f"doc:{doc_id}",
        3600,  # 1 hour TTL
        json.dumps(doc.dict())
    )
    return doc
```

## 🔐 Security Best Practices

1. **Input Validation**: Always validate user input
2. **SQL Injection**: Use parameterized queries
3. **XSS Protection**: Sanitize output
4. **Rate Limiting**: Implement rate limits on APIs
5. **Authentication**: Add auth for production
6. **HTTPS**: Use TLS in production
7. **Secrets**: Never commit secrets to git

## 📚 Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Milvus Documentation](https://milvus.io/docs)
- [Celery Documentation](https://docs.celeryq.dev/)
- [Pytest Documentation](https://docs.pytest.org/)

## 🆘 Getting Help

- **Issues**: [GitHub Issues](https://github.com/yourusername/knowledge-manager-service/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/knowledge-manager-service/discussions)
- **Email**: your-email@example.com

---

**Last Updated**: 2024-12-30
