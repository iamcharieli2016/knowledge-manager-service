#!/bin/bash

# 服务验证脚本
# 用于验证所有服务是否正常运行

set -e

echo "🔍 知识库管理服务 - 自动验证"
echo "================================"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 测试结果统计
PASSED=0
FAILED=0

# 测试函数
test_service() {
    local name=$1
    local command=$2
    local expected=$3
    
    echo -n "检查 $name... "
    
    if eval "$command" | grep -q "$expected"; then
        echo -e "${GREEN}✅ 通过${NC}"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}❌ 失败${NC}"
        ((FAILED++))
        return 1
    fi
}

test_http() {
    local name=$1
    local url=$2
    local expected_code=$3
    
    echo -n "检查 $name... "
    
    response_code=$(curl -s -o /dev/null -w "%{http_code}" "$url" || echo "000")
    
    if [ "$response_code" = "$expected_code" ]; then
        echo -e "${GREEN}✅ 通过 ($response_code)${NC}"
        ((PASSED++))
        return 0
    else
        echo -e "${RED}❌ 失败 (期望:$expected_code, 实际:$response_code)${NC}"
        ((FAILED++))
        return 1
    fi
}

echo ""
echo "📦 1. Docker服务检查"
echo "----------------------------"

# 检查Docker
if command -v docker &> /dev/null; then
    echo -e "Docker: ${GREEN}✅ 已安装${NC}"
    ((PASSED++))
else
    echo -e "Docker: ${RED}❌ 未安装${NC}"
    ((FAILED++))
fi

# 检查Docker Compose
if command -v docker-compose &> /dev/null; then
    echo -e "Docker Compose: ${GREEN}✅ 已安装${NC}"
    ((PASSED++))
else
    echo -e "Docker Compose: ${RED}❌ 未安装${NC}"
    ((FAILED++))
fi

echo ""
echo "🐳 2. 容器状态检查"
echo "----------------------------"

# 检查容器运行状态
containers=("kb_postgres" "kb_redis" "kb_minio" "kb_milvus" "kb_app")

for container in "${containers[@]}"; do
    echo -n "检查 $container... "
    if docker ps --format '{{.Names}}' | grep -q "^${container}$"; then
        status=$(docker inspect -f '{{.State.Health.Status}}' "$container" 2>/dev/null || echo "running")
        if [ "$status" = "healthy" ] || [ "$status" = "running" ]; then
            echo -e "${GREEN}✅ 运行中${NC}"
            ((PASSED++))
        else
            echo -e "${YELLOW}⚠️  状态: $status${NC}"
            ((PASSED++))
        fi
    else
        echo -e "${RED}❌ 未运行${NC}"
        ((FAILED++))
    fi
done

echo ""
echo "🌐 3. 服务端点检查"
echo "----------------------------"

# 等待服务启动
echo "⏳ 等待服务完全启动（10秒）..."
sleep 10

# HTTP服务检查
test_http "FastAPI应用" "http://localhost:8000/health" "200"
test_http "API文档" "http://localhost:8000/docs" "200"
test_http "MinIO" "http://localhost:9002/minio/health/live" "200"

echo ""
echo "🔧 4. 功能测试"
echo "----------------------------"

# 创建测试文件
echo "测试内容" > /tmp/test_verify.txt

# 测试文件上传
echo -n "测试文件上传... "
upload_response=$(curl -s -X POST "http://localhost:8000/api/v1/documents/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/tmp/test_verify.txt")

if echo "$upload_response" | grep -q "file_id"; then
    echo -e "${GREEN}✅ 通过${NC}"
    ((PASSED++))
    
    # 提取file_id
    file_id=$(echo "$upload_response" | grep -o '"file_id":[0-9]*' | grep -o '[0-9]*')
    
    # 测试文档查询
    echo -n "测试文档查询... "
    if curl -s "http://localhost:8000/api/v1/documents/$file_id" | grep -q "filename"; then
        echo -e "${GREEN}✅ 通过${NC}"
        ((PASSED++))
    else
        echo -e "${RED}❌ 失败${NC}"
        ((FAILED++))
    fi
    
    # 测试文档删除
    echo -n "测试文档删除... "
    if curl -s -X DELETE "http://localhost:8000/api/v1/documents/$file_id" | grep -q "message"; then
        echo -e "${GREEN}✅ 通过${NC}"
        ((PASSED++))
    else
        echo -e "${RED}❌ 失败${NC}"
        ((FAILED++))
    fi
else
    echo -e "${RED}❌ 失败${NC}"
    ((FAILED++))
    echo "响应: $upload_response"
fi

# 清理测试文件
rm -f /tmp/test_verify.txt

echo ""
echo "================================"
echo "📊 验证结果统计"
echo "================================"
echo -e "通过: ${GREEN}$PASSED${NC}"
echo -e "失败: ${RED}$FAILED${NC}"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}🎉 所有检查通过！服务运行正常。${NC}"
    echo ""
    echo "📍 访问地址:"
    echo "   - API文档: http://localhost:8000/docs"
    echo "   - 健康检查: http://localhost:8000/health"
    echo "   - MinIO控制台: http://localhost:9003"
    echo "   - Flower监控: http://localhost:5555"
    echo ""
    echo "💡 端口说明: PostgreSQL:5433, Redis:6380, MinIO:9002/9003"
    exit 0
else
    echo -e "${RED}⚠️  部分检查失败，请查看上述错误。${NC}"
    echo ""
    echo "💡 排查建议:"
    echo "   1. 查看日志: docker-compose logs -f"
    echo "   2. 重启服务: docker-compose restart"
    echo "   3. 查看文档: 🚀 部署和测试指南.md"
    exit 1
fi
