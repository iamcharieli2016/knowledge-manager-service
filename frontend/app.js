// API配置
let API_BASE_URL = localStorage.getItem('api_base_url') || 'http://localhost:8000';
let API_V1 = `${API_BASE_URL}/api/v1`;

// 确保API_BASE_URL总是最新的
function updateAPIBaseURL() {
    API_BASE_URL = localStorage.getItem('api_base_url') || 'http://localhost:8000';
    API_V1 = `${API_BASE_URL}/api/v1`;
    console.log('API Base URL:', API_BASE_URL);
    console.log('API V1:', API_V1);
}

// 工具函数
const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => document.querySelectorAll(selector);

// API请求封装
async function apiRequest(endpoint, options = {}) {
    try {
        const url = `${API_V1}${endpoint}`;
        console.log('API Request:', url, options);
        
        const response = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });
        
        if (!response.ok) {
            let errorMsg = 'API请求失败';
            try {
                const error = await response.json();
                errorMsg = error.detail || JSON.stringify(error);
            } catch (e) {
                errorMsg = `HTTP ${response.status}: ${response.statusText}`;
            }
            throw new Error(errorMsg);
        }
        
        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        showNotification(error.message, 'error');
        throw error;
    }
}

// 通知函数
function showNotification(message, type = 'info') {
    // 创建通知容器（如果不存在）
    let container = $('#notification-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'notification-container';
        container.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 10000;
            max-width: 400px;
        `;
        document.body.appendChild(container);
    }
    
    // 创建通知元素
    const notification = document.createElement('div');
    const colors = {
        success: '#10b981',
        error: '#ef4444',
        warning: '#f59e0b',
        info: '#3b82f6'
    };
    
    notification.style.cssText = `
        background: ${colors[type] || colors.info};
        color: white;
        padding: 12px 20px;
        margin-bottom: 10px;
        border-radius: 8px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
        animation: slideIn 0.3s ease;
        cursor: pointer;
    `;
    notification.textContent = message;
    
    // 添加动画
    const style = document.createElement('style');
    style.textContent = `
        @keyframes slideIn {
            from { transform: translateX(400px); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        @keyframes slideOut {
            from { transform: translateX(0); opacity: 1; }
            to { transform: translateX(400px); opacity: 0; }
        }
    `;
    if (!$('style[data-notification-styles]')) {
        style.setAttribute('data-notification-styles', 'true');
        document.head.appendChild(style);
    }
    
    // 点击关闭
    notification.addEventListener('click', () => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    });
    
    // 添加到容器
    container.appendChild(notification);
    
    // 3秒后自动消失
    setTimeout(() => {
        if (notification.parentElement) {
            notification.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => notification.remove(), 300);
        }
    }, 3000);
}

// 导航切换
$$('.nav-item').forEach(item => {
    item.addEventListener('click', (e) => {
        e.preventDefault();
        const page = item.dataset.page;
        
        $$('.nav-item').forEach(i => i.classList.remove('active'));
        item.classList.add('active');
        
        $$('.page-content').forEach(p => p.classList.remove('active'));
        $(`#${page}-page`).classList.add('active');
        
        // 加载对应页面数据
        switch(page) {
            case 'folders':
                loadFolders();
                loadFoldersStats();
                break;
            case 'documents':
                loadDocuments();
                loadFoldersForFilter();
                break;
            case 'recall-test':
                loadFoldersForTest();
                break;
        }
    });
});

// ===== 文件夹管理 =====
async function loadFolders() {
    try {
        const data = await apiRequest('/folders/?limit=100');
        const grid = $('#folders-grid');
        
        if (data.items.length === 0) {
            grid.innerHTML = `
                <div class="empty-state" style="grid-column: 1/-1;">
                    <i class="fas fa-folder-open"></i>
                    <p>暂无文件夹，点击创建按钮开始</p>
                </div>
            `;
            return;
        }
        
        grid.innerHTML = data.items.map(folder => `
            <div class="folder-card" data-id="${folder.id}">
                <div class="folder-card-header">
                    <div class="folder-icon">
                        <i class="fas fa-folder"></i>
                    </div>
                    <div>
                        <h3>${folder.name}</h3>
                        ${folder.scene ? `<span class="folder-scene">${folder.scene}</span>` : ''}
                    </div>
                </div>
                ${folder.description ? `<p class="folder-description">${folder.description}</p>` : ''}
                <div class="folder-stats">
                    <div class="folder-stat">
                        <div class="folder-stat-value">${folder.document_count}</div>
                        <div class="folder-stat-label">文档</div>
                    </div>
                    <div class="folder-stat">
                        <div class="folder-stat-value">-</div>
                        <div class="folder-stat-label">分块</div>
                    </div>
                </div>
            </div>
        `).join('');
        
        // 添加点击事件
        $$('.folder-card').forEach(card => {
            card.addEventListener('click', () => {
                const folderId = card.dataset.id;
                viewFolderDetails(folderId);
            });
        });
    } catch (error) {
        console.error('加载文件夹失败:', error);
    }
}

