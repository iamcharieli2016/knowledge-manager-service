# Wiki 文档使用说明

本目录包含了 Knowledge Manager Service 的详细 Wiki 文档。

## 📖 如何使用这些文档

### 方式一：在线查看（推荐）

1. 将文档上传到 GitHub Wiki
2. 访问: `https://github.com/yourusername/knowledge-manager-service/wiki`

### 方式二：本地查看

使用 Markdown 阅读器查看这些文件，推荐工具：
- VSCode (Markdown Preview)
- Typora
- MarkText
- 在线：https://dillinger.io/

## 📂 已创建的文档列表

### 核心文档
- ✅ `Home.md` - Wiki 首页和导航
- ✅ `Quick-Start-Tutorial.md` - 5分钟快速入门
- ✅ `FAQ.md` - 常见问题解答

### 开发指南
- ✅ `Development-Setup.md` - 开发环境搭建
- ✅ `Architecture-Overview.md` - 系统架构设计
- ✅ `Best-Practices.md` - 最佳实践指南

### 部署运维
- ✅ `Production-Configuration.md` - 生产环境配置

## 🚀 上传到 GitHub Wiki

### 方法一：使用 Git

```bash
# 1. 克隆 Wiki 仓库
git clone https://github.com/yourusername/knowledge-manager-service.wiki.git

# 2. 复制文档
cp -r wiki/* knowledge-manager-service.wiki/

# 3. 提交并推送
cd knowledge-manager-service.wiki
git add .
git commit -m "添加详细的 Wiki 文档"
git push origin master
```

### 方法二：手动上传

1. 访问你的 GitHub 仓库
2. 点击 "Wiki" 标签页
3. 点击 "Create the first page"
4. 逐个创建页面，复制对应的 Markdown 内容

### 方法三：使用 GitHub CLI

```bash
# 安装 GitHub CLI
# macOS: brew install gh
# Linux: https://github.com/cli/cli/releases

# 认证
gh auth login

# 克隆并上传（同方法一）
```

## 📝 文档维护指南

### 更新文档

```bash
# 1. 修改 wiki/ 目录下的文件
vim wiki/FAQ.md

# 2. 同步到 GitHub Wiki
cd knowledge-manager-service.wiki
cp ../wiki/FAQ.md ./
git add FAQ.md
git commit -m "更新 FAQ"
git push
```

### 添加新文档

1. 在 `wiki/` 目录创建新的 Markdown 文件
2. 在 `Home.md` 中添加链接
3. 同步到 GitHub Wiki

### 文档命名规范

```
# 使用 Pascal-Case，单词之间用短横线连接
Good-Example.md          ✅
bad_example.md           ❌
BadExample.md            ❌
good example.md          ❌
```

## 📋 待补充的文档（可选）

根据实际需求，你可以继续添加以下文档：

### 功能模块详细文档
- [ ] `Document-Management.md` - 文档管理详解
- [ ] `Vector-Search.md` - 向量检索详解
- [ ] `BM25-Search.md` - BM25 检索详解
- [ ] `Hybrid-Recall.md` - 混合召回详解
- [ ] `Rerank.md` - Rerank 重排详解
- [ ] `Folder-Management.md` - 文件夹管理

### 扩展开发
- [ ] `Add-Embedding-Provider.md` - 添加 Embedding 提供商
- [ ] `Custom-Chunking.md` - 自定义分块策略
- [ ] `Plugin-Development.md` - 插件开发
- [ ] `API-Extensions.md` - API 扩展

### 进阶主题
- [ ] `Data-Flow-Design.md` - 数据流设计
- [ ] `Data-Consistency.md` - 数据一致性
- [ ] `Performance-Optimization.md` - 性能优化
- [ ] `Performance-Tuning.md` - 性能调优
- [ ] `Security-Best-Practices.md` - 安全最佳实践
- [ ] `High-Availability.md` - 高可用部署
- [ ] `Monitoring.md` - 监控和告警
- [ ] `Backup-and-Recovery.md` - 备份与恢复

### API 参考
- [ ] `API-Documents.md` - 文档管理 API
- [ ] `API-Search.md` - 搜索 API
- [ ] `API-Folders.md` - 文件夹 API
- [ ] `API-Admin.md` - 系统管理 API

### 其他
- [ ] `Code-Style-Guide.md` - 代码风格指南
- [ ] `Testing-Guide.md` - 测试指南
- [ ] `Debugging-Tips.md` - 调试技巧
- [ ] `Troubleshooting.md` - 故障排查
- [ ] `Data-Migration.md` - 数据迁移
- [ ] `How-to-Contribute.md` - 贡献指南
- [ ] `Pull-Request-Guide.md` - PR 提交指南
- [ ] `Report-Issues.md` - 问题报告指南
- [ ] `Installation-Guide.md` - 安装指南
- [ ] `Project-Structure.md` - 项目结构
- [ ] `API-Design.md` - API 设计原则
- [ ] `Docker-Deployment.md` - Docker 部署

## 🎯 文档编写规范

### Markdown 风格

```markdown
# 一级标题（页面标题，每页只有一个）

简短的介绍段落。

## 二级标题（主要章节）

### 三级标题（子章节）

#### 四级标题（细节）

- 无序列表项
  - 子项

1. 有序列表
2. 第二项

**粗体** 和 *斜体*

`代码内联`

\```bash
# 代码块
echo "Hello World"
\```

> 引用文本

[链接文字](URL)

![图片说明](image-url)
```

### 内容组织

1. **开头**：简短介绍文档目的
2. **目录**：使用二级标题组织
3. **代码示例**：可执行的完整示例
4. **注释**：解释关键步骤
5. **相关链接**：文末添加相关文档链接

### 代码示例要求

```python
# ✅ 好的示例：完整、可执行
def upload_document(file_path: str) -> dict:
    """上传文档到系统
    
    Args:
        file_path: 文件路径
        
    Returns:
        包含 document_id 的字典
    """
    with open(file_path, 'rb') as f:
        response = requests.post(
            "http://localhost:8000/api/v1/documents/upload",
            files={"file": f}
        )
    return response.json()

# 使用示例
result = upload_document("test.pdf")
print(f"Document ID: {result['id']}")
```

```python
# ❌ 避免：不完整、无法运行
result = upload(file)  # 函数未定义
```

## 🔍 文档搜索技巧

### 在 GitHub Wiki 中搜索

1. 使用 Wiki 页面顶部的搜索框
2. 使用 GitHub 全局搜索: `repo:username/knowledge-manager-service wiki:keyword`

### 在本地搜索

```bash
# 搜索关键词
grep -r "关键词" wiki/

# 搜索并显示文件名
grep -rn "关键词" wiki/ | cut -d: -f1 | sort -u
```

## 📊 文档统计

```bash
# 统计文档数量
find wiki/ -name "*.md" | wc -l

# 统计总字数
wc -w wiki/*.md

# 统计总行数
wc -l wiki/*.md
```

## 🤝 贡献文档

欢迎贡献文档！请遵循以下流程：

1. Fork 项目
2. 创建文档分支: `git checkout -b docs/new-guide`
3. 在 `wiki/` 目录添加新文档
4. 更新 `wiki/Home.md` 添加链接
5. 提交 PR

## 📞 反馈

如果发现文档问题或有改进建议：

- 提交 Issue: https://github.com/yourusername/knowledge-manager-service/issues
- 发起讨论: https://github.com/yourusername/knowledge-manager-service/discussions

---

**最后更新**: 2026-01-05
**文档版本**: v1.0
**项目版本**: v0.1.0
