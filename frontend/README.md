# 知识库管理系统 - 前端调试界面

基于Dify风格设计的单页应用调试界面，用于快速测试和调试知识库管理API。

## 📸 功能截图

界面包含以下核心功能：
- 📁 文件夹管理
- 📄 文档管理
- 🔍 召回测试
- ⚙️ 系统设置

## 🚀 快速开始

### 方式1: 使用Python SimpleHTTP服务器

```bash
cd frontend
python3 -m http.server 8080
```

然后访问：http://localhost:8080

### 方式2: 使用Node.js http-server

```bash
cd frontend
npx http-server -p 8080
```

然后访问：http://localhost:8080

### 方式3: 直接打开HTML文件

```bash
cd frontend
open index.html  # macOS
# 或者在浏览器中打开 file:///path/to/frontend/index.html
```

**注意**: 如果直接打开HTML文件，需要确保后端API支持CORS。

## 🔧 配置

### API地址配置

1. 进入「设置」页面
2. 修改「API基础地址」（默认: http://localhost:8000）
3. 点击「保存设置」

配置会保存在浏览器LocalStorage中。

### 后端CORS配置

确保后端已启用CORS：

```python
# app/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## 📋 功能说明

### 1. 文件夹管理

**功能**:
- ✅ 创建文件夹（支持场景标签）
- ✅ 查看文件夹列表
- ✅ 查看文件夹统计（文档数、分块数等）
- 🚧 编辑文件夹（开发中）
- 🚧 删除文件夹（开发中）

**使用方法**:
1. 点击「创建文件夹」按钮
2. 填写文件夹名称、描述和场景标签
3. 点击「创建」

**场景标签**:
- research: 研究
- product: 产品
- legal: 法务
- medical: 医疗
- financial: 财务
- hr: 人力资源

### 2. 文档管理

**功能**:
- ✅ 上传文档到指定文件夹
- ✅ 查看文档列表
- ✅ 按文件夹筛选文档
- ✅ 查看文档状态（待处理、处理中、已完成、失败）
- ✅ 删除文档

**使用方法**:
1. 点击「上传文档」按钮
2. 选择文件夹（可选）
3. 选择文件（支持PDF、DOCX、TXT、MD）
4. 勾选「自动向量化」（推荐）
5. 点击「上传」

**文档状态说明**:
- 🔵 **pending**: 等待处理
- 🟡 **processing**: 正在向量化
- 🟢 **completed**: 处理完成
- 🔴 **failed**: 处理失败

### 3. 召回测试

**功能**:
- ✅ 测试语义检索效果
- ✅ 支持多种召回策略
- ✅ 文件夹筛选
- ✅ Rerank重排序
- ✅ 查看召回结果和分数

**使用方法**:
1. 在「查询文本」框输入问题
2. 选择召回策略：
   - **混合检索**（推荐）: 结合向量和关键词
   - **向量检索**: 基于语义相似度
   - **关键词检索**: 基于BM25算法
3. 设置返回结果数（1-20）
4. 选择要搜索的文件夹（可多选，按住Ctrl/Cmd）
5. 勾选「使用Rerank」以启用重排序
6. 点击「运行测试」

**结果解读**:
- **分数**: 相似度分数，越高越相关
- **文档ID**: 来源文档
- **分块ID**: 具体分块位置
- **内容**: 召回的文本内容

### 4. 系统设置

**功能**:
- ✅ 配置API地址
- ✅ 查看系统信息

## 🎨 界面特性

### 设计风格

- 🌙 深色主题（参考Dify设计）
- 📱 响应式布局
- 🎯 简洁的卡片式设计
- ⚡ 流畅的动画效果

### 颜色系统

- **主色**: #3B82F6 (蓝色)
- **成功**: #10B981 (绿色)
- **警告**: #F59E0B (橙色)
- **危险**: #EF4444 (红色)
- **背景**: #1a1a1a (深灰)

### 交互反馈

- ✅ 按钮悬停效果
- ✅ 卡片点击反馈
- ✅ 加载状态指示
- ✅ 操作结果通知

## 🐛 故障排查

### 问题1: API连接失败

**症状**: 侧边栏显示「API 未连接」

**解决方法**:
1. 确认后端服务已启动
2. 检查API地址配置是否正确
3. 查看浏览器控制台错误信息

```bash
# 启动后端
docker-compose up -d
# 或
python -m uvicorn app.main:app --reload
```

### 问题2: CORS错误

**症状**: 浏览器控制台显示CORS相关错误

**解决方法**:
确保后端已启用CORS中间件（参见上文配置部分）

### 问题3: 文件上传失败

**症状**: 上传文档时提示失败

**可能原因**:
- 文件格式不支持
- 文件大小超限
- 后端MinIO未配置

**解决方法**:
1. 确认文件格式为PDF、DOCX、TXT或MD
2. 检查文件大小（建议<15MB）
3. 确认MinIO服务已启动

### 问题4: 召回测试无结果

**症状**: 运行测试后无结果返回

**可能原因**:
- 知识库为空（无已向量化文档）
- Milvus服务未启动
- 查询文本不匹配

**解决方法**:
1. 先上传并向量化文档
2. 确认Milvus服务状态
3. 尝试使用不同的查询文本

## 📊 开发说明

### 技术栈

- **HTML5**: 语义化结构
- **CSS3**: 现代样式和动画
- **JavaScript (ES6+)**: 原生JS，无框架依赖
- **Font Awesome**: 图标库

### 文件结构

```
frontend/
├── index.html      # 主页面
├── styles.css      # 样式表
├── app.js          # 应用逻辑
└── README.md       # 本文档
```

### API集成

所有API请求通过`apiRequest()`函数封装：

```javascript
// GET请求
const data = await apiRequest('/folders/');