async function loadFoldersStats() {
    try {
        const data = await apiRequest('/folders/all/stats');
        
        let totalFolders = 0;
        let totalDocs = 0;
        let totalVectorized = 0;
        let totalChunks = 0;
        
        data.stats.forEach(stat => {
            totalFolders++;
            totalDocs += stat.document_count;
            totalVectorized += stat.vectorized_count;
            totalChunks += stat.total_chunks;
        });
        
        $('#total-folders').textContent = totalFolders;
        $('#total-documents').textContent = totalDocs;
        $('#vectorized-documents').textContent = totalVectorized;
        $('#total-chunks').textContent = totalChunks;
    } catch (error) {
        console.error('加载统计失败:', error);
    }
}

async function viewFolderDetails(folderId) {
    try {
        console.log('查看文件夹详情:', folderId);
        
        // 获取文件夹信息
        const folder = await apiRequest(`/folders/${folderId}`);
        const stats = await apiRequest(`/folders/${folderId}/stats`);
        
        console.log('文件夹信息:', folder);
        console.log('统计信息:', stats);
        
        // 切换到文档页面
        $$('.nav-item').forEach(i => i.classList.remove('active'));
        $$('.page-content').forEach(p => p.classList.remove('active'));
        
        // 激活文档导航和页面
        const docNavItem = $(`.nav-item[data-page="documents"]`);
        if (docNavItem) docNavItem.classList.add('active');
        $('#documents-page').classList.add('active');
        
        // 先加载文件夹筛选器列表
        await loadFoldersForFilter();
        
        // 设置文件夹筛选器
        const select = $('#folder-filter');
        if (select) {
            select.value = folderId;
            console.log('设置筛选器为:', folderId, '实际值:', select.value);
        } else {
            console.warn('找不到文件夹筛选器元素');
        }
        
        // 加载该文件夹的文档
        await loadDocuments(1, folderId);
        
        // 显示文件夹信息提示
        showNotification(
            `正在查看「${folder.name}」- ${stats.document_count} 个文档`,
            'success'
        );
    } catch (error) {
        console.error('查看文件夹详情失败:', error);
        showNotification('查看文件夹详情失败: ' + error.message, 'error');
    }
}

// 创建文件夹
$('#create-folder-btn').addEventListener('click', () => {
    $('#create-folder-modal').classList.add('active');
});

// 取消按钮
$('#cancel-folder-btn').addEventListener('click', () => {
    $('#create-folder-modal').classList.remove('active');
    clearFolderForm();
});

// 关闭按钮
$$('#create-folder-modal .modal-close').forEach(el => {
    el.addEventListener('click', () => {
        $('#create-folder-modal').classList.remove('active');
        clearFolderForm();
    });
});

$('#confirm-create-folder-btn').addEventListener('click', async () => {
    const name = $('#folder-name').value.trim();
    const description = $('#folder-description').value.trim();
    const scene = $('#folder-scene').value;
    
    if (!name) {
        showNotification('请输入文件夹名称', 'error');
        return;
    }
    
    // 构建请求数据，只包含非空字段
    const data = { name };
    if (description) data.description = description;
    if (scene) data.scene = scene;
    
    try {
        await apiRequest('/folders/', {
            method: 'POST',
            body: JSON.stringify(data)
        });
        
        showNotification('文件夹创建成功', 'success');
        $('#create-folder-modal').classList.remove('active');
        clearFolderForm();
        loadFolders();
        loadFoldersStats();
    } catch (error) {
        // 错误已在apiRequest中处理
    }
});

function clearFolderForm() {
    $('#folder-name').value = '';
    $('#folder-description').value = '';
    $('#folder-scene').value = '';
}

