# Embedding模型选项修复说明

**修复日期**: 2026-01-04  
**问题**: 配置页面显示错误的Embedding模型选项

---

## 🔴 问题描述

### 修复前：
- 页面显示OpenAI的模型选项：
  - text-embedding-3-large
  - text-embedding-3-small  
  - text-embedding-ada-002
- ❌ 但实际系统使用的是通义千问(Qwen)模型：`qwen3-embedding-4b`
- ❌ 造成用户混淆

---

## ✅ 修复方案

### 设计决策：

**为什么不支持单文档自定义embedding模型？**

1. **向量空间一致性**：
   - 所有文档必须使用相同的embedding模型
   - 不同模型生成的向量在不同的向量空间中
   - 无法在不同向量空间中进行相似度比较

2. **系统架构**：
   - Embedding模型是全局配置
   - 在 `app/core/config.py` 中设置
   - 通过环境变量 `EMBEDDING_MODEL` 配置

### 修改内容：

#### 1. **HTML界面** (frontend/index.html)

**修改前**：
```html
<select id="embedding-model" class="select-input">
    <option value="text-embedding-3-large" selected>text-embedding-3-large</option>
    <option value="text-embedding-3-small">text-embedding-3-small</option>
    <option value="text-embedding-ada-002">text-embedding-ada-002</option>
</select>
```

**修改后**：
```html
<div style="padding: 12px; background: #f5f5f5; border-radius: 6px;">
    <div style="display: flex; align-items: center; gap: 8px;">
        <i class="fas fa-info-circle" style="color: #4a90e2;"></i>
        <div>
            <div style="font-weight: 500;">qwen3-embedding-4b</div>
            <small>通义千问 4B 模型 - 全局配置，所有文档使用相同模型</small>
        </div>
    </div>
</div>
<small style="color: #888;">
    <i class="fas fa-lock"></i>
    此配置为全局设置，可在系统设置中修改
</small>
```

#### 2. **前端JavaScript** (frontend/app.js)

**移除**：
```javascript
embedding_model: $('#embedding-model').value,  // 已删除
index_mode: $('input[name="index-mode"]:checked').value,  // 已删除
```

**原因**：这些参数不传递到后端，移除避免混淆

#### 3. **隐藏"索引方式"选项**

```html
<div class="config-section" style="display: none;">
    <!-- 索引方式暂时隐藏，因为未实现 -->
</div>
```

---

## 📋 当前配置页面说明

### ✅ 实际生效的配置（传递到后端）

#### 1. 分段配置
- `chunk_size`: 分段最大长度 (默认1024)
- `chunk_overlap`: 分段重叠长度 (默认50)
- `chunk_separator`: 分段标识符 (默认`\n\n`)

**传递方式**: URL参数 → Celery任务

#### 2. 检索配置
- `enable_vector_search`: 启用向量检索 (默认true)
- `enable_rerank`: 启用Rerank (默认false)
- `default_top_k`: Top K (默认5)
- `score_threshold`: Score阈值 (默认0.5)
- `enable_fulltext`: 启用全文检索BM25 (默认false)

**传递方式**: URL参数 → document.metadata

### ℹ️ 仅供展示的配置（不传递到后端）

#### 1. Embedding模型
- 显示：`qwen3-embedding-4b`
- 说明：全局配置，不可单独设置
- 修改方式：在`.env`文件或系统设置中修改

#### 2. 分段模式
- `chunk_mode`: 通用/自定义 (前端UI，未实现)

#### 3. 文本预处理
- `enable_preprocessing`: 启用预处理 (前端UI，未实现)

#### 4. 索引方式
- `index_mode`: 高质量/经济 (已隐藏，未实现)

---

## 🎯 用户体验改进

### 修复前：
```
用户选择 "text-embedding-3-large"
    ↓
点击上传
    ↓
实际使用 "qwen3-embedding-4b"
    ↓
用户困惑：为什么选择没生效？
```

### 修复后：
```
显示 "qwen3-embedding-4b (全局配置)"
    ↓
用户明确知道系统使用的模型
    ↓
如需修改，提示去系统设置
    ↓
避免混淆 ✅
```

---

## 🔧 如何修改Embedding模型

### 方法1: 修改环境变量

编辑 `.env` 文件：
```bash
EMBEDDING_MODEL=qwen3-embedding-4b
```

支持的模型：
- `qwen3-embedding-4b` (推荐，4B参数)
- `text-embedding-v3` (V3版本)
- `text-embedding-v2` (V2版本)

### 方法2: 修改配置文件

编辑 `app/core/config.py`：
```python
EMBEDDING_MODEL: str = "qwen3-embedding-4b"
```

### 重启服务：
```bash
docker-compose restart app celery_worker
```

---

## 🧪 验证修改

### 1. 打开配置页面

访问 http://localhost:8080 → 上传文档

### 2. 检查Embedding模型显示

应该看到：
```
🧠 Embedding 模型

ℹ️ qwen3-embedding-4b
   通义千问 4B 模型 - 全局配置，所有文档使用相同模型

🔒 此配置为全局设置，可在系统设置中修改
```

### 3. 确认不再有选择框

- ✅ 不再显示下拉选择
- ✅ 只显示当前配置的模型
- ✅ 说明为全局配置

---

## 📊 配置项对比

| 配置项 | 是否可单独设置 | 传递到后端 | 说明 |
|--------|---------------|-----------|------|
| chunk_size | ✅ | ✅ | 每个文档可不同 |
| chunk_overlap | ✅ | ✅ | 每个文档可不同 |
| chunk_separator | ✅ | ✅ | 每个文档可不同 |
| enable_vector_search | ✅ | ✅ | 保存到metadata |
| enable_rerank | ✅ | ✅ | 保存到metadata |
| default_top_k | ✅ | ✅ | 保存到metadata |
| score_threshold | ✅ | ✅ | 保存到metadata |
| enable_fulltext | ✅ | ✅ | 保存到metadata |
| **embedding_model** | ❌ | ❌ | **全局配置** |
| chunk_mode | ❌ | ❌ | UI展示，未实现 |
| enable_preprocessing | ❌ | ❌ | UI展示，未实现 |
| index_mode | ❌ | ❌ | 已隐藏，未实现 |

---

## 💡 未来增强

### 可能的改进：

1. **动态加载当前模型**
   ```javascript
   // 从API获取当前配置的模型
   const config = await fetch('/api/v1/config/embedding-model');
   // 显示在页面上
   ```

2. **系统设置页面**
   - 集中管理全局配置
   - 包括embedding模型、API密钥等
   - 需要管理员权限

3. **模型性能对比**
   - 显示各模型的维度、速度、精度
   - 帮助用户选择合适的模型

---

## ✅ 总结

### 问题：
- 页面显示OpenAI模型，实际使用Qwen模型
- 造成用户混淆

### 修复：
1. ✅ 改为只读显示当前模型
2. ✅ 说明为全局配置
3. ✅ 隐藏未实现的选项
4. ✅ 清理前端代码

### 结果：
- 用户清楚知道系统使用的模型
- 避免错误预期
- 界面更简洁明了

---

**状态**: 🎉 已修复  
**版本**: v1.1  
**相关文件**:
- `frontend/index.html` (line 382-398)
- `frontend/app.js` (line 519-533)
