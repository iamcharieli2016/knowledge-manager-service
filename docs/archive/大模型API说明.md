# 大模型API使用说明

## 📌 重要说明

**本项目不需要本地部署大模型**，所有大模型能力通过**调用开放API接口**实现。

---

## 🎯 API调用方式

### 架构说明

```
知识库管理服务
    ├─ 后端服务 (FastAPI) ──────┐
    │   ├─ 文档管理             │
    │   ├─ 向量化处理 ─────────► OpenAI API / 智谱AI
    │   ├─ 召回检索             │  (Embedding模型)
    │   └─ 重排序 ─────────────► Jina Reranker API
    │                            │  (Rerank模型)
    └─ Docker部署 (本地服务)     └─ 云端API服务
```

### 无需部署的组件 ✅

以下大模型服务通过API调用，**无需本地部署**：

1. **Embedding模型** (文本向量化)
   - **通义千问** ⭐: `qwen3-embedding-4b` (推荐，768维)
   - OpenAI API: `text-embedding-ada-002`, `text-embedding-3-small`
   - 智谱AI: `embedding-2` (1024维)

2. **Rerank模型** (重排序)
   - **通义千问** ⭐: `qwen3-rerank-4b` (推荐)
   - Jina Reranker API
   - Cohere Rerank API

### 需要本地部署的组件 🏠

以下服务需要本地部署（在Docker中运行）：

1. **FastAPI后端服务** - 业务逻辑
2. **PostgreSQL** - 关系数据库
3. **Milvus** - 向量数据库
4. **MinIO** - 对象存储
5. **Redis** - 缓存和任务队列
6. **Celery** - 异步任务

---

## 💰 成本优势

### API调用 vs 本地部署

| 对比项 | API调用 ⭐ | 本地部署 |
|--------|-----------|----------|
| 硬件需求 | 4核16G服务器 | 16核64G + GPU |
| 部署复杂度 | 低 | 高 |
| 模型更新 | 自动 | 手动 |
| 维护成本 | 低 | 高 |
| 月度成本 | ¥10-100 | ¥5,000+ |
| 推理速度 | 快（优化好） | 取决于硬件 |

### 成本估算

**月度API调用成本**（基于10万次文档处理）:

```yaml
Embedding API:
  调用次数: 100,000次
  单价: ¥0.0001/千tokens
  平均tokens: 500/次
  月成本: ¥5

Rerank API:
  调用次数: 50,000次
  单价: ¥0.0003/千tokens  
  平均tokens: 200/次
  月成本: ¥3

总计月成本: ≈ ¥10 (小规模) ~ ¥100 (大规模)
```

**vs 本地部署成本**:
```yaml
GPU服务器:
  配置: 1×RTX 4090 + 64G内存
  月租: ¥3,000-5,000
  
电费: ¥500-1,000
维护: ¥1,000

总计月成本: ≈ ¥5,000+
```

---

## 🔧 技术实现

### 1. Embedding API配置

```python
# config.py
EMBEDDING_CONFIG = {
    "provider": "openai",  # openai, zhipu, qwen, baichuan
    "model": "text-embedding-3-small",
    "api_key": os.getenv("OPENAI_API_KEY"),
    "api_base": "https://api.openai.com/v1",
    "dimensions": 1536,
    "batch_size": 100,
    "retry_times": 3,
    "timeout": 30
}

# 国产API示例
ZHIPU_CONFIG = {
    "provider": "zhipu",
    "model": "embedding-2",
    "api_key": os.getenv("ZHIPU_API_KEY"),
    "api_base": "https://open.bigmodel.cn/api/paas/v4",
    "dimensions": 1024
}
```

### 2. API调用封装

