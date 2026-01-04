# Testing Guide

Comprehensive guide for testing Knowledge Manager Service.

## 📋 Overview

Current test coverage: **55%+** (49/89 tests passing)

Test framework: **pytest** with **pytest-asyncio** for async tests

## 🚀 Quick Start

### Running Tests

```bash
# Run all tests (recommended)
./run_tests.sh

# Run tests manually in Docker
docker exec kb_app pytest

# Run with verbose output
docker exec kb_app pytest -v

# Run specific test file
docker exec kb_app pytest app/tests/unit/test_vector_recall.py

# Run with coverage
docker exec kb_app pytest --cov=app --cov-report=html

# Open coverage report
open htmlcov/index.html
```

## 🏗️ Test Structure

```
app/tests/
├── __init__.py
├── conftest.py              # Shared fixtures
├── unit/                    # Unit tests
│   ├── test_vector_recall.py    ✅ 18/18 passing
│   ├── test_bm25_recall.py      ⚠️ 0/20 (needs fixing)
│   ├── test_hybrid_recall.py    ⚠️ 0/16 (needs fixing)
│   ├── test_document_chunker.py ✅ 20/20 passing
│   └── test_document_parser.py  ⚠️ 11/14 passing
└── integration/             # Integration tests (TODO)
    └── test_search_flow.py
```

## ✅ Test Status

### Passing Tests (49/89)

#### Vector Recall (18/18) ✅
- Basic recall functionality
- Top-K parameter control
- Score threshold filtering
- Filter conditions
- Empty query handling
- Error handling (Embedding/Milvus)
- Batch recall
- Distance to score conversion
- Metadata handling
- Edge cases (large/zero Top-K)

#### Document Chunker (20/20) ✅
- Fixed size chunking
- Sentence-based chunking
- Semantic chunking
- Markdown-aware chunking
- Overlap handling
- Chinese text support

#### Document Parser (11/14) ⚠️
- TXT file parsing
- PDF parsing
- Word document parsing
- Encoding detection

### Failing Tests (40/89)

#### BM25 Recall (0/20) - Mock配置需调整
#### Hybrid Recall (0/16) - 依赖服务Mock问题
#### Document Service (0/9) - Mock配置需调整
#### Markdown Parser (3/14) - 待修复

## 🧪 Writing Tests

### Test Template

```python
import pytest
from unittest.mock import Mock, AsyncMock, patch

@pytest.fixture
def mock_dependency():
    """Mock external dependency"""
    with patch('app.module.dependency') as mock:
        mock.method = AsyncMock(return_value=expected_value)
        yield mock

class TestYourService:
    """Test suite for YourService"""
    
    @pytest.mark.asyncio
    async def test_feature(self, mock_dependency):
        """Test specific feature
        
        This test verifies that...
        """
        # Arrange
        service = YourService()
        input_data = "test input"
        
        # Act
        result = await service.method(input_data)
        
        # Assert
        assert result == expected_output
        mock_dependency.method.assert_called_once_with(input_data)
```

### Async Tests

For async functions, use `@pytest.mark.asyncio`:

```python
@pytest.mark.asyncio
async def test_async_function():
    """Test async function"""
    result = await async_function()
    assert result is not None
```

### Mocking Strategies

#### 1. Mock External APIs

```python
@pytest.fixture
def mock_embedding_client():
    """Mock embedding API client"""
    with patch('app.services.recall.vector_recall.get_embedding_client') as mock:
        client = AsyncMock()
        client.embed_text = AsyncMock(return_value=[0.1] * 768)
        client.embed_texts = AsyncMock(return_value=[[0.1] * 768])
        mock.return_value = client
        yield mock
```

#### 2. Mock Database

```python
@pytest.fixture
def mock_db():
    """Mock database session"""
    session = AsyncMock()
    mock_result = MagicMock()
    mock_result.scalars().all.return_value = [...]
    session.execute.return_value = mock_result
    return session
```

#### 3. Mock Milvus Client

```python
@pytest.fixture
def mock_milvus_client():
    """Mock Milvus vector database"""
    with patch('app.services.recall.vector_recall.milvus_client') as mock:
        # Create mock search result
        hit = Mock()
        hit.distance = 0.95
        hit.entity = {
            'document_id': 1,
            'chunk_index': 0,
            'content': 'test content',
            'metadata': {}
        }
        
        mock.search_vectors = AsyncMock(return_value=[[hit]])
        yield mock
```

#### 4. Mock File Operations

```python
from unittest.mock import mock_open

def test_file_reading():
    """Test file reading"""
    mock_data = "file content"
    with patch('builtins.open', mock_open(read_data=mock_data)):
        result = read_file('test.txt')
        assert result == mock_data
```

## 📊 Coverage

### View Coverage Report

```bash
# Generate HTML coverage report
docker exec kb_app pytest --cov=app --cov-report=html

# Copy report to local machine
docker cp kb_app:/app/htmlcov ./htmlcov

# Open in browser
open htmlcov/index.html
```

### Coverage Configuration

```ini
# pytest.ini
[tool:pytest]
testpaths = app/tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*

[coverage:run]
source = app
omit =
    app/tests/*
    app/__pycache__/*
    */migrations/*

[coverage:report]
exclude_lines =
    pragma: no cover
    def __repr__
    raise AssertionError
    raise NotImplementedError
    if __name__ == .__main__.:
```

