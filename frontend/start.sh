#!/bin/bash

# 知识库管理系统前端启动脚本
# 支持多种启动方式

echo "🚀 知识库管理系统 - 前端启动脚本"
echo "================================"
echo ""

# 检查Python
if command -v python3 &> /dev/null; then
    echo "✅ 找到Python3"
    echo "📡 启动HTTP服务器..."
    echo "🌐 访问地址: http://localhost:8080"
    echo ""
    echo "💡 提示: 按Ctrl+C停止服务"
    echo ""
    python3 -m http.server 8080
elif command -v python &> /dev/null; then
    echo "✅ 找到Python"
    echo "📡 启动HTTP服务器..."
    echo "🌐 访问地址: http://localhost:8080"
    echo ""
    echo "💡 提示: 按Ctrl+C停止服务"
    echo ""
    python -m http.server 8080
elif command -v npx &> /dev/null; then
    echo "✅ 找到Node.js"
    echo "📡 启动HTTP服务器..."
    echo "🌐 访问地址: http://localhost:8080"
    echo ""
    echo "💡 提示: 按Ctrl+C停止服务"
    echo ""
    npx http-server -p 8080
else
    echo "❌ 错误: 未找到Python或Node.js"
    echo ""
    echo "请安装以下工具之一："
    echo "  - Python 3: https://www.python.org/"
    echo "  - Node.js: https://nodejs.org/"
    echo ""
    echo "或者直接在浏览器中打开 index.html 文件"
    exit 1
fi