```python
# services/embedding_service.py
import openai
from typing import List

class EmbeddingService:
    """统一的Embedding API调用服务"""
    
    def __init__(self, config: dict):
        self.provider = config['provider']
        self.model = config['model']
        self.api_key = config['api_key']
        
        if self.provider == 'openai':
            openai.api_key = self.api_key
            openai.api_base = config.get('api_base')
    
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """批量文本向量化"""
        try:
            if self.provider == 'openai':
                response = await openai.Embedding.acreate(
                    model=self.model,
                    input=texts
                )
                return [item['embedding'] for item in response['data']]
                
            elif self.provider == 'zhipu':
                # 智谱AI调用逻辑
                return await self._call_zhipu_api(texts)
                
            elif self.provider == 'qwen':
                # 通义千问调用逻辑
                return await self._call_qwen_api(texts)
                
        except Exception as e:
            logger.error(f"Embedding API调用失败: {e}")
            raise
    
    async def _call_zhipu_api(self, texts: List[str]):
        """调用智谱AI API"""
        # 实现智谱AI的API调用
        pass
```

### 3. Rerank API调用

```python
# services/rerank_service.py
import httpx

class RerankService:
    """重排序API调用服务"""
    
    def __init__(self, config: dict):
        self.api_key = config['api_key']
        self.api_base = config['api_base']
        self.model = config['model']
    
    async def rerank(
        self, 
        query: str, 
        documents: List[str], 
        top_k: int = 10
    ) -> List[dict]:
        """重排序文档列表"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.api_base}/rerank",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "query": query,
                    "documents": documents,
                    "top_k": top_k
                }
            )
            
            if response.status_code == 200:
                return response.json()['results']
            else:
                raise Exception(f"Rerank API失败: {response.text}")
```

### 4. 容错与重试

```python
# utils/api_retry.py
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
async def call_api_with_retry(api_func, *args, **kwargs):
    """带重试的API调用"""
    try:
        return await api_func(*args, **kwargs)
    except Exception as e:
        logger.warning(f"API调用失败，准备重试: {e}")
        raise
```

---

## 🌐 推荐API服务商

### 1. OpenAI (国际) 🌍

```yaml
优势:
  - 最先进的Embedding模型
  - 稳定性高
  - 文档完善

劣势:
  - 需要科学上网
  - 国内访问可能不稳定
  - 价格较高

推荐模型:
  - text-embedding-3-small (性价比高)
  - text-embedding-3-large (精度高)

价格:
  - text-embedding-3-small: $0.02/1M tokens
  - text-embedding-3-large: $0.13/1M tokens
```

### 2. 智谱AI (国产) 🇨🇳 ⭐

```yaml
优势:
  - 国内访问稳定
  - 中文支持优秀
  - 价格实惠
  - 无需科学上网

劣势:
  - 生态相对较小

推荐模型:
  - embedding-2 (1024维)

价格:
  - ¥0.0005/千tokens (约 $0.00007/1K tokens)

官网: https://open.bigmodel.cn
```

### 3. 通义千问 (阿里云) 🇨🇳 ⭐⭐ **推荐**

```yaml
优势:
  - 阿里云基础设施，稳定性高
  - 中文优化，效果优秀
  - 与阿里云生态集成
  - 新模型性能突出
  - 支持 Embedding + Rerank 一站式

推荐模型:
  Embedding:
    - qwen3-embedding-4b (768维，推荐) ⭐
    - 高质量向量表示
    - 性能优于上一代
  
  Rerank:
    - qwen3-rerank-4b (推荐) ⭐
    - 精准重排序
    - 显著提升召回精度

价格:
  Embedding:
    - ¥0.0007/千tokens
    - 约 $0.0001/1K tokens
  Rerank:
    - ¥0.002/千tokens
    - 高性价比

配置示例:
  EMBEDDING_PROVIDER=qwen
  EMBEDDING_MODEL=qwen3-embedding-4b
  RERANK_PROVIDER=qwen
  RERANK_MODEL=qwen3-rerank-4b
  QWEN_API_KEY=sk-xxx

官网: https://dashscope.aliyun.com
文档: https://help.aliyun.com/zh/dashscope/
```

### 4. 文心一言 (百度) 🇨🇳

