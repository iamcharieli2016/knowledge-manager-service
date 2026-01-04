# 如何添加新的Embedding Provider

本系统采用**插件式架构**，添加新的embedding provider**无需修改任何现有代码**。

## 🎯 添加步骤

### 1. 创建新的Provider文件

在 `app/services/embedding/providers/` 目录下创建新文件，例如 `baichuan.py`：

```python
"""
百川智能(Baichuan) Embedding客户端
"""
from typing import List
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
from loguru import logger

from app.services.embedding.base import BaseEmbeddingClient
from app.services.embedding.registry import registry
from app.core.config import settings


@registry.register('baichuan')  # ⭐ 关键：使用装饰器注册
class BaichuanEmbeddingClient(BaseEmbeddingClient):
    """百川智能 Embedding客户端"""
    
    def __init__(self):
        self.api_key = settings.BAICHUAN_API_KEY  # 从配置读取
        self.model = "Baichuan-Text-Embedding"
        self.api_base = "https://api.baichuan-ai.com/v1"
        self.timeout = 30
        
        if not self.api_key:
            raise ValueError("BAICHUAN_API_KEY未配置")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def embed_text(self, text: str) -> List[float]:
        """单文本向量化"""
        results = await self.embed_texts([text])
        return results[0] if results else []
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """批量文本向量化"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.api_base}/embeddings",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "input": texts
                    }
                )
                
                if response.status_code != 200:
                    logger.error(f"百川AI API调用失败: {response.status_code}")
                    raise Exception(f"API调用失败: {response.status_code}")
                
                result = response.json()
                embeddings = [item["embedding"] for item in result["data"]]
                
                logger.info(f"向量化成功: {len(embeddings)}条文本")
                return embeddings
                
        except Exception as e:
            logger.error(f"向量化失败: {e}")
            raise
```

### 2. 添加配置（可选）

如果需要新的配置项，在 `app/core/config.py` 中添加：

```python
class Settings(BaseSettings):
    # ... 现有配置 ...
    
    # 百川AI配置（新增）
    BAICHUAN_API_KEY: Optional[str] = None
```

### 3. 配置环境变量

在 `.env` 文件中添加：

```bash
# 百川AI配置
BAICHUAN_API_KEY=your-api-key-here

# 切换到百川AI（可选）
EMBEDDING_PROVIDER=baichuan
```

### 4. 完成！

**无需任何其他修改**，系统会自动：
- ✅ 发现并加载新的provider
- ✅ 注册到注册表
- ✅ 根据配置自动使用

## 🔧 实现原理

### 1. **装饰器注册**
```python
@registry.register('baichuan')
class BaichuanEmbeddingClient(BaseEmbeddingClient):
    ...
```
装饰器会在类定义时自动注册到全局注册表。

### 2. **自动发现**
```python
# app/services/embedding/providers/__init__.py
for _, module_name, _ in pkgutil.iter_modules([str(_current_dir)]):
    importlib.import_module(f'.{module_name}', package=__name__)
```
自动导入providers目录下的所有模块，触发注册。

### 3. **工厂创建**
```python
# app/services/embedding/factory.py
def get_embedding_client(provider=None):
    client_class = registry.get_client_class(provider)
    return client_class()
```
工厂根据配置从注册表获取对应类并实例化。

## 📊 架构优势

| 特性 | 旧架构 | 新架构 |
|------|--------|--------|
| 添加新provider | ❌ 修改多个文件 | ✅ 只添加一个文件 |
| 代码耦合度 | ❌ 高耦合 | ✅ 低耦合 |
| 可维护性 | ❌ 难维护 | ✅ 易维护 |
| 可测试性 | ❌ 难测试 | ✅ 易测试 |
| 扩展性 | ❌ 差 | ✅ 优秀 |

## 🎨 使用示例

### 查看可用providers
```python
from app.services.embedding import EmbeddingClientFactory

# 列出所有已注册的provider
providers = EmbeddingClientFactory.list_available_providers()
print(providers)  # ['qwen', 'zhipu', 'openai', 'baichuan']
```

### 动态切换provider
```python
from app.services.embedding import get_embedding_client

# 使用默认provider（从配置读取）
client = get_embedding_client()

# 临时使用其他provider
qwen_client = get_embedding_client('qwen')
zhipu_client = get_embedding_client('zhipu')
```

### 运行时验证
```python
from app.services.embedding import registry

# 检查provider是否已注册
if registry.is_registered('baichuan'):
    print("✅ 百川AI已注册")
else:
    print("❌ 百川AI未注册")
```

## 🚀 最佳实践

1. **命名规范**
   - 文件名：小写，使用provider名称（如 `baichuan.py`）
   - 类名：大驼峰，以`EmbeddingClient`结尾（如 `BaichuanEmbeddingClient`）
   - 注册名：小写，简短（如 `'baichuan'`）

2. **错误处理**
   - 在`__init__`中验证必需配置
   - 使用`@retry`装饰器处理临时故障
   - 记录详细的错误日志

3. **文档注释**
   - 添加类文档说明模型信息
   - 添加方法文档说明参数和返回值
   - 包含API文档链接

4. **测试**
   - 为新provider编写单元测试
   - 测试API调用成功和失败场景
   - 测试配置缺失的错误处理

## 📝 完整示例

参考现有实现：
- 通义千问：`app/services/embedding/providers/qwen.py`
- 智谱AI：`app/services/embedding/providers/zhipu.py`
- OpenAI：`app/services/embedding/providers/openai.py`

---

**最后更新**: 2026-01-04
