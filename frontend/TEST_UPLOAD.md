# 文档上传测试步骤

## 1. 确认服务状态

### 后端服务（必须运行）
```bash
docker-compose ps app
# 应该显示: Up (healthy)
```

### 前端服务
```bash
# 在 frontend 目录运行
python3 -m http.server 8080
```

## 2. 访问前端

浏览器访问：http://localhost:8080

## 3. 检查API配置

**打开开发者工具（F12）→ Console标签**

应该看到：
```
✅ API Base URL: http://localhost:8000
✅ API V1: http://localhost:8000/api/v1
```

如果看到8080，页面会自动修正并显示橙色通知。

## 4. 测试上传流程

### 步骤1：点击"上传文档"按钮
- 位置：文档页面右上角

### 步骤2：填写上传信息
- 选择文件夹（可选）
- 勾选"自动向量化"
- 选择文件

### 步骤3：点击"下一步"
- 进入配置页面
- 可以配置分块策略等（使用默认值即可）

### 步骤4：点击"开始上传"
- 查看Console输出：
  ```
  Uploading file to: http://localhost:8000/api/v1/documents/upload?...
  Response status: 200
  Upload result: {document_id: 9, ...}
  ```

### 步骤5：验证结果
- 应该看到绿色通知："文档上传成功"
- 文档列表自动刷新
- 新文档出现在列表中

## 5. 常见问题排查

### 问题1：still shows 8080
```javascript
// 在Console执行
localStorage.clear();
location.reload();
```

### 问题2：CORS错误
- 确认前端通过 http://localhost:8080 访问（不是 file://）
- 确认后端在 8000 端口运行

### 问题3：API连接失败
```bash
# 检查后端服务
docker-compose logs --tail=20 app

# 重启后端
docker-compose restart app
```

### 问题4：上传失败
```bash
# 检查MinIO服务
docker-compose ps minio

# 检查后端日志
docker-compose logs --tail=50 app | grep -i error
```

## 6. 验证向量化（配置API Key后）

如果配置了QWEN_API_KEY：
1. 上传后等待20-30秒
2. 刷新文档列表
3. 状态应从"等待中"→"已完成"
4. 分块数应>0

## 端口说明

- **8080**: 前端静态文件服务（你访问的页面）
- **8000**: 后端API服务（前端调用的接口）
- **9000**: MinIO对象存储
- **5432**: PostgreSQL数据库
- **19530**: Milvus向量数据库
- **6379**: Redis缓存

**关键**: 前端页面在8080，但API请求必须发到8000！
