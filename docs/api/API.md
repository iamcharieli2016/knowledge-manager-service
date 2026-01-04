# API Reference

Complete API documentation for Knowledge Manager Service.

## 📋 Overview

Base URL: `http://localhost:8000`

All API endpoints are prefixed with `/api/v1`.

Interactive documentation: http://localhost:8000/docs

## 🔐 Authentication

Currently, no authentication is required. Authentication will be added in future versions.

## 📄 Document Management API

### Upload Document

Upload a new document for processing.

```http
POST /api/v1/documents/upload
Content-Type: multipart/form-data
```

**Parameters:**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| file | file | Yes | Document file (PDF, Word, TXT, Markdown) |

**Example:**

```bash
curl -X POST "http://localhost:8000/api/v1/documents/upload" \
  -F "file=@document.pdf"
```

**Response:**

```json
{
  "document_id": 1,
  "filename": "document.pdf",
  "status": "pending",
  "task_id": "abc123...",
  "message": "File uploaded successfully"
}
```

**Status Codes:**

- `200`: Success
- `400`: Invalid file format
- `409`: Duplicate file (same MD5)
- `500`: Server error

### List Documents

Get paginated list of documents.

```http
GET /api/v1/documents/
```

**Query Parameters:**

| Name | Type | Default | Description |
|------|------|---------|-------------|
| skip | int | 0 | Number of documents to skip |
| limit | int | 20 | Maximum documents to return |
| status | string | - | Filter by status (pending/processing/completed/failed) |

**Example:**

```bash
curl "http://localhost:8000/api/v1/documents/?skip=0&limit=20&status=completed"
```

**Response:**

```json
{
  "total": 42,
  "items": [
    {
      "id": 1,
      "filename": "document.pdf",
      "file_size": 1048576,
      "file_type": "application/pdf",
      "md5": "abc123...",
      "status": "completed",
      "chunk_count": 25,
      "created_at": "2024-12-30T10:00:00Z",
      "updated_at": "2024-12-30T10:05:00Z"
    }
  ]
}
```

### Get Document Details

Get details of a specific document.

```http
GET /api/v1/documents/{document_id}
```

**Parameters:**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| document_id | int | Yes | Document ID |

**Example:**

```bash
curl "http://localhost:8000/api/v1/documents/1"
```

**Response:**

```json
{
  "id": 1,
  "filename": "document.pdf",
  "file_size": 1048576,
  "file_type": "application/pdf",
  "md5": "abc123...",
  "status": "completed",
  "chunk_count": 25,
  "minio_path": "documents/abc123.pdf",
  "created_at": "2024-12-30T10:00:00Z",
  "updated_at": "2024-12-30T10:05:00Z"
}
```

**Status Codes:**

- `200`: Success
- `404`: Document not found

### Delete Document

Delete a document and its associated data.

```http
DELETE /api/v1/documents/{document_id}
```

**Parameters:**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| document_id | int | Yes | Document ID |

**Example:**

```bash
curl -X DELETE "http://localhost:8000/api/v1/documents/1"
```

**Response:**

```json
{
  "message": "Document deleted successfully"
}
```

**Status Codes:**

- `200`: Success
- `404`: Document not found
- `500`: Server error

## 🔍 Search API

### Semantic Search

Perform semantic search across documents.

```http
POST /api/v1/search/
Content-Type: application/json
```

**Request Body:**

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| query | string | Yes | - | Search query |
| top_k | int | No | 10 | Number of results to return |
| min_score | float | No | 0.0 | Minimum similarity score |
| recall_strategy | string | No | "hybrid" | Recall strategy: "vector", "bm25", "hybrid" |
| fusion_strategy | string | No | "rrf" | Fusion strategy for hybrid: "rrf", "weighted", "max" |
| use_rerank | bool | No | true | Use rerank for scoring |
| document_ids | list[int] | No | null | Filter by document IDs |

**Example:**

```bash
curl -X POST "http://localhost:8000/api/v1/search/" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is machine learning?",
    "top_k": 10,
    "recall_strategy": "hybrid",
    "use_rerank": true
  }'
```

**Response:**

```json
{
  "query": "What is machine learning?",
  "results": [
    {
      "document_id": 1,
      "chunk_index": 3,
      "content": "Machine learning is a subset of artificial intelligence...",
      "score": 0.95,
      "document_filename": "ai_introduction.pdf",
      "metadata": {
        "page": 5,
        "section": "Introduction"
      }
    }
  ],
  "total": 10,
  "recall_time": 0.15,
  "rerank_time": 0.08,
  "total_time": 0.23
}
```

**Recall Strategies:**

1. **vector**: Pure semantic search using embeddings
2. **bm25**: Keyword-based search
3. **hybrid**: Combines vector and BM25 results

**Fusion Strategies (for hybrid):**

1. **rrf** (Reciprocal Rank Fusion): `score = 1/(k + rank)`
2. **weighted**: `score = alpha * vector_score + (1-alpha) * bm25_score`
3. **max**: `score = max(vector_score, bm25_score)`

