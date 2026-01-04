#!/bin/bash

# 快速测试上传功能

echo "🧪 知识库文档上传快速测试"
echo "=========================="
echo ""

# 1. 检查后端服务
echo "1️⃣ 检查后端服务..."
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "   ✅ 后端服务运行正常 (http://localhost:8000)"
else
    echo "   ❌ 后端服务未运行"
    echo "   请运行: docker-compose up -d app"
    exit 1
fi

# 2. 创建测试文件
echo ""
echo "2️⃣ 创建测试文件..."
TEST_FILE="test_upload_$(date +%s).txt"
cat > "$TEST_FILE" << EOF
知识库上传测试文档
==================

这是一个测试文档，用于验证文档上传功能。

测试时间: $(date)

功能点：
1. 文件上传
2. MinIO存储
3. 数据库记录
4. 向量化处理

如果您看到这个文档，说明上传功能正常！
EOF
echo "   ✅ 测试文件已创建: $TEST_FILE"

# 3. 测试上传
echo ""
echo "3️⃣ 测试上传（不启用向量化）..."
RESPONSE=$(curl -s -X POST "http://localhost:8000/api/v1/documents/upload?auto_vectorize=false" \
    -F "file=@$TEST_FILE")

if echo "$RESPONSE" | grep -q "document_id"; then
    DOC_ID=$(echo "$RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['document_id'])" 2>/dev/null)
    echo "   ✅ 上传成功! Document ID: $DOC_ID"
    echo ""
    echo "4️⃣ 查询文档信息..."
    curl -s "http://localhost:8000/api/v1/documents/$DOC_ID" | python3 -m json.tool | grep -E "(filename|status|file_size|folder_id)"
else
    echo "   ❌ 上传失败"
    echo "   响应: $RESPONSE"
    exit 1
fi

# 4. 清理测试文件
echo ""
echo "5️⃣ 清理测试文件..."
rm -f "$TEST_FILE"
echo "   ✅ 已清理本地测试文件"

echo ""
echo "=========================="
echo "✅ 测试完成!"
echo ""
echo "📌 前端测试步骤："
echo "   1. 访问 http://localhost:8080"
echo "   2. 打开开发者工具(F12)查看Console"
echo "   3. 确认看到: API Base URL: http://localhost:8000"
echo "   4. 点击'上传文档'测试上传流程"
echo ""
echo "📝 查看测试文档："
echo "   curl http://localhost:8000/api/v1/documents/$DOC_ID"
echo ""
echo "🗑️  删除测试文档："
echo "   curl -X DELETE http://localhost:8000/api/v1/documents/$DOC_ID"