// ===== 文档管理 =====
async function loadDocuments(page = 1, folderId = null) {
    try {
        console.log('加载文档列表, 页数:', page, '文件夹ID:', folderId);
        
        let url = `/documents/?skip=${(page - 1) * 20}&limit=20`;
        if (folderId) {
            url += `&folder_id=${folderId}`;
        }
        
        const data = await apiRequest(url);
        console.log('文档数据:', data);
        
        const tbody = $('#documents-tbody');
        if (!tbody) {
            console.error('找不到文档表格元素 #documents-tbody');
            return;
        }
        
        if (!data || !data.items || data.items.length === 0) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="7" style="text-align: center; padding: 40px;">
                        <div class="empty-state">
                            <i class="fas fa-file-alt" style="font-size: 48px; color: #666; margin-bottom: 16px;"></i>
                            <p>暂无文档</p>
                        </div>
                    </td>
                </tr>
            `;
            return;
        }
        
        // 获取所有文件夹信息用于显示名称
        let folders = {};
        try {
            const foldersData = await apiRequest('/folders/?limit=100');
            foldersData.items.forEach(f => {
                folders[f.id] = f.name;
            });
        } catch (e) {
            console.warn('获取文件夹列表失败:', e);
        }
        
        tbody.innerHTML = data.items.map(doc => {
            const fileType = getFileTypeDisplay(doc.file_type, doc.filename);
            const folderInfo = doc.folder_id ? (folders[doc.folder_id] || `文件夹 #${doc.folder_id}`) : '默认';
            
            return `
                <tr>
                    <td>
                        <div style="display: flex; align-items: center; gap: 8px;">
                            ${getFileIcon(doc.filename)}
                            <div>
                                <div>${doc.filename}</div>
                                <small style="color: #888; font-size: 12px;">${folderInfo}</small>
                            </div>
                        </div>
                    </td>
                    <td>${fileType}</td>
                    <td>${formatFileSize(doc.file_size || 0)}</td>
                    <td>${doc.chunk_count || 0}</td>
                    <td><span class="status-badge status-${doc.status}">${getStatusText(doc.status)}</span></td>
                    <td>${formatDate(doc.created_at)}</td>
                    <td>
                        <button class="btn-secondary btn-sm" onclick="deleteDocument(${doc.id})" title="删除文档">
                            <i class="fas fa-trash"></i>
                        </button>
                    </td>
                </tr>
            `;
        }).join('');
        
        console.log(`✅ 已加载 ${data.items.length} 个文档`);
    } catch (error) {
        console.error('❌ 加载文档失败:', error);
        const tbody = $('#documents-tbody');
        if (tbody) {
            tbody.innerHTML = `
                <tr>
                    <td colspan="7" style="text-align: center; padding: 40px; color: #ef4444;">
                        <i class="fas fa-exclamation-triangle" style="font-size: 48px; margin-bottom: 16px;"></i>
                        <p>加载文档失败: ${error.message}</p>
                    </td>
                </tr>
            `;
        }
    }
}

async function loadFoldersForFilter() {
    try {
        const data = await apiRequest('/folders/?limit=100');
        const select = $('#folder-filter');
        
        if (!select) {
            console.warn('找不到文件夹筛选器元素');
            return;
        }
        
        select.innerHTML = '<option value="">所有文件夹</option>' +
            data.items.map(f => `<option value="${f.id}">${f.name}</option>`).join('');
        
        console.log('✅ 文件夹筛选器已加载', data.items.length, '个文件夹');
    } catch (error) {
        console.error('❌ 加载文件夹列表失败:', error);
    }
}


// 上传文档
$('#upload-document-btn').addEventListener('click', async () => {
    // 加载文件夹选项
    try {
        const data = await apiRequest('/folders/?limit=100');
        $('#upload-folder-id').innerHTML = '<option value="">默认（无文件夹）</option>' +
            data.items.map(f => `<option value="${f.id}">${f.name}</option>`).join('');
        
        // 如果当前有选中的文件夹，自动设置
        const currentFolderId = $('#folder-filter').value;
        if (currentFolderId) {
            $('#upload-folder-id').value = currentFolderId;
        }
    } catch (error) {
        console.error('加载文件夹列表失败:', error);
    }
    
    $('#upload-document-modal').classList.add('active');
});

// 取消上传按钮
$('#cancel-upload-btn').addEventListener('click', () => {
    $('#upload-document-modal').classList.remove('active');
});

// 关闭上传模态框按钮
$$('#upload-document-modal .modal-close').forEach(el => {
    el.addEventListener('click', () => {
        $('#upload-document-modal').classList.remove('active');
    });
});

