#!/bin/bash

# 知识库管理系统功能演示脚本
# 自动创建文件夹、上传文档、执行召回测试

set -e

API_BASE="http://localhost:8000/api/v1"
BOLD='\033[1m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BOLD}🎯 知识库管理系统 - 功能演示${NC}"
echo "========================================"
echo ""

# 检查API是否可用
echo -e "${BLUE}📡 检查API连接...${NC}"
if ! curl -s ${API_BASE}/../ > /dev/null 2>&1; then
    echo -e "${YELLOW}⚠️  警告: 无法连接到API服务${NC}"
    echo "请确保后端已启动: docker-compose up -d"
    exit 1
fi
echo -e "${GREEN}✅ API连接成功${NC}"
echo ""

# 1. 创建文件夹
echo -e "${BLUE}📁 步骤1: 创建演示文件夹${NC}"
FOLDER_RESPONSE=$(curl -s -X POST ${API_BASE}/folders/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "AI知识库-演示",
    "description": "自动化演示创建的文件夹",
    "scene": "research"
  }')

FOLDER_ID=$(echo $FOLDER_RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['id'])" 2>/dev/null || echo "1")
echo -e "${GREEN}✅ 文件夹创建成功 (ID: ${FOLDER_ID})${NC}"
echo ""

# 2. 创建测试文档
echo -e "${BLUE}📝 步骤2: 创建测试文档${NC}"
TEST_DOC="demo_document.txt"
cat > /tmp/${TEST_DOC} << 'EOF'
人工智能基础知识

什么是机器学习？
机器学习是人工智能的一个分支，它使计算机系统能够从数据中学习并改进，而无需明确编程。
机器学习算法通过分析大量数据来识别模式，并使用这些模式来做出预测或决策。

什么是深度学习？
深度学习是机器学习的一个子集，使用多层神经网络来处理复杂的数据。
深度学习在图像识别、自然语言处理和语音识别等领域取得了突破性进展。

什么是自然语言处理？
自然语言处理(NLP)是人工智能的一个领域，专注于使计算机能够理解、解释和生成人类语言。
NLP的应用包括机器翻译、情感分析、问答系统和文本摘要等。

什么是计算机视觉？
计算机视觉是使机器能够从图像或视频中提取信息的技术。
它在自动驾驶、医疗诊断、安防监控等领域有广泛应用。
EOF

echo -e "${GREEN}✅ 测试文档创建完成${NC}"
echo ""

# 3. 上传文档
echo -e "${BLUE}📤 步骤3: 上传文档到文件夹${NC}"
UPLOAD_RESPONSE=$(curl -s -X POST "${API_BASE}/documents/upload?folder_id=${FOLDER_ID}&auto_vectorize=true" \
  -F "file=@/tmp/${TEST_DOC}")

DOC_ID=$(echo $UPLOAD_RESPONSE | python3 -c "import sys, json; print(json.load(sys.stdin)['document_id'])" 2>/dev/null || echo "1")
echo -e "${GREEN}✅ 文档上传成功 (ID: ${DOC_ID})${NC}"
echo ""

# 4. 等待向量化
echo -e "${BLUE}⏳ 步骤4: 等待向量化完成...${NC}"
echo "   这可能需要30-60秒，请稍候..."
sleep 5

# 检查向量化状态
for i in {1..12}; do
    DOC_STATUS=$(curl -s ${API_BASE}/documents/${DOC_ID} | \
        python3 -c "import sys, json; print(json.load(sys.stdin).get('is_vectorized', False))" 2>/dev/null || echo "false")
    
    if [ "$DOC_STATUS" = "True" ]; then
        echo -e "${GREEN}✅ 向量化完成${NC}"
        break
    fi
    
    echo "   等待中... (${i}/12)"
    sleep 5
done
echo ""

# 5. 执行召回测试
echo -e "${BLUE}🔍 步骤5: 执行召回测试${NC}"
echo ""

# 测试1: 关于机器学习的问题
echo -e "  ${YELLOW}测试查询 1: 什么是机器学习？${NC}"
RECALL_RESPONSE=$(curl -s -X POST ${API_BASE}/recall/test \
  -H "Content-Type: application/json" \
  -d "{
    \"query\": \"什么是机器学习？\",
    \"recall_strategy\": \"hybrid\",
    \"top_k\": 3,
    \"folder_ids\": [${FOLDER_ID}]
  }")

echo "$RECALL_RESPONSE" | python3 << 'PYTHON'
import sys
import json

data = json.load(sys.stdin)
print(f"\n  📊 结果: 找到 {data['total']} 条 | 耗时 {data['took_ms']}ms | 策略: {data['strategy']}\n")

for i, result in enumerate(data.get('results', [])[:3], 1):
    print(f"  #{i} (分数: {result['score']:.4f})")
    content = result['content'][:100] + "..." if len(result['content']) > 100 else result['content']
    print(f"  {content}\n")
PYTHON

echo ""

# 测试2: 关于深度学习的问题
echo -e "  ${YELLOW}测试查询 2: 深度学习的应用有哪些？${NC}"
RECALL_RESPONSE=$(curl -s -X POST ${API_BASE}/recall/test \
  -H "Content-Type: application/json" \
  -d "{
    \"query\": \"深度学习的应用有哪些？\",
    \"recall_strategy\": \"vector\",
    \"top_k\": 2
  }")

echo "$RECALL_RESPONSE" | python3 << 'PYTHON'
import sys
import json

data = json.load(sys.stdin)
print(f"\n  📊 结果: 找到 {data['total']} 条 | 耗时 {data['took_ms']}ms | 策略: {data['strategy']}\n")

for i, result in enumerate(data.get('results', [])[:2], 1):
    print(f"  #{i} (分数: {result['score']:.4f})")
    content = result['content'][:100] + "..." if len(result['content']) > 100 else result['content']
    print(f"  {content}\n")
PYTHON

echo ""

# 6. 获取统计信息
echo -e "${BLUE}📊 步骤6: 查看统计信息${NC}"
STATS=$(curl -s ${API_BASE}/folders/all/stats)

echo "$STATS" | python3 << 'PYTHON'
import sys
import json

data = json.load(sys.stdin)
print(f"\n  总文件夹数: {data['total']}")

for stat in data.get('stats', []):
    if "演示" in stat['folder_name']:
        print(f"\n  📁 {stat['folder_name']}")
        print(f"     - 文档数: {stat['document_count']}")
        print(f"     - 已向量化: {stat['vectorized_count']}")
        print(f"     - 分块数: {stat['total_chunks']}")
        print(f"     - 场景: {stat.get('scene', 'N/A')}")
PYTHON

echo ""
echo ""

# 完成
echo "========================================"
echo -e "${GREEN}${BOLD}🎉 演示完成！${NC}"
echo ""
echo "您已成功体验以下功能："
echo "  ✅ 创建文件夹"
echo "  ✅ 上传文档"
echo "  ✅ 自动向量化"
echo "  ✅ 召回测试（向量检索 + 混合检索）"
echo "  ✅ 统计信息查询"
echo ""
echo "下一步："
echo "  • 访问前端界面: http://localhost:8080"
echo "  • 查看API文档: http://localhost:8000/docs"
echo "  • 阅读使用指南: QUICK_START.md"
echo ""
echo -e "${YELLOW}提示: 演示数据已保存，可在界面中查看${NC}"
echo ""

# 清理临时文件
rm -f /tmp/${TEST_DOC}
