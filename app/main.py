"""
FastAPI主应用
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger

from app.core.config import settings
from app.core.database.base import init_db, close_db
from app.api.v1 import documents, search, folders, recall_test, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("应用启动中...")
    await init_db()
    logger.info("数据库初始化完成")
    
    yield
    
    # 关闭时执行
    logger.info("应用关闭中...")
    await close_db()
    logger.info("数据库连接已关闭")


# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="知识库管理服务后端API",
    lifespan=lifespan
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 生产环境应该限制具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(
    folders.router,
    prefix=f"{settings.API_V1_PREFIX}/folders",
    tags=["文件夹管理"]
)

app.include_router(
    documents.router,
    prefix=f"{settings.API_V1_PREFIX}/documents",
    tags=["文档管理"]
)

app.include_router(
    search.router,
    prefix=f"{settings.API_V1_PREFIX}/search",
    tags=["检索搜索"]
)

app.include_router(
    recall_test.router,
    prefix=f"{settings.API_V1_PREFIX}/recall",
    tags=["召回测试"]
)

app.include_router(
    admin.router,
    prefix=f"{settings.API_V1_PREFIX}",
    tags=["系统管理"]
)


@app.get("/", tags=["健康检查"])
async def root():
    """根路径"""
    return {
        "message": "欢迎使用知识库管理服务",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }


@app.get("/health", tags=["健康检查"])
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
