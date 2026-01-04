#!/bin/bash
# Prepare project for GitHub release
# Usage: ./scripts/prepare_release.sh

set -e

echo "=================================================="
echo "  Preparing for GitHub Release v0.1.0"
echo "=================================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Step 1: Code Quality Check
echo -e "${BLUE}Step 1: Running code quality checks...${NC}"
./scripts/check_code_quality.sh
if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Code quality checks passed${NC}"
else
    echo -e "${RED}✗ Code quality checks failed. Please fix issues before release.${NC}"
    exit 1
fi
echo ""

# Step 2: Run Tests
echo -e "${BLUE}Step 2: Running tests...${NC}"
if [ -f "./run_tests.sh" ]; then
    ./run_tests.sh
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ All tests passed${NC}"
    else
        echo -e "${YELLOW}⚠ Some tests failed. Review before proceeding.${NC}"
        read -p "Continue anyway? (y/n): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
else
    echo -e "${YELLOW}⚠ run_tests.sh not found, skipping tests${NC}"
fi
echo ""

# Step 3: Check Git Status
echo -e "${BLUE}Step 3: Checking Git status...${NC}"
if [ -n "$(git status --porcelain)" ]; then
    echo -e "${YELLOW}⚠ You have uncommitted changes:${NC}"
    git status --short
    echo ""
    read -p "Do you want to commit these changes? (y/n): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "Enter commit message:"
        read COMMIT_MSG
        git add .
        git commit -m "$COMMIT_MSG"
        echo -e "${GREEN}✓ Changes committed${NC}"
    else
        echo -e "${YELLOW}⚠ Proceeding with uncommitted changes${NC}"
    fi
else
    echo -e "${GREEN}✓ Working directory clean${NC}"
fi
echo ""

# Step 4: Review Release Info
echo -e "${BLUE}Step 4: Release Information${NC}"
echo "Version: v0.1.0"
echo "Date: $(date +%Y-%m-%d)"
echo "Branch: $(git branch --show-current)"
echo ""

# Step 5: Generate Release Commands
echo -e "${BLUE}Step 5: Next Steps${NC}"
echo ""
echo "To complete the release, run these commands:"
echo ""
echo -e "${GREEN}# 1. Push to GitHub${NC}"
echo "git push origin main"
echo ""
echo -e "${GREEN}# 2. Create and push tag${NC}"
echo "git tag -a v0.1.0 -m 'Release v0.1.0: Initial Release'"
echo "git push origin v0.1.0"
echo ""
echo -e "${GREEN}# 3. Create GitHub Release${NC}"
echo "Go to: https://github.com/YOUR_USERNAME/knowledge-manager-service/releases/new"
echo "- Tag: v0.1.0"
echo "- Title: Knowledge Manager Service v0.1.0"
echo "- Description: Copy from .github/RELEASE_TEMPLATE.md"
echo ""

# Step 6: Save commands to file
echo -e "${BLUE}Step 6: Saving release commands...${NC}"
cat > /tmp/release_commands.sh << 'EOF'
#!/bin/bash
# GitHub Release Commands for v0.1.0
# Generated on $(date)

echo "Pushing to GitHub..."
git push origin main

echo "Creating tag..."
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

echo "Pushing tag..."
git push origin v0.1.0

echo ""
echo "✓ Done! Now create GitHub Release at:"
echo "https://github.com/YOUR_USERNAME/knowledge-manager-service/releases/new"
echo ""
echo "Release details:"
echo "- Tag: v0.1.0"
echo "- Title: Knowledge Manager Service v0.1.0"
echo "- Description: Copy from .github/RELEASE_TEMPLATE.md"
EOF

chmod +x /tmp/release_commands.sh
echo -e "${GREEN}✓ Commands saved to: /tmp/release_commands.sh${NC}"
echo ""

# Summary
echo "=================================================="
echo -e "  ${GREEN}✓ Release Preparation Complete!${NC}"
echo "=================================================="
echo ""
echo "Next Actions:"
echo "1. Review changes one final time"
echo "2. Run: bash /tmp/release_commands.sh"
echo "3. Create GitHub Release (see instructions above)"
echo ""
echo "Good luck with the release! 🚀"
echo ""
