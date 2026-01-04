#!/bin/bash
# Quick release script - Skip tests for faster release
# Usage: ./scripts/quick_release.sh

set -e

echo "=================================================="
echo "  Quick GitHub Release v0.1.0"
echo "=================================================="
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

# Step 1: Code Quality Check
echo -e "${BLUE}Step 1: Running code quality checks...${NC}"
./scripts/check_code_quality.sh
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Code quality checks passed${NC}"
else
    echo "Code quality checks failed. Please fix issues first."
    exit 1
fi
echo ""

# Step 2: Check Git Status
echo -e "${BLUE}Step 2: Checking Git status...${NC}"
if [ -n "$(git status --porcelain)" ]; then
    echo "You have uncommitted changes:"
    git status --short
    echo ""
    read -p "Continue anyway? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
else
    echo -e "${GREEN}✓ Working directory clean${NC}"
fi
echo ""

# Step 3: Generate Release Commands
echo -e "${BLUE}Step 3: Generating release commands...${NC}"
cat > /tmp/release_v0.1.0.sh << 'EOF'
#!/bin/bash
# GitHub Release Commands for v0.1.0

echo "🚀 Pushing to GitHub..."
git push origin main

echo "📦 Creating tag..."
git tag -a v0.1.0 -m "Release v0.1.0: Initial Release

🎉 First public release of Knowledge Manager Service

Major Features:
- Complete RAG knowledge base system
- Data Consistency V2 (Snowflake IDs + Two-phase commit)
- Hybrid search (Vector + BM25 + Rerank)
- Qwen3 AI integration
- 55%+ test coverage
- Production-ready Docker deployment

See CHANGELOG.md for complete feature list."

echo "🎯 Pushing tag..."
git push origin v0.1.0

echo ""
echo "✅ Done! Now create GitHub Release at:"
echo "https://github.com/iamcharieli2016/knowledge-manager-service/releases/new"
echo ""
echo "Release details:"
echo "- Tag: v0.1.0"
echo "- Title: Knowledge Manager Service v0.1.0"
echo "- Description: Copy from .github/RELEASE_TEMPLATE.md"
EOF

chmod +x /tmp/release_v0.1.0.sh
echo -e "${GREEN}✓ Commands saved to: /tmp/release_v0.1.0.sh${NC}"
echo ""

# Summary
echo "=================================================="
echo -e "  ${GREEN}✓ Quick Release Ready!${NC}"
echo "=================================================="
echo ""
echo "Next Steps:"
echo "1. Run: bash /tmp/release_v0.1.0.sh"
echo "2. Create GitHub Release (see instructions above)"
echo ""