```yaml
优势:
  - 百度生态集成
  - 中文支持

推荐模型:
  - bge-large-zh

官网: https://cloud.baidu.com/product/wenxin
```

### 5. Jina AI (Rerank专用) 🔄

```yaml
用途:
  - 专门用于重排序

优势:
  - 专业的Rerank模型
  - 支持多语言
  - 免费额度

推荐模型:
  - jina-reranker-v1-base-en
  - jina-reranker-v1-turbo-zh (中文优化)

价格:
  - 免费: 1M tokens/月
  - 付费: $2/1M tokens

官网: https://jina.ai
```

---

## ⚙️ 环境配置

### .env 文件示例

```bash
# ========== Embedding API 配置 ==========
EMBEDDING_PROVIDER=zhipu  # openai, zhipu, qwen, baichuan
EMBEDDING_MODEL=embedding-2

# OpenAI
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx
OPENAI_API_BASE=https://api.openai.com/v1

# 智谱AI (推荐)
ZHIPU_API_KEY=xxxxxxxxxxxxxxxxxxxxxxxx
ZHIPU_API_BASE=https://open.bigmodel.cn/api/paas/v4

# 通义千问
QWEN_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx
QWEN_API_BASE=https://dashscope.aliyuncs.com/api/v1

# ========== Rerank API 配置 ==========
RERANK_PROVIDER=jina  # jina, cohere
RERANK_MODEL=jina-reranker-v1-turbo-zh

# Jina Reranker
JINA_API_KEY=jina_xxxxxxxxxxxxxxxxxxxxxxxx
JINA_API_BASE=https://api.jina.ai/v1

# ========== API调用参数 ==========
API_TIMEOUT=30
API_RETRY_TIMES=3
API_BATCH_SIZE=100
```

### Docker Compose 配置

```yaml
# docker-compose.yml
version: '3.8'

services:
  backend:
    build: .
    environment:
      # Embedding API
      - EMBEDDING_PROVIDER=${EMBEDDING_PROVIDER}
      - EMBEDDING_MODEL=${EMBEDDING_MODEL}
      - ZHIPU_API_KEY=${ZHIPU_API_KEY}
      - ZHIPU_API_BASE=${ZHIPU_API_BASE}
      
      # Rerank API
      - RERANK_PROVIDER=${RERANK_PROVIDER}
      - RERANK_MODEL=${RERANK_MODEL}
      - JINA_API_KEY=${JINA_API_KEY}
      - JINA_API_BASE=${JINA_API_BASE}
      
      # API参数
      - API_TIMEOUT=${API_TIMEOUT}
      - API_RETRY_TIMES=${API_RETRY_TIMES}
    
    # 注意: 不需要GPU
    # 不需要挂载模型文件
```

---

## 📊 性能对比

### API调用 vs 本地部署

| 指标 | API调用 | 本地部署 |
|------|---------|----------|
| **响应延迟** | 200-500ms | 50-200ms |
| **吞吐量** | 100-1000 QPS | 50-500 QPS |
| **稳定性** | 99.9% | 取决于硬件 |
| **扩展性** | 极好 | 受限于硬件 |
| **成本** | 按量付费 | 固定成本 |

### 适用场景

**推荐使用API调用** ✅:
- 文档量 < 1000万
- 并发请求 < 1000 QPS
- 预算有限
- 快速上线
- 无GPU资源

**考虑本地部署** ⚠️:
- 文档量 > 1000万
- 并发请求 > 1000 QPS
- 对延迟极度敏感（< 50ms）
- 数据安全性要求极高
- 有GPU资源和运维团队

---

## 🔒 安全最佳实践

### 1. API密钥管理

```python
# ✅ 正确做法
import os
api_key = os.getenv('ZHIPU_API_KEY')

# ❌ 错误做法 - 不要硬编码
api_key = "sk-xxxxxxxxxxxxx"  # 危险！
```

### 2. 密钥轮换

```bash
# 定期更换API密钥（建议3-6个月）
# 使用密钥管理服务（如阿里云KMS、AWS Secrets Manager）
```

