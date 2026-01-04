#!/bin/bash

# 单元测试运行脚本
# 包含测试覆盖率检查

set -e

echo "🧪 知识库管理服务 - 单元测试"
echo "================================"

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 1. 检查虚拟环境
echo "📦 1. 检查测试环境"
echo "----------------------------"

if [ ! -d "venv" ]; then
    echo -e "${YELLOW}⚠️  虚拟环境不存在，正在创建...${NC}"
    python3 -m venv venv
    echo -e "${GREEN}✅ 虚拟环境创建成功${NC}"
fi

# 激活虚拟环境
echo "激活虚拟环境..."
source venv/bin/activate

# 2. 检查依赖
echo ""
echo "📦 2. 检查测试依赖"
echo "----------------------------"

if ! python -c "import pytest" 2>/dev/null; then
    echo -e "${YELLOW}⚠️  pytest未安装，正在安装依赖...${NC}"
    pip install -q -r requirements.txt
    pip install -q -r requirements-dev.txt
    echo -e "${GREEN}✅ 依赖安装完成${NC}"
else
    echo -e "${GREEN}✅ 测试依赖已安装${NC}"
fi

# 3. 清理旧的测试数据
echo ""
echo "🧹 3. 清理测试环境"
echo "----------------------------"
rm -f test.db
rm -rf .pytest_cache
rm -rf htmlcov
rm -f .coverage
echo -e "${GREEN}✅ 清理完成${NC}"

# 4. 运行测试
echo ""
echo "🧪 4. 运行单元测试"
echo "----------------------------"
pytest -v

# 5. 生成覆盖率报告
echo ""
echo "📊 5. 生成覆盖率报告"
echo "----------------------------"
pytest --cov=app --cov-report=term --cov-report=html

# 6. 检查覆盖率阈值
echo ""
echo "🎯 6. 检查覆盖率阈值"
echo "----------------------------"
if pytest --cov=app --cov-report=term --cov-fail-under=70 -q; then
    echo -e "${GREEN}✅ 覆盖率达标（≥70%）${NC}"
else
    echo -e "${YELLOW}⚠️  覆盖率未达标（目标≥70%）${NC}"
fi

# 7. 显示摘要
echo ""
echo "================================"
echo "📊 测试摘要"
echo "================================"

# 获取测试统计
test_count=$(pytest --collect-only -q | tail -1)
echo "测试数量: $test_count"

# 获取覆盖率
coverage=$(coverage report | tail -1 | awk '{print $4}')
echo "代码覆盖率: $coverage"

echo ""
echo -e "${GREEN}✅ 测试完成！${NC}"
echo ""
echo "📁 覆盖率报告: htmlcov/index.html"
echo "   打开命令: open htmlcov/index.html"
echo ""

# 询问是否打开报告
read -p "是否打开HTML覆盖率报告？(y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    if [[ "$OSTYPE" == "darwin"* ]]; then
        open htmlcov/index.html
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        xdg-open htmlcov/index.html
    else
        echo "请手动打开: htmlcov/index.html"
    fi
fi

echo ""
echo "🎉 测试流程完成！"