// 点击"下一步"打开配置模态框
$('#confirm-upload-btn').addEventListener('click', () => {
    const fileInput = $('#file-input');
    const file = fileInput.files[0];
    
    if (!file) {
        showNotification('请选择文件', 'error');
        return;
    }
    
    // 显示文件信息
    const fileSizeText = formatFileSize(file.size);
    $('#config-file-info').textContent = `${file.name} (${fileSizeText})`;
    
    // 关闭上传模态框，打开配置模态框
    $('#upload-document-modal').classList.remove('active');
    $('#document-config-modal').classList.add('active');
});

// 返回上传模态框
$('#cancel-config-btn').addEventListener('click', () => {
    $('#document-config-modal').classList.remove('active');
    $('#upload-document-modal').classList.add('active');
});

// 关闭配置模态框
$$('#document-config-modal .modal-close').forEach(el => {
    el.addEventListener('click', () => {
        $('#document-config-modal').classList.remove('active');
    });
});

// 开始上传（配置完成）
$('#confirm-config-btn').addEventListener('click', async () => {
    const fileInput = $('#file-input');
    const file = fileInput.files[0];
    
    if (!file) {
        showNotification('请选择文件', 'error');
        return;
    }
    
    const folderId = $('#upload-folder-id').value;
    const autoVectorize = $('#auto-vectorize').checked;
    
    // 收集配置参数
    const config = {
        // 分段配置
        chunk_mode: $('#chunk-mode').value,
        chunk_size: parseInt($('#chunk-size').value),
        chunk_overlap: parseInt($('#chunk-overlap').value),
        chunk_separator: $('#chunk-separator').value,
        enable_preprocessing: $('#enable-preprocessing').checked,
        // 检索配置
        enable_vector_search: $('#enable-vector-search').checked,
        enable_rerank: $('#enable-rerank').checked,
        default_top_k: parseInt($('#default-top-k').value),
        score_threshold: parseFloat($('#score-threshold').value),
        enable_fulltext: $('#enable-fulltext').checked
    };
    
    console.log('📝 收集的配置参数:', config);
    console.log('✅ 分块配置:', {
        chunk_size: config.chunk_size,
        chunk_overlap: config.chunk_overlap,
        chunk_separator: config.chunk_separator
    });
    console.log('✅ 检索配置:', {
        enable_vector_search: config.enable_vector_search,
        enable_rerank: config.enable_rerank,
        default_top_k: config.default_top_k,
        score_threshold: config.score_threshold,
        enable_fulltext: config.enable_fulltext
    });
    
    const formData = new FormData();
    formData.append('file', file);
    
    // 构建完整的URL参数
    const params = new URLSearchParams({
        auto_vectorize: autoVectorize
    });
    
    if (folderId) {
        params.append('folder_id', folderId);
    }
    
    // 分块配置
    if (config.chunk_size) {
        params.append('chunk_size', config.chunk_size);
    }
    if (config.chunk_overlap) {
        params.append('chunk_overlap', config.chunk_overlap);
    }
    if (config.chunk_separator) {
        params.append('chunk_separator', config.chunk_separator);
    }
    
    // 检索配置
    params.append('enable_vector_search', config.enable_vector_search);
    params.append('enable_rerank', config.enable_rerank);
    params.append('default_top_k', config.default_top_k);
    params.append('score_threshold', config.score_threshold);
    params.append('enable_fulltext', config.enable_fulltext);
    
    const fullUrl = `${API_V1}/documents/upload?${params.toString()}`;
    console.log('🚀 开始上传文档...');
    console.log('📄 文件:', file.name, `(${(file.size / 1024).toFixed(2)} KB)`);
    console.log('🔗 请求URL:', fullUrl);
    console.log('📦 URL参数:', Object.fromEntries(params));
    console.log('⚙️ 完整配置:', config);
    
    try {
        const response = await fetch(fullUrl, {
            method: 'POST',
            body: formData,
            // 注意：不要设置 Content-Type，让浏览器自动设置 multipart/form-data
        });
        
        console.log('Response status:', response.status);
        
        if (!response.ok) {
            let errorMsg = '上传失败';
            try {
                const errorData = await response.json();
                errorMsg = errorData.detail || errorData.message || errorMsg;
            } catch (e) {
                errorMsg = `HTTP ${response.status}: ${response.statusText}`;
            }
            throw new Error(errorMsg);
        }
        
        const result = await response.json();
        console.log('Upload result:', result);
        
        showNotification(`文档上传成功: ${result.filename}`, 'success');
        $('#document-config-modal').classList.remove('active');
        fileInput.value = '';
        loadDocuments();
        loadFoldersStats(); // 刷新统计
        
        // 重置配置表单为默认值
        resetConfigForm();
    } catch (error) {
        console.error('Upload error:', error);
        showNotification(error.message || 'Failed to fetch', 'error');
    }
});