## 🎯 Best Practices

### 1. Test Naming

```python
# Good: Descriptive test names
def test_vector_recall_returns_correct_number_of_results():
    pass

def test_embedding_client_handles_empty_text_gracefully():
    pass

# Bad: Vague test names
def test_recall():
    pass

def test_1():
    pass
```

### 2. AAA Pattern

Always follow **Arrange-Act-Assert**:

```python
def test_calculate_score():
    # Arrange
    distance = 0.5
    expected_score = 0.5
    
    # Act
    score = calculate_score(distance)
    
    # Assert
    assert score == pytest.approx(expected_score)
```

### 3. One Assert Per Test

```python
# Good: Single concept per test
def test_document_has_correct_filename():
    doc = create_document("test.pdf")
    assert doc.filename == "test.pdf"

def test_document_has_pending_status():
    doc = create_document("test.pdf")
    assert doc.status == "pending"

# Acceptable: Related asserts
def test_search_result_structure():
    result = search("query")
    assert result.document_id is not None
    assert result.score >= 0.0
    assert result.content != ""
```

### 4. Use Fixtures

```python
# Good: Reusable fixtures
@pytest.fixture
def sample_document():
    return Document(
        id=1,
        filename="test.pdf",
        status="completed"
    )

def test_document_id(sample_document):
    assert sample_document.id == 1

def test_document_status(sample_document):
    assert sample_document.status == "completed"
```

### 5. Parametrize Tests

```python
@pytest.mark.parametrize("distance,expected_score", [
    (0.0, 1.0),
    (0.5, 0.5),
    (1.0, 0.0),
])
def test_distance_to_score(distance, expected_score):
    score = distance_to_score(distance)
    assert score == pytest.approx(expected_score)
```

## 🐛 Debugging Tests

### Print Debugging

```python
def test_with_debug():
    result = function_under_test()
    print(f"Result: {result}")  # Will show in pytest output with -s
    assert result is not None
```

### Run with Output

```bash
# Show print statements
docker exec kb_app pytest -s

# Show extra test summary
docker exec kb_app pytest -v

# Show local variables on failure
docker exec kb_app pytest -l

# Stop on first failure
docker exec kb_app pytest -x

# Run last failed tests
docker exec kb_app pytest --lf
```

### VS Code Debugging

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: Pytest",
      "type": "python",
      "request": "launch",
      "module": "pytest",
      "args": [
        "app/tests/unit/test_vector_recall.py",
        "-v",
        "-s"
      ],
      "console": "integratedTerminal",
      "justMyCode": false
    }
  ]
}
```

## 📝 Test Examples

### Example 1: Testing Vector Recall

```python
class TestVectorRecallService:
    """Test vector recall functionality"""
    
    @pytest.mark.asyncio
    async def test_recall_returns_results(
        self,
        mock_embedding_client,
        mock_milvus_client
    ):
        """Test that recall returns correct results"""
        # Arrange
        service = VectorRecallService()
        query = "test query"
        
        # Act
        results = await service.recall(query, top_k=10)
        
        # Assert
        assert len(results) > 0
        assert all(isinstance(r, VectorRecallResult) for r in results)
        assert all(r.score >= 0.0 for r in results)
```

### Example 2: Testing Error Handling

```python
@pytest.mark.asyncio
async def test_embedding_client_handles_api_error():
    """Test error handling when API fails"""
    # Arrange
    mock_client = AsyncMock()
    mock_client.embed_text.side_effect = Exception("API Error")
    
    # Act & Assert
    with pytest.raises(Exception, match="API Error"):
        await mock_client.embed_text("test")
```

### Example 3: Testing Batch Operations

```python
@pytest.mark.asyncio
async def test_batch_recall(mock_embedding_client, mock_milvus_client):
    """Test batch recall processes multiple queries"""
    # Arrange
    service = VectorRecallService()
    queries = ["query1", "query2", "query3"]
    
    # Act
    results_list = await service.batch_recall(queries, top_k=5)
    
    # Assert
    assert len(results_list) == 3
    assert all(isinstance(r, list) for r in results_list)
```

## 🚨 Common Issues

### Issue 1: Async Mock Not Working

```python
# Wrong
mock.method.return_value = result

# Correct
mock.method = AsyncMock(return_value=result)
```

### Issue 2: Mock Not Being Called

```python
# Check you're mocking the right location
# Mock where it's used, not where it's defined

# Wrong
@patch('app.clients.embedding')

# Correct (if imported in vector_recall)
@patch('app.services.recall.vector_recall.get_embedding_client')
```

### Issue 3: Database Session Issues

```python
# Use async fixtures for async code
@pytest.fixture
async def db_session():
    async with AsyncSession() as session:
        yield session
```

## 📈 Next Steps

### Planned Test Additions

1. **Fix BM25 Recall Tests** (20 tests)
2. **Fix Hybrid Recall Tests** (16 tests)
3. **Add API Integration Tests** (42 tests)
4. **Add Vectorization Tests** (25 tests)
5. **Add E2E Tests** (10 tests)

### Target Coverage

- **Current**: 55%
- **Target**: 80%+

## 📚 Resources

- [Pytest Documentation](https://docs.pytest.org/)
- [Pytest-Asyncio](https://pytest-asyncio.readthedocs.io/)
- [unittest.mock](https://docs.python.org/3/library/unittest.mock.html)

---

**Last Updated**: 2024-12-30