### 3. 请求限流

```python
from slowapi import Limiter

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/embed")
@limiter.limit("100/minute")  # 限制频率
async def embed_text(text: str):
    return await embedding_service.embed_texts([text])
```

### 4. 成本监控

```python
# 记录API调用量和成本
async def log_api_usage(endpoint: str, tokens: int, cost: float):
    await db.api_usage.insert_one({
        "endpoint": endpoint,
        "tokens": tokens,
        "cost": cost,
        "timestamp": datetime.now()
    })
```

---

## 🚀 快速开始

### 1. 注册API账号

```bash
# 推荐通义千问（阿里云，稳定可靠）⭐
1. 访问 https://dashscope.aliyun.com
2. 登录/注册阿里云账号
3. 开通 DashScope 服务
4. 创建API-KEY
5. 充值 ¥10-100（按需，新用户有免费额度）
```

### 2. 配置环境变量

```bash
cp .env.example .env
vim .env

# 填入API密钥
EMBEDDING_PROVIDER=qwen
EMBEDDING_MODEL=qwen3-embedding-4b
RERANK_PROVIDER=qwen
RERANK_MODEL=qwen3-rerank-4b
QWEN_API_KEY=sk-your_api_key_here
```

### 3. 测试API连接

```bash
python3 -c "
from services.embedding_service import EmbeddingService
import asyncio

config = {
    'provider': 'zhipu',
    'model': 'embedding-2',
    'api_key': 'your_key'
}

async def test():
    service = EmbeddingService(config)
    result = await service.embed_texts(['测试文本'])
    print(f'向量维度: {len(result[0])}')
    print('API调用成功！')

asyncio.run(test())
"
```

---

## 📚 相关文档

- [技术实施方案.md](./技术实施方案.md) - 详细技术架构
- [工作量评估-单人高级开发.xlsx](./工作量评估-单人高级开发.xlsx) - 项目评估
- [成本预算分析.md](./成本预算分析.md) - 成本详细分析

---

## 🔧 通义千问详细配置指南

### 获取API密钥

#### 1. 注册并开通服务

1. **访问官网**: https://dashscope.aliyun.com
2. **登录**: 使用阿里云账号登录（没有则注册）
3. **开通服务**: 
   - 点击"立即开通"
   - 同意服务协议
   - 完成实名认证（需要）

#### 2. 创建API-KEY

1. 进入控制台: https://dashscope.console.aliyun.com/
2. 点击"API-KEY管理"
3. 点击"创建新的API-KEY"
4. 复制保存API-KEY（格式: `sk-xxxxx`）

#### 3. 充值（可选）

- 新用户有免费额度
- 充值: 控制台 → 费用中心 → 充值
- 建议先充值 ¥10-50 测试

### API配置

#### 环境变量配置

```bash
# .env文件
# Embedding配置
EMBEDDING_PROVIDER=qwen
EMBEDDING_MODEL=qwen3-embedding-4b
QWEN_API_KEY=sk-your-api-key-here

# Rerank配置
RERANK_PROVIDER=qwen
RERANK_MODEL=qwen3-rerank-4b
RERANK_API_KEY=sk-your-api-key-here  # 可以和Embedding使用同一个KEY
```

### API调用示例

#### Embedding API

```python
import httpx
import asyncio

async def test_qwen_embedding():
    """测试通义千问 Embedding API"""
    api_key = "sk-your-api-key"
    url = "https://dashscope.aliyuncs.com/api/v1/services/embeddings/text-embedding/text-embedding"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "qwen3-embedding-4b",
        "input": {
            "texts": ["这是一个测试文本", "另一个测试文本"]
        }
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, headers=headers, json=data)
        result = response.json()
        
        print(f"状态码: {response.status_code}")
        print(f"向量维度: {len(result['output']['embeddings'][0]['embedding'])}")
        print(f"向量数量: {len(result['output']['embeddings'])}")
        
# 运行测试
asyncio.run(test_qwen_embedding())
```