// 重置配置表单
function resetConfigForm() {
    $('#chunk-mode').value = 'auto';
    $('#chunk-size').value = 1024;
    $('#chunk-overlap').value = 50;
    $('#chunk-separator').value = '\\n\\n';
    $('#enable-preprocessing').checked = true;
    // 注：index-mode和embedding-model已隐藏或改为只读，不需要重置
    $('#enable-vector-search').checked = true;
    $('#enable-rerank').checked = false;
    $('#default-top-k').value = 5;
    $('#score-threshold').value = 0.5;
    $('#enable-fulltext').checked = false;
}

// ===== 召回测试 =====
async function loadFoldersForTest() {
    try {
        const data = await apiRequest('/folders/?limit=100');
        const select = $('#test-folder-filter');
        
        select.innerHTML = data.items.map(f => 
            `<option value="${f.id}">${f.name}</option>`
        ).join('');
    } catch (error) {
        console.error('加载文件夹列表失败:', error);
    }
}

$('#run-test-btn').addEventListener('click', async () => {
    const query = $('#test-query').value.trim();
    
    if (!query) {
        showNotification('请输入查询文本', 'error');
        return;
    }
    
    const strategy = $('#recall-strategy').value;
    const topK = parseInt($('#test-top-k').value);
    const useRerank = $('#test-use-rerank').checked;
    
    // 获取选中的文件夹
    const select = $('#test-folder-filter');
    const selectedFolders = Array.from(select.selectedOptions).map(o => parseInt(o.value));
    
    const requestBody = {
        query,
        recall_strategy: strategy,
        top_k: topK,
        use_rerank: useRerank,
        folder_ids: selectedFolders.length > 0 ? selectedFolders : null
    };
    
    try {
        $('#run-test-btn').disabled = true;
        $('#run-test-btn').innerHTML = '<i class="fas fa-spinner fa-spin"></i> 测试中...';
        
        const data = await apiRequest('/recall/test', {
            method: 'POST',
            body: JSON.stringify(requestBody)
        });
        
        displayTestResults(data);
    } catch (error) {
        console.error('召回测试失败:', error);
    } finally {
        $('#run-test-btn').disabled = false;
        $('#run-test-btn').innerHTML = '<i class="fas fa-play"></i> 运行测试';
    }
});

