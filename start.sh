#!/bin/bash

# 知识库管理服务 - 快速启动脚本

set -e

echo "🚀 知识库管理服务 - 启动脚本"
echo "================================"

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo "❌ Docker未安装，请先安装Docker"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose未安装，请先安装Docker Compose"
    exit 1
fi

# 检查.env文件
if [ ! -f .env ]; then
    echo "📝 创建环境变量文件..."
    cp .env.example .env
    echo "⚠️  请编辑 .env 文件，配置必要的API密钥"
    echo "   特别是: ZHIPU_API_KEY 或 OPENAI_API_KEY"
    read -p "按Enter继续..." 
fi

# 创建必要的目录
echo "📁 创建必要的目录..."
mkdir -p logs

# 启动服务
echo "🐳 启动Docker服务..."
docker-compose up -d

# 等待服务启动
echo "⏳ 等待服务启动（约30秒）..."
sleep 10

# 检查服务状态
echo "📊 检查服务状态..."
docker-compose ps

# 等待应用就绪
echo "⏳ 等待应用就绪..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "✅ 应用已就绪！"
        break
    fi
    echo -n "."
    sleep 2
done

echo ""
echo "================================"
echo "✅ 服务启动成功！"
echo ""
echo "📍 访问地址:"
echo "   - API文档: http://localhost:8000/docs"
echo "   - 健康检查: http://localhost:8000/health"
echo "   - MinIO控制台: http://localhost:9003 (注意：使用9003端口)"
echo "   - Flower监控: http://localhost:5555"
echo ""
echo "💡 端口说明: PostgreSQL:5433, Redis:6380, MinIO:9002/9003 (避免冲突)"
echo ""
echo "📝 查看日志:"
echo "   docker-compose logs -f app"
echo ""
echo "🛑 停止服务:"
echo "   docker-compose down"
echo ""