**预期输出**:
```
状态码: 200
向量维度: 768
向量数量: 2
```

#### Rerank API

```python
async def test_qwen_rerank():
    """测试通义千问 Rerank API"""
    api_key = "sk-your-api-key"
    url = "https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    data = {
        "model": "qwen3-rerank-4b",
        "input": {
            "query": "什么是人工智能？",
            "documents": [
                "人工智能是计算机科学的一个分支",
                "今天天气很好",
                "机器学习是人工智能的核心技术",
            ]
        },
        "parameters": {
            "return_documents": True,
            "top_n": 2
        }
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, headers=headers, json=data)
        result = response.json()
        
        print(f"状态码: {response.status_code}")
        print("重排序结果:")
        for item in result['output']['results']:
            print(f"  - 索引{item['index']}: 得分{item['relevance_score']:.3f}")
            
# 运行测试
asyncio.run(test_qwen_rerank())
```

**预期输出**:
```
状态码: 200
重排序结果:
  - 索引0: 得分0.892
  - 索引2: 得分0.847
```

### 模型对比

| 模型 | 维度 | 特点 | 适用场景 |
|------|------|------|---------|
| qwen3-embedding-4b | 768 | 高质量，平衡性能 | 通用场景 ⭐ |
| text-embedding-v2 | 1536 | 老版本，维度更高 | 精度要求极高 |

### 成本计算

#### Embedding成本

```
假设: 
- 每个文档平均 500 tokens
- 处理 10万个文档

计算:
- 总tokens: 100,000 × 500 = 50,000,000 tokens
- 总费用: 50,000 × ¥0.0007 = ¥35

结论: 10万文档约 ¥35
```

#### Rerank成本

```
假设:
- 每次查询rerank 20个候选
- 每个候选平均 200 tokens
- 每天 1000 次查询

计算:
- 每天tokens: 1000 × 20 × 200 = 4,000,000 tokens
- 每天费用: 4,000 × ¥0.002 = ¥8
- 每月费用: ¥8 × 30 = ¥240

结论: 中等规模约 ¥240/月
```

### 注意事项

1. **API限流**: 
   - 免费版: 10 QPS
   - 付费版: 100 QPS起
   - 可通过批量请求优化

2. **错误处理**:
   - 400: 请求参数错误
   - 401: API-KEY无效
   - 429: 请求过于频繁
   - 500: 服务器错误

3. **最佳实践**:
   - 使用批量API减少请求次数
   - 实现重试机制（tenacity）
   - 缓存常用结果（Redis）
   - 监控API调用成本

### 迁移指南

#### 从智谱AI迁移

```bash
# 1. 修改环境变量
- EMBEDDING_PROVIDER=zhipu
+ EMBEDDING_PROVIDER=qwen

- ZHIPU_API_KEY=xxx
+ QWEN_API_KEY=sk-xxx

- MILVUS_DIMENSION=1024
+ MILVUS_DIMENSION=768

# 2. 重新索引文档（因为向量维度变化）
docker-compose exec app python scripts/reindex.py

# 3. 重启服务
docker-compose restart app
```

---

## ❓ 常见问题

### Q1: API调用会不会很慢？
A: 国内API（如智谱AI）通常200-300ms，完全可接受。可以通过批量调用优化。

### Q2: API成本会不会很高？
A: 对于中小规模项目（< 100万文档），月成本通常 < ¥100，远低于本地部署。

### Q3: 如果API服务商倒闭怎么办？
A: 代码已封装，切换API服务商只需修改配置，无需改代码。建议配置备用API。

### Q4: 数据会不会泄露？
A: 正规API服务商（OpenAI、智谱等）不会存储用户数据。可查看服务协议确认。

### Q5: 可以同时使用多个API吗？
A: 可以！配置多个provider，根据场景选择或做负载均衡。

---

**文档版本**: v1.0  
**最后更新**: 2024-12-29  
**维护人**: 技术团队