function displayTestResults(data) {
    const meta = $('#results-meta');
    meta.innerHTML = `
        找到 ${data.total} 条结果 | 耗时 ${data.took_ms}ms | 策略: ${data.strategy}
    `;
    
    const resultsList = $('#results-list');
    
    if (data.results.length === 0) {
        resultsList.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-search"></i>
                <p>未找到相关结果</p>
            </div>
        `;
        return;
    }
    
    resultsList.innerHTML = data.results.map((result, index) => `
        <div class="result-item">
            <div class="result-header">
                <span><strong>#${index + 1}</strong> 文档ID: ${result.document_id} | 分块ID: ${result.chunk_id}</span>
                <span class="result-score">${result.score.toFixed(4)}</span>
            </div>
            <div class="result-content">${result.content}</div>
            <div class="result-meta">
                ${result.folder_id ? `<span><i class="fas fa-folder"></i> 文件夹: ${result.folder_id}</span>` : ''}
            </div>
        </div>
    `).join('');
}

// ===== 设置 =====
$('#save-settings-btn').addEventListener('click', () => {
    const baseUrl = $('#api-base-url').value.trim();
    
    // 验证URL格式
    if (!baseUrl.startsWith('http://') && !baseUrl.startsWith('https://')) {
        showNotification('API地址必须以http://或https://开头', 'error');
        return;
    }
    
    localStorage.setItem('api_base_url', baseUrl);
    updateAPIBaseURL(); // 更新全局API配置
    showNotification('设置已保存，页面将刷新以应用新配置', 'success');
    
    // 延迟刷新页面以应用新配置
    setTimeout(() => {
        location.reload();
    }, 1000);
});

// 工具函数
function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString('zh-CN');
}

function getFileTypeDisplay(mimeType, filename) {
    // 从MIME类型或文件名推断文件类型
    const ext = filename.split('.').pop().toLowerCase();
    
    const typeMap = {
        'pdf': 'PDF',
        'doc': 'Word',
        'docx': 'Word',
        'txt': '文本',
        'md': 'Markdown',
        'json': 'JSON',
        'csv': 'CSV',
        'xlsx': 'Excel',
        'xls': 'Excel',
        'pptx': 'PPT',
        'ppt': 'PPT',
        'png': '图片',
        'jpg': '图片',
        'jpeg': '图片',
        'gif': '图片',
        'svg': '图片'
    };
    
    return typeMap[ext] || ext.toUpperCase();
}

function getFileIcon(filename) {
    const ext = filename.split('.').pop().toLowerCase();
    
    const iconMap = {
        'pdf': '<i class="fas fa-file-pdf" style="color: #ef4444;"></i>',
        'doc': '<i class="fas fa-file-word" style="color: #3b82f6;"></i>',
        'docx': '<i class="fas fa-file-word" style="color: #3b82f6;"></i>',
        'txt': '<i class="fas fa-file-alt" style="color: #888;"></i>',
        'md': '<i class="fas fa-file-code" style="color: #10b981;"></i>',
        'xlsx': '<i class="fas fa-file-excel" style="color: #10b981;"></i>',
        'xls': '<i class="fas fa-file-excel" style="color: #10b981;"></i>',
        'pptx': '<i class="fas fa-file-powerpoint" style="color: #f59e0b;"></i>',
        'ppt': '<i class="fas fa-file-powerpoint" style="color: #f59e0b;"></i>',
        'png': '<i class="fas fa-file-image" style="color: #8b5cf6;"></i>',
        'jpg': '<i class="fas fa-file-image" style="color: #8b5cf6;"></i>',
        'jpeg': '<i class="fas fa-file-image" style="color: #8b5cf6;"></i>',
        'gif': '<i class="fas fa-file-image" style="color: #8b5cf6;"></i>'
    };
    
    return iconMap[ext] || '<i class="fas fa-file" style="color: #888;"></i>';
}

function getStatusText(status) {
    const statusMap = {
        'pending': '等待中',
        'processing': '处理中',
        'completed': '已完成',
        'failed': '失败'
    };
    return statusMap[status] || status;
}

window.deleteDocument = async function(id) {
    if (!confirm('确定要删除这个文档吗？')) return;
    
    try {
        await apiRequest(`/documents/${id}`, { method: 'DELETE' });
        showNotification('文档已删除', 'success');
        loadDocuments();
    } catch (error) {
        // 错误已处理
    }
};

// 初始化
document.addEventListener('DOMContentLoaded', () => {
    // 更新API配置
    updateAPIBaseURL();
    
    // 检查API配置是否正确（前端在8080，后端应在8000）
    const currentPort = window.location.port;
    if (currentPort === '8080' && API_BASE_URL.includes(':8080')) {
        console.warn('⚠️ API配置错误: API地址不应使用8080端口');
        console.warn('🔧 自动修复为: http://localhost:8000');
        localStorage.setItem('api_base_url', 'http://localhost:8000');
        updateAPIBaseURL();
        showNotification('已自动修正API配置为 http://localhost:8000', 'warning');
    }
    
    // 测试API连接
    testAPIConnection();
    
    // 加载默认页面
    loadFolders();
    loadFoldersStats();
    
    // 设置API地址
    $('#api-base-url').value = API_BASE_URL;
    
    // 绑定文件夹筛选器事件
    const folderFilter = $('#folder-filter');
    if (folderFilter) {
        folderFilter.addEventListener('change', () => {
            const folderId = folderFilter.value;
            console.log('文件夹筛选改变:', folderId || '所有文件夹');
            loadDocuments(1, folderId || null);
        });
        console.log('✅ 文件夹筛选器事件已绑定');
    }
});

// 测试API连接
async function testAPIConnection() {
    try {
        const response = await fetch(`${API_BASE_URL}/`, {
            method: 'GET',
            timeout: 5000
        });
        if (response.ok) {
            console.log('✅ API连接成功');
        } else {
            console.warn('⚠️ API响应异常:', response.status);
        }
    } catch (error) {
        console.error('❌ API连接失败:', error.message);
        showNotification(`API连接失败: ${error.message}`, 'error');
    }
}
