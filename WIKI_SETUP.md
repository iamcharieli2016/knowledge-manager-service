# GitHub Wiki 设置指南

## ✅ 已创建的 Wiki 文档

我已经在 `wiki/` 目录创建了 **8 个核心文档**，共 **3467 行**内容。

### 文档列表

```
wiki/
├── README.md                         # Wiki 使用说明
├── Home.md                           # Wiki 首页（目录导航）
├── Architecture-Overview.md          # 系统架构设计
├── Best-Practices.md                 # 最佳实践指南
├── Development-Setup.md              # 开发环境搭建
├── FAQ.md                            # 常见问题解答
├── Production-Configuration.md       # 生产环境配置
└── Quick-Start-Tutorial.md           # 快速入门教程
```

### 内容概览

| 文档 | 内容 | 目标读者 |
|------|------|----------|
| **Home.md** | Wiki 导航页，包含完整文档索引 | 所有用户 |
| **Quick-Start-Tutorial.md** | 5分钟快速体验核心功能 | 新手用户 |
| **Development-Setup.md** | 本地开发环境配置，IDE 设置，调试技巧 | 开发者 |
| **Architecture-Overview.md** | 系统架构、数据流、数据库设计、一致性保证 | 架构师、高级开发者 |
| **Best-Practices.md** | 文档管理、搜索优化、性能调优、安全实践 | 所有用户 |
| **FAQ.md** | 15+ 常见问题和解决方案 | 所有用户 |
| **Production-Configuration.md** | HTTPS、监控、备份、性能优化 | 运维人员 |
| **README.md** | Wiki 文档维护和贡献指南 | 贡献者 |

## 🚀 上传到 GitHub Wiki

### 步骤 1: 启用 Wiki

1. 访问你的 GitHub 仓库
2. 点击 "Settings" → "Features"
3. 勾选 "Wikis" 复选框
4. 保存设置

### 步骤 2: 上传文档（3 种方法）

#### 方法 A: 使用 Git（推荐）⭐

```bash
# 1. 克隆 Wiki 仓库
git clone https://github.com/yourusername/knowledge-manager-service.wiki.git

# 2. 进入 Wiki 目录
cd knowledge-manager-service.wiki

# 3. 复制所有文档（不包括 README.md，因为 GitHub Wiki 不需要）
cp ../wiki/*.md .
rm README.md  # GitHub Wiki 有自己的首页

# 4. 提交并推送
git add .
git commit -m "docs: 添加完整的 Wiki 文档

- 系统架构设计
- 开发环境搭建
- 快速入门教程
- 最佳实践指南
- 常见问题解答
- 生产环境配置
- Wiki 导航页面
"
git push origin master

# 5. 访问 Wiki
echo "Wiki 地址: https://github.com/yourusername/knowledge-manager-service/wiki"
```

#### 方法 B: 手动创建页面

1. 访问 `https://github.com/yourusername/knowledge-manager-service/wiki`
2. 点击 "Create the first page"
3. 页面标题输入: `Home`
4. 复制 `wiki/Home.md` 的内容到编辑器
5. 点击 "Save Page"
6. 重复步骤 2-5，创建其他页面

#### 方法 C: 使用脚本自动化

```bash
#!/bin/bash
# upload_wiki.sh

WIKI_REPO="https://github.com/yourusername/knowledge-manager-service.wiki.git"
TEMP_DIR=$(mktemp -d)

# 克隆 Wiki
git clone $WIKI_REPO $TEMP_DIR
cd $TEMP_DIR

# 复制文档
cp ../wiki/*.md .
rm README.md

# 提交
git add .
git commit -m "docs: 更新 Wiki 文档"
git push origin master

# 清理
cd ..
rm -rf $TEMP_DIR

echo "✅ Wiki 文档已更新！"
```

### 步骤 3: 验证上传

访问 Wiki 页面并检查：

```
https://github.com/yourusername/knowledge-manager-service/wiki
```

应该看到：
- ✅ Home 页面作为首页
- ✅ 侧边栏显示所有页面
- ✅ 链接正常工作
- ✅ 代码高亮正常
- ✅ 图片（如果有）正常显示

## 📝 在 README.md 中添加 Wiki 链接

更新项目主 README.md：

```markdown
## 📚 Documentation

- 📖 [**Wiki**](../../wiki) - Comprehensive documentation and guides
  - [Quick Start Tutorial](../../wiki/Quick-Start-Tutorial)
  - [Development Setup](../../wiki/Development-Setup)
  - [Architecture Overview](../../wiki/Architecture-Overview)
  - [Best Practices](../../wiki/Best-Practices)
  - [FAQ](../../wiki/FAQ)
  - [Production Configuration](../../wiki/Production-Configuration)

- 🤝 [**Contributing Guide**](CONTRIBUTING.md) - How to contribute
- 📋 [**Changelog**](CHANGELOG.md) - Version history
- 💡 [**API Documentation**](http://localhost:8000/docs) - Interactive Swagger UI
```

## 🎨 自定义 Wiki