**Status Codes:**

- `200`: Success
- `400`: Invalid parameters
- `500`: Server error

## ⚙️ Configuration API

### Get Embedding Config

Get current embedding configuration.

```http
GET /api/v1/config/embedding
```

**Example:**

```bash
curl "http://localhost:8000/api/v1/config/embedding"
```

**Response:**

```json
{
  "provider": "qwen",
  "model": "qwen3-embedding-4b",
  "dimension": 768,
  "max_tokens": 512
}
```

### Get Chunking Config

Get text chunking configuration.

```http
GET /api/v1/config/chunking
```

**Example:**

```bash
curl "http://localhost:8000/api/v1/config/chunking"
```

**Response:**

```json
{
  "strategy": "sentence",
  "chunk_size": 500,
  "chunk_overlap": 50,
  "separators": ["\n\n", "\n", ". ", "! ", "? "]
}
```

## 🏥 Health Check

### Health Status

Check service health.

```http
GET /health
```

**Example:**

```bash
curl "http://localhost:8000/health"
```

**Response:**

```json
{
  "status": "healthy",
  "version": "2.0.0",
  "timestamp": "2024-12-30T10:00:00Z",
  "services": {
    "database": "healthy",
    "milvus": "healthy",
    "redis": "healthy",
    "minio": "healthy"
  }
}
```

## 📊 Task Status API

### Get Vectorization Task Status

Check status of async vectorization task.

```http
GET /api/v1/tasks/{task_id}
```

**Parameters:**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| task_id | string | Yes | Celery task ID |

**Example:**

```bash
curl "http://localhost:8000/api/v1/tasks/abc123..."
```

**Response:**

```json
{
  "task_id": "abc123...",
  "status": "SUCCESS",
  "result": {
    "document_id": 1,
    "chunks_processed": 25,
    "vectors_created": 25
  },
  "progress": 100
}
```

**Task Status Values:**

- `PENDING`: Task waiting to be executed
- `STARTED`: Task has been started
- `SUCCESS`: Task completed successfully
- `FAILURE`: Task failed
- `RETRY`: Task is being retried

## 🚀 Batch Operations

### Batch Upload Documents

Upload multiple documents at once.

```http
POST /api/v1/documents/batch-upload
Content-Type: multipart/form-data
```

**Parameters:**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| files | file[] | Yes | Multiple document files |

**Example:**

```bash
curl -X POST "http://localhost:8000/api/v1/documents/batch-upload" \
  -F "files=@doc1.pdf" \
  -F "files=@doc2.pdf" \
  -F "files=@doc3.pdf"
```

**Response:**

```json
{
  "total": 3,
  "successful": 2,
  "failed": 1,
  "results": [
    {
      "filename": "doc1.pdf",
      "status": "success",
      "document_id": 1
    },
    {
      "filename": "doc2.pdf",
      "status": "success",
      "document_id": 2
    },
    {
      "filename": "doc3.pdf",
      "status": "error",
      "message": "Duplicate file"
    }
  ]
}
```

### Batch Search

Perform multiple searches at once.

```http
POST /api/v1/search/batch
Content-Type: application/json
```

**Request Body:**

```json
{
  "queries": ["query1", "query2", "query3"],
  "top_k": 5,
  "recall_strategy": "hybrid"
}
```

**Response:**

```json
{
  "results": [
    {
      "query": "query1",
      "results": [...]
    },
    {
      "query": "query2",
      "results": [...]
    },
    {
      "query": "query3",
      "results": [...]
    }
  ]
}
```

## 📝 Error Responses

All errors follow this format:

```json
{
  "detail": "Error message",
  "error_code": "ERROR_CODE",
  "timestamp": "2024-12-30T10:00:00Z"
}
```

### Common Error Codes

| Code | Description |
|------|-------------|
| `DOCUMENT_NOT_FOUND` | Document ID does not exist |
| `INVALID_FILE_TYPE` | Unsupported file format |
| `DUPLICATE_DOCUMENT` | File already exists (MD5 match) |
| `VECTORIZATION_FAILED` | Vector generation failed |
| `SEARCH_FAILED` | Search operation failed |
| `INVALID_PARAMETERS` | Invalid request parameters |

## 🔄 Rate Limiting

Currently, no rate limiting is enforced. This will be added in future versions.

## 📦 Response Headers

All responses include:

```
Content-Type: application/json
X-Request-ID: unique-request-id
X-Response-Time: 0.123
```

## 💡 Best Practices

1. **Use pagination** for list endpoints to avoid large responses
2. **Filter by status** to get specific document states
3. **Use hybrid recall** for best search results
4. **Enable rerank** for improved relevance
5. **Handle async tasks** properly by polling task status
6. **Set appropriate min_score** to filter low-quality results
7. **Use batch operations** for multiple documents/queries

## 📞 Support

- **Interactive Docs**: http://localhost:8000/docs
- **Issues**: [GitHub Issues](https://github.com/yourusername/knowledge-manager-service/issues)

---

**Last Updated**: 2024-12-30
