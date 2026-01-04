# Release Checklist

## Pre-Release Checks

### 📝 Documentation
- [ ] README.md updated with latest features
- [ ] CHANGELOG.md updated with version changes
- [ ] API documentation complete
- [ ] Architecture diagrams up-to-date
- [ ] All guides reviewed and tested

### 🧪 Testing
- [ ] All unit tests passing (55%+ coverage)
- [ ] Integration tests passing
- [ ] Manual testing on key features
- [ ] Performance benchmarks run
- [ ] Docker compose deployment tested

### 🔐 Security
- [ ] No secrets in code or config files
- [ ] .env.example updated (no real credentials)
- [ ] Dependencies scanned for vulnerabilities
- [ ] API endpoints properly secured

### 📦 Code Quality
- [ ] No commented-out code blocks
- [ ] No debug print statements
- [ ] Linting passed (if applicable)
- [ ] Type hints updated
- [ ] Docstrings complete

### 🐳 Docker
- [ ] Dockerfile optimized
- [ ] docker-compose.yml tested
- [ ] Health checks working
- [ ] Volume mounts correct
- [ ] Port mappings documented

### 📂 Files
- [ ] .gitignore updated
- [ ] Temporary test files removed
- [ ] LICENSE file present
- [ ] CONTRIBUTING.md present
- [ ] No large binary files committed

## Version Information

### Current Release: v0.1.0

**Release Date**: 2026-01-04

**Major Features**:
- ✅ Complete RAG knowledge base system
- ✅ Data Consistency V2 (Snowflake IDs + Two-phase commit)
- ✅ BM25 Full-text index optimization (7x improvement)
- ✅ Hybrid recall with folder filtering
- ✅ Qwen3 AI integration
- ✅ 55%+ test coverage

**Breaking Changes**: None (initial release)

**Migration Required**: No (fresh installation)

## Post-Release Tasks

- [ ] Tag release in Git
- [ ] Create GitHub release with notes
- [ ] Update demo deployment
- [ ] Announce in relevant channels
- [ ] Monitor for issues

## Deployment Commands

```bash
# 1. Tag the release
git tag -a v0.1.0 -m "Release v0.1.0: Initial Release"
git push origin v0.1.0

# 2. Create release archive
git archive -o knowledge-manager-service-v0.1.0.tar.gz v0.1.0

# 3. Deploy
./start.sh
./verify.sh
```

## Rollback Plan

If issues arise:

```bash
# 1. Stop services
docker-compose down

# 2. Check logs
docker-compose logs

# 3. Fix issues and restart
docker-compose up -d

# 4. Verify
./verify.sh
```
