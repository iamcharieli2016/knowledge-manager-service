#!/bin/bash
# Code quality check script for release preparation

set -e

echo "=================================================="
echo "  Code Quality Check for Release"
echo "=================================================="
echo ""

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

ISSUES_FOUND=0

# 1. Check for debug print statements (exclude test files)
echo "1. Checking for debug print statements..."
if grep -r "print(" app/ --include="*.py" --exclude-dir=tests --exclude="test_*.py" -n | grep -v "# print(" | grep -v "\"print(\"" > /tmp/print_check.txt 2>/dev/null; then
    echo -e "${YELLOW}⚠ Warning: Found print() statements:${NC}"
    cat /tmp/print_check.txt
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
else
    echo -e "${GREEN}✓ No debug print statements found${NC}"
fi
echo ""

# 2. Check for TODO/FIXME
echo "2. Checking for TODO/FIXME comments..."
TODO_COUNT=$(grep -r "TODO\|FIXME" app/ --include="*.py" | wc -l | tr -d ' ')
if [ "$TODO_COUNT" -gt 0 ]; then
    echo -e "${YELLOW}⚠ Found $TODO_COUNT TODO/FIXME comments:${NC}"
    grep -rn "TODO\|FIXME" app/ --include="*.py" || true
else
    echo -e "${GREEN}✓ No TODO/FIXME comments${NC}"
fi
echo ""

# 3. Check for secrets/credentials
echo "3. Checking for potential secrets..."
if grep -r "api_key\s*=\s*['\"][a-zA-Z0-9]" app/ --include="*.py" -i > /tmp/secrets_check.txt 2>/dev/null; then
    echo -e "${RED}✗ Warning: Potential hardcoded credentials found:${NC}"
    cat /tmp/secrets_check.txt
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
else
    echo -e "${GREEN}✓ No hardcoded credentials found${NC}"
fi
echo ""

# 4. Check .env file
echo "4. Checking .env file..."
if [ -f ".env" ]; then
    if grep -q "your_api_key_here\|changeme\|example" .env; then
        echo -e "${YELLOW}⚠ Warning: .env contains placeholder values${NC}"
    else
        echo -e "${GREEN}✓ .env appears configured${NC}"
    fi
else
    echo -e "${YELLOW}⚠ Warning: .env file not found${NC}"
fi
echo ""

# 5. Check .env.example
echo "5. Checking .env.example..."
if [ -f ".env.example" ]; then
    if ! grep -q "your.*api.*key\|changeme\|example\|placeholder\|-here" .env.example; then
        echo -e "${RED}✗ Warning: .env.example may contain real credentials${NC}"
        ISSUES_FOUND=$((ISSUES_FOUND + 1))
    else
        echo -e "${GREEN}✓ .env.example has placeholder values${NC}"
    fi
else
    echo -e "${RED}✗ Error: .env.example not found${NC}"
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
fi
echo ""

# 6. Check for large files
echo "6. Checking for large files (>1MB)..."
if find . -type f -size +1M ! -path "*/node_modules/*" ! -path "*/.git/*" ! -path "*/uploads/*" ! -path "*/logs/*" > /tmp/large_files.txt 2>/dev/null && [ -s /tmp/large_files.txt ]; then
    echo -e "${YELLOW}⚠ Warning: Large files found:${NC}"
    cat /tmp/large_files.txt
else
    echo -e "${GREEN}✓ No large files found${NC}"
fi
echo ""

# 7. Check for test files in production code
echo "7. Checking for test files in app directory..."
if find app/ -name "test_*.py" | grep -v "/tests/" | grep -v "recall_test.py" > /tmp/test_files.txt 2>/dev/null && [ -s /tmp/test_files.txt ]; then
    echo -e "${YELLOW}⚠ Warning: Test files in production code:${NC}"
    cat /tmp/test_files.txt
else
    echo -e "${GREEN}✓ No test files in production code${NC}"
fi
echo ""

# 8. Check for commented code blocks
echo "8. Checking for large commented code blocks..."
COMMENTED_BLOCKS=$(grep -r "^[[:space:]]*#.*def \|^[[:space:]]*#.*class " app/ --include="*.py" | wc -l | tr -d ' ')
if [ "$COMMENTED_BLOCKS" -gt 5 ]; then
    echo -e "${YELLOW}⚠ Warning: Found $COMMENTED_BLOCKS commented function/class definitions${NC}"
else
    echo -e "${GREEN}✓ Minimal commented code found${NC}"
fi
echo ""

# 9. Check documentation files
echo "9. Checking essential documentation..."
MISSING_DOCS=""
for doc in README.md LICENSE CHANGELOG.md CONTRIBUTING.md; do
    if [ ! -f "$doc" ]; then
        MISSING_DOCS="$MISSING_DOCS $doc"
    fi
done

if [ -n "$MISSING_DOCS" ]; then
    echo -e "${RED}✗ Missing documentation:${MISSING_DOCS}${NC}"
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
else
    echo -e "${GREEN}✓ All essential documentation present${NC}"
fi
echo ""

# 10. Check .gitignore
echo "10. Checking .gitignore..."
if [ -f ".gitignore" ]; then
    if grep -q "\.env$" .gitignore && grep -q "__pycache__" .gitignore; then
        echo -e "${GREEN}✓ .gitignore looks good${NC}"
    else
        echo -e "${YELLOW}⚠ Warning: .gitignore may be incomplete${NC}"
    fi
else
    echo -e "${RED}✗ Error: .gitignore not found${NC}"
    ISSUES_FOUND=$((ISSUES_FOUND + 1))
fi
echo ""

# Summary
echo "=================================================="
echo "  Summary"
echo "=================================================="
if [ $ISSUES_FOUND -eq 0 ]; then
    echo -e "${GREEN}✓ All checks passed! Code is ready for release.${NC}"
    exit 0
else
    echo -e "${RED}✗ Found $ISSUES_FOUND critical issues. Please review before release.${NC}"
    exit 1
fi
