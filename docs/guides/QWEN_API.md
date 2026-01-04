# Qwen3 AI Integration Guide

Guide for integrating Qwen3 embedding and rerank models from Alibaba Cloud.

## 📋 Overview

This project uses **Qwen3** AI models from Alibaba Cloud DashScope for:
- **Text Embedding**: Converting text to 768-dimensional vectors
- **Reranking**: Improving search result relevance

**Why Qwen3?**
- ✅ Excellent Chinese language support
- ✅ High performance and accuracy  
- ✅ Cost-effective pricing
- ✅ Stable infrastructure (Alibaba Cloud)
- ✅ No need for local GPU deployment

## 🚀 Quick Start

### 1. Get API Key

1. Visit [https://dashscope.aliyun.com](https://dashscope.aliyun.com)
2. Sign up or log in with your Alibaba Cloud account
3. Navigate to **API-KEY** page
4. Click **Create API-KEY**
5. Copy the generated key

### 2. Configure Environment

```bash
# Edit .env file
QWEN_API_KEY=sk-your-api-key-here
```

### 3. Verify Setup

```bash
# Test API connectivity
curl -X POST "https://dashscope.aliyuncs.com/api/v1/services/embeddings/text-embedding/text-embedding" \
  -H "Authorization: Bearer $QWEN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "text-embedding-v3","input": {"texts": ["Hello World"]}}'
```

## 🤖 Models Used

### Embedding Model: qwen3-embedding-4b

**Features:**
- **Dimensions**: 768
- **Max Tokens**: 512 per request
- **Languages**: Multilingual (优秀的中文支持)
- **Use Case**: Convert text to vector representations

**Pricing:**
- ¥0.0007/千tokens
- ~$0.0001/1K tokens
- Very cost-effective for production use

**Example:**
```python
from app.clients.embedding.qwen_client import QwenEmbeddingClient

client = QwenEmbeddingClient()
vector = await client.embed_text("知识库管理系统")
# Returns: [0.123, -0.456, 0.789, ...] (768 dimensions)
```

### Rerank Model: qwen3-rerank-4b

**Features:**
- **Max Documents**: 100 per request
- **Max Query Length**: 512 tokens
- **Languages**: Multilingual
- **Use Case**: Reorder search results by relevance

**Pricing:**
- ¥0.002/千tokens
- ~$0.0003/1K tokens

**Example:**
```python
from app.clients.rerank.qwen_client import QwenRerankClient

client = QwenRerankClient()
results = await client.rerank(
    query="什么是机器学习?",
    documents=["文档1", "文档2", "文档3"],
    top_k=10
)
# Returns documents sorted by relevance score
```

## 💰 Cost Estimation

### Monthly Cost for Different Scales

**Small Scale** (10K documents, 1K searches/day):
```
Embedding:
  - Initial vectorization: 10K docs × 500 tokens = 5M tokens
  - Cost: ¥3.5
  
Rerank:
  - Daily searches: 1K × 10 results × 200 tokens = 2M tokens/day
  - Monthly: 60M tokens
  - Cost: ¥120

Total: ~¥124/month (~$17/month)
```

**Medium Scale** (100K documents, 10K searches/day):
```
Embedding:
  - Initial: 100K docs × 500 tokens = 50M tokens
  - Cost: ¥35
  
Rerank:
  - Monthly: 600M tokens
  - Cost: ¥1,200

Total: ~¥1,235/month (~$170/month)
```

**Large Scale** (1M documents, 100K searches/day):
```
Embedding:
  - Initial: 1M docs × 500 tokens = 500M tokens
  - Cost: ¥350
  
Rerank:
  - Monthly: 6B tokens
  - Cost: ¥12,000

Total: ~¥12,350/month (~$1,700/month)
```

## 🔧 Implementation Details

### Client Architecture

```python
# app/clients/embedding/base.py
from abc import ABC, abstractmethod
from typing import List

class BaseEmbeddingClient(ABC):
    """Base class for embedding clients"""
    
    @abstractmethod
    async def embed_text(self, text: str) -> List[float]:
        """Embed single text"""
        pass
    
    @abstractmethod
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed multiple texts"""
        pass
```

```python
# app/clients/embedding/qwen_client.py
import httpx
from typing import List
from app.core.config import settings

class QwenEmbeddingClient(BaseEmbeddingClient):
    """Qwen3 embedding client"""
    
    def __init__(self):
        self.api_key = settings.QWEN_API_KEY
        self.api_base = "https://dashscope.aliyuncs.com/api/v1"
        self.model = "text-embedding-v3"
        
    async def embed_text(self, text: str) -> List[float]:
        """Embed single text"""
        vectors = await self.embed_texts([text])
        return vectors[0]
    
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Batch embed texts"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.api_base}/services/embeddings/text-embedding/text-embedding",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "input": {
                        "texts": texts
                    }
                },
                timeout=30.0
            )
            
            response.raise_for_status()
            data = response.json()
            
            return [
                item["embedding"]
                for item in data["output"]["embeddings"]
            ]
```

### Error Handling

```python
from tenacity import retry, stop_after_attempt, wait_exponential

class QwenEmbeddingClient:
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed texts with retry logic"""
        try:
            return await self._do_embed(texts)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                # Rate limit exceeded
                logger.warning("Rate limit exceeded, retrying...")
                raise
            elif e.response.status_code == 401:
                # Invalid API key
                raise ValueError("Invalid Qwen API key")
            else:
                raise
```

### Batch Processing

```python
async def batch_embed_documents(
    texts: List[str],
    batch_size: int = 25
) -> List[List[float]]:
    """Embed documents in batches"""
    client = QwenEmbeddingClient()
    results = []
    
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        vectors = await client.embed_texts(batch)
        results.extend(vectors)
        
        # Optional: Add delay to avoid rate limits
        await asyncio.sleep(0.1)
    
    return results
```

## 📊 API Rate Limits

### Qwen3 API Limits

| Tier | Requests/Second | Requests/Day |
|------|----------------|--------------|
| Free | 2 | 2,000 |
| Basic | 10 | 100,000 |
| Pro | 50 | 1,000,000 |
| Enterprise | Custom | Custom |

### Best Practices

1. **Batch Requests**: Combine multiple texts in one request
2. **Implement Retry**: Use exponential backoff
3. **Cache Results**: Store embeddings to avoid re-computation
4. **Monitor Usage**: Track API calls and costs
5. **Rate Limiting**: Implement client-side rate limiting

## 🔍 Troubleshooting

### Common Issues

**1. Invalid API Key**

```
Error: 401 Unauthorized
Solution: Check your QWEN_API_KEY in .env file
```

**2. Rate Limit Exceeded**

```
Error: 429 Too Many Requests
Solution: Implement retry with backoff, or upgrade your plan
```

**3. Request Timeout**

```
Error: Request timeout
Solution: Increase timeout value or reduce batch size
```

**4. Empty Embedding Response**

```
Error: Empty embedding vector
Solution: Check if input text is valid and not empty
```

### Debug Mode

Enable debug logging:

```python
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger("app.clients.qwen")
```

## 📈 Monitoring

### Track API Usage

```python
from app.core.metrics import track_api_call

class QwenEmbeddingClient:
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        start_time = time.time()
        
        try:
            result = await self._do_embed(texts)
            
            # Track success
            track_api_call(
                provider="qwen",
                operation="embed",
                success=True,
                duration=time.time() - start_time,
                token_count=sum(len(t.split()) for t in texts)
            )
            
            return result
        except Exception as e:
            # Track failure
            track_api_call(
                provider="qwen",
                operation="embed",
                success=False,
                duration=time.time() - start_time,
                error=str(e)
            )
            raise
```

## 🌐 Alternative Providers

If you need to switch providers:

### OpenAI
- Models: text-embedding-3-small, text-embedding-3-large
- Pros: High quality, well-documented
- Cons: More expensive, requires VPN in China

### Zhipu AI (智谱AI)
- Models: embedding-2
- Pros: Chinese-focused, affordable
- Cons: Smaller ecosystem

### Baichuan AI
- Models: Baichuan-Text-Embedding
- Pros: Chinese language optimized
- Cons: Limited documentation

## 📚 Resources

- **Official Docs**: https://help.aliyun.com/zh/dashscope/
- **API Reference**: https://help.aliyun.com/zh/dashscope/developer-reference/api-details
- **Console**: https://dashscope.console.aliyun.com/
- **Pricing**: https://help.aliyun.com/zh/dashscope/product-overview/billing-instructions

## 🆘 Support

- **Alibaba Cloud Support**: https://workorder.console.aliyun.com/
- **Project Issues**: [GitHub Issues](https://github.com/yourusername/knowledge-manager-service/issues)

---

**Last Updated**: 2024-12-30
