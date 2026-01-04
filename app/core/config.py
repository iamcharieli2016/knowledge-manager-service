"""
应用配置模块
使用 Pydantic Settings 管理配置
"""
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """应用配置"""
    
    # 应用配置
    APP_NAME: str = "知识库管理服务"
    APP_VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = False
    
    # 服务器配置
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # 数据库配置
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:password@localhost:5432/knowledge_db"
    )
    
    # Milvus配置
    MILVUS_HOST: str = "localhost"
    MILVUS_PORT: int = 19530
    MILVUS_COLLECTION_NAME: str = "documents"
    MILVUS_DIMENSION: int = 1024  # text-embedding-v3 向量维度
    
    # MinIO配置
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "documents"
    MINIO_SECURE: bool = False
    
    # Redis配置
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Celery配置
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # Embedding API配置
    EMBEDDING_PROVIDER: str = "qwen"  # openai, zhipu, qwen
    EMBEDDING_MODEL: str = "text-embedding-v3"  # 通义千问官方embedding模型
    OPENAI_API_KEY: Optional[str] = None
    ZHIPU_API_KEY: Optional[str] = None
    QWEN_API_KEY: Optional[str] = None
    
    # Rerank API配置
    RERANK_PROVIDER: str = "qwen"  # qwen, jina
    RERANK_MODEL: str = "qwen3-rerank-4b"
    RERANK_API_KEY: Optional[str] = None
    
    # 召回配置
    VECTOR_TOP_K: int = 100
    BM25_TOP_K: int = 50
    SEMANTIC_TOP_K: int = 20
    VECTOR_WEIGHT: float = 0.6
    BM25_WEIGHT: float = 0.3
    SEMANTIC_WEIGHT: float = 0.1
    
    # JWT配置
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"
    
    # 文件上传配置
    MAX_FILE_SIZE: int = 104857600  # 100MB
    ALLOWED_EXTENSIONS: str = "pdf,docx,txt,md"
    CHUNK_SIZE: int = 10485760  # 10MB分片大小
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# 创建全局配置实例
settings = Settings()