### 1. 添加 Sidebar（侧边栏）

创建 `_Sidebar.md`:

```markdown
**📚 Documentation**

**Getting Started**
* [Home](Home)
* [Quick Start](Quick-Start-Tutorial)
* [FAQ](FAQ)

**Development**
* [Development Setup](Development-Setup)
* [Architecture](Architecture-Overview)
* [Best Practices](Best-Practices)

**Deployment**
* [Production Config](Production-Configuration)

**Resources**
* [API Docs](http://localhost:8000/docs)
* [GitHub](https://github.com/yourusername/knowledge-manager-service)
```

### 2. 添加 Footer（页脚）

创建 `_Footer.md`:

```markdown
---

📖 **Knowledge Manager Service** | 
[GitHub](https://github.com/yourusername/knowledge-manager-service) | 
[Issues](https://github.com/yourusername/knowledge-manager-service/issues) | 
[Discussions](https://github.com/yourusername/knowledge-manager-service/discussions)

*Last updated: 2026-01-05*
```

### 3. 上传侧边栏和页脚

```bash
cd knowledge-manager-service.wiki
cat > _Sidebar.md << 'EOF'
# 这里粘贴侧边栏内容
EOF

cat > _Footer.md << 'EOF'
# 这里粘贴页脚内容
EOF

git add _Sidebar.md _Footer.md
git commit -m "docs: 添加侧边栏和页脚"
git push
```

## 🔄 维护 Wiki

### 更新现有文档

```bash
# 1. 编辑本地文档
vim wiki/FAQ.md

# 2. 同步到 Wiki 仓库
cd knowledge-manager-service.wiki
cp ../wiki/FAQ.md .
git add FAQ.md
git commit -m "docs: 更新 FAQ，添加新问题"
git push
```

### 添加新文档

```bash
# 1. 创建新文档
vim wiki/New-Guide.md

# 2. 更新 Home.md 添加链接
vim wiki/Home.md

# 3. 同步到 Wiki
cd knowledge-manager-service.wiki
cp ../wiki/New-Guide.md .
cp ../wiki/Home.md .
git add .
git commit -m "docs: 添加新指南"
git push
```

### 版本管理

Wiki 也支持 Git 版本控制：

```bash
# 查看历史
cd knowledge-manager-service.wiki
git log --oneline

# 回滚到某个版本
git revert <commit-hash>
git push

# 查看某个文件的历史
git log --follow FAQ.md
```

## 📊 Wiki 最佳实践

### 1. 文档组织

```
推荐的 Wiki 结构：

Home（首页）
├── Getting Started（入门）
│   ├── Quick Start
│   ├── Installation
│   └── FAQ
├── Development（开发）
│   ├── Setup
│   ├── Architecture
│   └── Testing
├── Deployment（部署）
│   └── Production Config
└── Reference（参考）
    └── API Docs
```

### 2. 链接规范

```markdown
# ✅ 推荐：使用相对链接
[Development Setup](Development-Setup)
[FAQ](FAQ)

# ❌ 避免：绝对 URL
[FAQ](https://github.com/.../wiki/FAQ)
```

### 3. 图片管理

```bash
# 在 Wiki 仓库创建 images 目录
cd knowledge-manager-service.wiki
mkdir images
cp ../assets/*.png images/

# 在 Markdown 中引用
![架构图](images/architecture.png)
```

### 4. 代码示例

````markdown
# 使用语言标识符启用语法高亮
```python
def hello():
    print("Hello, World!")
```

```bash
docker-compose up -d
```

```yaml
services:
  app:
    image: myapp:latest
```
````

## ✅ 检查清单

完成 Wiki 设置后，确认：

- [ ] 已启用 GitHub Wiki 功能
- [ ] 已上传所有 8 个核心文档
- [ ] Home 页面显示正常（作为首页）
- [ ] 所有内部链接正常工作
- [ ] 代码块语法高亮正常
- [ ] 已创建 _Sidebar.md（侧边栏）
- [ ] 已创建 _Footer.md（页脚）
- [ ] 主 README.md 已添加 Wiki 链接
- [ ] 已测试在移动端的显示效果

## 🎯 下一步

Wiki 设置完成后：

1. **宣传 Wiki**
   - 在 README 中突出显示
   - 在 Issue 模板中引用相关文档
   - 在 PR 模板中提醒更新文档

2. **持续更新**
   - 定期审查和更新内容
   - 根据用户反馈改进
   - 添加更多教程和示例

3. **收集反馈**
   - 在文档底部添加反馈链接
   - 通过 Discussions 收集建议
   - 分析 Wiki 访问统计

## 📞 需要帮助？

如有问题，请：

- 查看 [GitHub Wiki 官方文档](https://docs.github.com/en/communities/documenting-your-project-with-wikis)
- 提交 Issue 到项目仓库
- 在 Discussions 中提问

---

**创建时间**: 2026-01-05  
**文档数量**: 8 个核心文档  
**总行数**: 3467 行  
**状态**: ✅ 准备就绪