// POST请求
const result = await apiRequest('/folders/', {
    method: 'POST',
    body: JSON.stringify({ name: '新文件夹' })
});

// 文件上传
const formData = new FormData();
formData.append('file', file);
const response = await fetch(`${API_V1}/documents/upload`, {
    method: 'POST',
    body: formData
});
```

### 自定义样式

修改`styles.css`中的CSS变量：

```css
:root {
    --primary-color: #3B82F6;  /* 主色 */
    --bg-dark: #1a1a1a;        /* 背景色 */
    --text-primary: #f5f5f5;   /* 文字色 */
    /* ... */
}
```

### 扩展功能

添加新页面：

1. 在`index.html`中添加导航项和页面内容
2. 在`app.js`中添加对应的加载函数
3. 在导航切换事件中调用加载函数

## 🔄 更新日志

### v1.0.0 (2024-12-30)

**初始版本**
- ✅ 文件夹CRUD
- ✅ 文档上传和列表
- ✅ 召回测试功能
- ✅ 统计卡片展示
- ✅ 深色主题UI

## 🚀 未来计划

- [ ] 文件夹编辑和删除
- [ ] 文档详情查看
- [ ] 分块内容浏览
- [ ] 向量化进度实时显示
- [ ] 批量操作（批量上传、批量删除）
- [ ] 文件夹树形结构可视化
- [ ] 高级搜索筛选
- [ ] 导出召回测试结果
- [ ] 深色/浅色主题切换
- [ ] 国际化支持

## 📚 相关文档

- [API文档](../docs/api/API.md)
- [文件夹功能指南](../docs/guides/FOLDER_MANAGEMENT.md)
- [部署指南](../docs/guides/DEPLOYMENT.md)

## 💡 提示

1. **开发调试**: 打开浏览器开发者工具(F12)查看网络请求和控制台日志
2. **性能优化**: 大量文档时考虑添加虚拟滚动
3. **用户体验**: 所有操作都有加载状态和结果反馈
4. **数据持久化**: API地址配置保存在LocalStorage
5. **安全性**: 生产环境应使用HTTPS并限制CORS来源

---

**开发者**: Knowledge Manager Team  
**最后更新**: 2024-12-30  
**版本**: v1.0.0
