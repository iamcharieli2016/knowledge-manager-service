# 生产环境配置

本文档介绍如何在生产环境中部署和配置 Knowledge Manager Service。

## 🎯 生产环境要求

### 硬件配置

#### 最小配置（测试环境）
```yaml
CPU: 4 核
内存: 8GB
磁盘: 100GB SSD
网络: 100Mbps
```

#### 推荐配置（小规模生产）
```yaml
CPU: 8 核
内存: 16GB
磁盘: 500GB SSD
网络: 1Gbps
```

#### 高性能配置（大规模生产）
```yaml
CPU: 16+ 核
内存: 32GB+
磁盘: 1TB+ NVMe SSD
网络: 10Gbps
```

### 软件要求

```bash
# 操作系统
Ubuntu 20.04+ / CentOS 8+ / Amazon Linux 2

# Docker
Docker 20.10+
Docker Compose 2.0+

# 其他
# - 已配置域名和 SSL 证书
# - 已申请 Qwen API Key
```

## 🔐 安全配置

### 1. 修改默认密码

```bash
# .env 配置文件
# ❌ 避免使用默认值
DATABASE_PASSWORD=postgres
REDIS_PASSWORD=
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin

# ✅ 使用强密码
DATABASE_PASSWORD=$(openssl rand -base64 32)
REDIS_PASSWORD=$(openssl rand -base64 32)
MINIO_ACCESS_KEY=admin_$(openssl rand -hex 8)
MINIO_SECRET_KEY=$(openssl rand -base64 32)
```

### 2. 配置 HTTPS

#### 使用 Nginx 反向代理

```nginx
# /etc/nginx/sites-available/knowledge-manager

upstream knowledge_manager {
    server localhost:8000;
}

server {
    listen 80;
    server_name api.yourdomain.com;
    
    # 重定向到 HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;
    
    # SSL 证书（使用 Let's Encrypt）
    ssl_certificate /etc/letsencrypt/live/api.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.yourdomain.com/privkey.pem;
    
    # SSL 配置
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    
    # 安全头
    add_header Strict-Transport-Security "max-age=31536000" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    
    # 文件上传大小限制
    client_max_body_size 100M;
    
    # 代理配置
    location / {
        proxy_pass http://knowledge_manager;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # 超时配置
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # WebSocket 支持（如果需要）
    location /ws {
        proxy_pass http://knowledge_manager;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

#### 获取免费 SSL 证书

```bash
# 安装 Certbot
sudo apt-get install certbot python3-certbot-nginx

# 获取证书
sudo certbot --nginx -d api.yourdomain.com

# 自动续期
sudo crontab -e
# 添加：
0 3 * * * certbot renew --quiet
```

### 3. 防火墙配置

```bash
# 使用 ufw (Ubuntu)
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp      # SSH
sudo ufw allow 80/tcp      # HTTP
sudo ufw allow 443/tcp     # HTTPS
sudo ufw enable

# 内部服务不对外暴露
# PostgreSQL: 5432 (仅容器内)
# Redis: 6379 (仅容器内)
# Milvus: 19530 (仅容器内)
```

### 4. API 密钥管理

```bash
# 使用 AWS Secrets Manager
aws secretsmanager create-secret \
    --name knowledge-manager/qwen-api-key \
    --secret-string "sk-your-api-key"

# 在应用启动时获取
# startup.sh
export QWEN_API_KEY=$(aws secretsmanager get-secret-value \
    --secret-id knowledge-manager/qwen-api-key \
    --query SecretString --output text)

# 或使用 HashiCorp Vault
vault kv put secret/knowledge-manager \
    qwen_api_key=sk-your-api-key

export QWEN_API_KEY=$(vault kv get -field=qwen_api_key \
    secret/knowledge-manager)
```

## ⚙️ 性能优化

### 1. Docker Compose 生产配置

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  app:
    image: knowledge-manager-service:latest
    restart: always
    deploy:
      resources:
        limits:
          cpus: '4'
          memory: 8G
        reservations:
          cpus: '2'
          memory: 4G
      replicas: 2  # 运行2个实例
    environment:
      - APP_ENV=production
      - DEBUG=False
      - LOG_LEVEL=INFO
      - WORKERS=4  # uvicorn workers
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    networks:
      - backend
      - frontend

  celery_worker:
    image: knowledge-manager-service:latest
    restart: always
    command: celery -A app.tasks.celery_app worker \
      --loglevel=info \
      --concurrency=4 \
      --max-tasks-per-child=1000
    deploy:
      resources:
        limits:
          cpus: '4'
          memory: 8G
      replicas: 2  # 2个 worker 实例
    networks:
      - backend

  postgres:
    image: postgres:16
    restart: always
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 4G
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./backups:/backups
    environment:
      - POSTGRES_PASSWORD=${DATABASE_PASSWORD}
      - POSTGRES_DB=knowledge_db
      - POSTGRES_INITDB_ARGS=--encoding=UTF-8 --lc-collate=C --lc-ctype=C
    command: >
      postgres
      -c max_connections=100
      -c shared_buffers=1GB
      -c effective_cache_size=3GB
      -c maintenance_work_mem=256MB
      -c checkpoint_completion_target=0.9
      -c wal_buffers=16MB
      -c default_statistics_target=100
      -c random_page_cost=1.1
      -c effective_io_concurrency=200
      -c work_mem=10MB
      -c min_wal_size=1GB
      -c max_wal_size=4GB
    networks:
      - backend

  redis:
    image: redis:7-alpine
    restart: always
    command: >
      redis-server
      --maxmemory 2gb
      --maxmemory-policy allkeys-lru
      --save 60 1000
      --appendonly yes
    deploy:
      resources:
        limits:
          cpus: '1'
          memory: 2G
    volumes:
      - redis_data:/data
    networks:
      - backend

  milvus:
    image: milvusdb/milvus:v2.3-latest
    restart: always
    deploy:
      resources:
        limits:
          cpus: '4'
          memory: 8G
    environment:
      - CACHE_SIZE=4096  # 4GB缓存
      - INSERT_BUFFER_SIZE=1024
    volumes:
      - milvus_data:/var/lib/milvus
    networks:
      - backend

volumes:
  postgres_data:
    driver: local
  redis_data:
    driver: local
  milvus_data:
    driver: local
  minio_data:
    driver: local

networks:
  backend:
    driver: bridge
  frontend:
    driver: bridge
```

### 2. 应用配置优化

```python
# app/core/config.py - 生产环境配置

class ProductionSettings(Settings):
    """生产环境配置"""
    
    # 应用配置
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    
    # Workers 配置
    UVICORN_WORKERS: int = 4  # CPU 核心数
    
    # 数据库连接池
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 40
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_POOL_RECYCLE: int = 3600  # 1小时
    
    # Redis 配置
    REDIS_MAX_CONNECTIONS: int = 50
    REDIS_SOCKET_KEEPALIVE: bool = True
    
    # Celery 配置
    CELERY_WORKER_CONCURRENCY: int = 4
    CELERY_WORKER_MAX_TASKS_PER_CHILD: int = 1000
    CELERY_TASK_TIME_LIMIT: int = 3600  # 1小时
    CELERY_TASK_SOFT_TIME_LIMIT: int = 3000  # 50分钟
    
    # 缓存配置
    CACHE_ENABLED: bool = True
    CACHE_TTL: int = 3600  # 1小时
    
    # 限流配置
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 60
```

### 3. 数据库优化

```sql
-- PostgreSQL 优化索引

-- 1. 文档表索引
CREATE INDEX CONCURRENTLY idx_documents_status ON documents(status);
CREATE INDEX CONCURRENTLY idx_documents_folder_id ON documents(folder_id);
CREATE INDEX CONCURRENTLY idx_documents_created_at ON documents(created_at DESC);
CREATE INDEX CONCURRENTLY idx_documents_md5 ON documents(md5_hash);

-- 2. Chunks 表索引
CREATE INDEX CONCURRENTLY idx_chunks_document_id ON document_chunks(document_id);
CREATE INDEX CONCURRENTLY idx_chunks_vector ON document_chunks 
    USING ivfflat (content_vector vector_cosine_ops) 
    WITH (lists = 100);
    
-- 3. 全文索引（BM25）
CREATE INDEX CONCURRENTLY idx_chunks_content_gin ON document_chunks 
    USING gin(to_tsvector('chinese', content));
CREATE INDEX CONCURRENTLY idx_chunks_content_gist ON document_chunks 
    USING gist(to_tsvector('chinese', content));

-- 4. 分区表（大数据量时）
CREATE TABLE document_chunks_partitioned (
    LIKE document_chunks INCLUDING ALL
) PARTITION BY RANGE (created_at);

-- 按月分区
CREATE TABLE document_chunks_2026_01 
    PARTITION OF document_chunks_partitioned
    FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');
    
-- 5. 定期维护
-- 添加到 crontab
0 2 * * * psql -U postgres -d knowledge_db -c "VACUUM ANALYZE;"
```

## 📊 监控和日志

### 1. Prometheus + Grafana

```yaml
# docker-compose.monitoring.yml
version: '3.8'

services:
  prometheus:
    image: prom/prometheus:latest
    restart: always
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    ports:
      - "9090:9090"
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--storage.tsdb.retention.time=30d'

  grafana:
    image: grafana/grafana:latest
    restart: always
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_PASSWORD}
    volumes:
      - grafana_data:/var/lib/grafana
      - ./grafana/dashboards:/etc/grafana/provisioning/dashboards
    depends_on:
      - prometheus

  node-exporter:
    image: prom/node-exporter:latest
    restart: always
    ports:
      - "9100:9100"
    volumes:
      - /proc:/host/proc:ro
      - /sys:/host/sys:ro
      - /:/rootfs:ro
    command:
      - '--path.procfs=/host/proc'
      - '--path.sysfs=/host/sys'
      - '--collector.filesystem.mount-points-exclude=^/(sys|proc|dev|host|etc)($$|/)'

volumes:
  prometheus_data:
  grafana_data:
```

### 2. 日志收集（ELK Stack）

```yaml
# docker-compose.logging.yml
services:
  elasticsearch:
    image: elasticsearch:8.11.0
    environment:
      - discovery.type=single-node
      - "ES_JAVA_OPTS=-Xms2g -Xmx2g"
    volumes:
      - es_data:/usr/share/elasticsearch/data

  logstash:
    image: logstash:8.11.0
    volumes:
      - ./logstash/pipeline:/usr/share/logstash/pipeline
    depends_on:
      - elasticsearch

  kibana:
    image: kibana:8.11.0
    ports:
      - "5601:5601"
    environment:
      - ELASTICSEARCH_HOSTS=http://elasticsearch:9200
    depends_on:
      - elasticsearch
```

### 3. 应用监控指标

```python
# app/core/metrics.py
from prometheus_client import Counter, Histogram, Gauge

# 请求计数
request_count = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

# 请求延迟
request_latency = Histogram(
    'http_request_duration_seconds',
    'HTTP request latency',
    ['method', 'endpoint']
)

# 搜索性能
search_latency = Histogram(
    'search_duration_seconds',
    'Search request duration',
    ['strategy', 'use_rerank']
)

# 文档处理
document_processing = Gauge(
    'documents_processing',
    'Number of documents currently processing'
)

# Celery 任务
celery_task_duration = Histogram(
    'celery_task_duration_seconds',
    'Celery task duration',
    ['task_name']
)
```

## 🔄 备份和恢复

### 1. 自动化备份脚本

```bash
#!/bin/bash
# /opt/knowledge-manager/backup.sh

set -e

# 配置
BACKUP_DIR="/backups"
RETENTION_DAYS=7
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_PATH="$BACKUP_DIR/$DATE"

mkdir -p $BACKUP_PATH

echo "[$(date)] 开始备份..."

# 1. PostgreSQL 备份
echo "备份 PostgreSQL..."
docker exec kb_postgres pg_dump -U postgres -Fc knowledge_db \
    > $BACKUP_PATH/postgres_$DATE.dump

# 2. MinIO 备份
echo "备份 MinIO..."
docker exec kb_minio mc mirror /data/documents \
    /backup/$DATE/minio/ --quiet

# 3. Redis 备份（AOF）
echo "备份 Redis..."
docker exec kb_redis redis-cli BGSAVE
sleep 5
docker cp kb_redis:/data/dump.rdb $BACKUP_PATH/redis_$DATE.rdb

# 4. Milvus 备份
echo "备份 Milvus..."
# 使用 Milvus Backup 工具
# https://github.com/zilliztech/milvus-backup

# 5. 配置文件备份
echo "备份配置..."
cp .env $BACKUP_PATH/
cp docker-compose*.yml $BACKUP_PATH/

# 6. 压缩
echo "压缩备份..."
tar -czf $BACKUP_PATH.tar.gz -C $BACKUP_DIR $DATE/
rm -rf $BACKUP_PATH

# 7. 上传到 S3（可选）
if [ -n "$AWS_S3_BUCKET" ]; then
    echo "上传到 S3..."
    aws s3 cp $BACKUP_PATH.tar.gz \
        s3://$AWS_S3_BUCKET/backups/$DATE.tar.gz
fi

# 8. 清理旧备份
echo "清理旧备份..."
find $BACKUP_DIR -name "*.tar.gz" -mtime +$RETENTION_DAYS -delete

echo "[$(date)] 备份完成: $BACKUP_PATH.tar.gz"
```

### 2. 添加到 Crontab

```bash
# 每天凌晨 3 点备份
sudo crontab -e

# 添加：
0 3 * * * /opt/knowledge-manager/backup.sh >> /var/log/backup.log 2>&1
```

### 3. 恢复脚本

```bash
#!/bin/bash
# /opt/knowledge-manager/restore.sh

BACKUP_FILE=$1

if [ -z "$BACKUP_FILE" ]; then
    echo "用法: ./restore.sh /backups/20260105_030000.tar.gz"
    exit 1
fi

echo "从备份恢复: $BACKUP_FILE"

# 1. 解压备份
TEMP_DIR=$(mktemp -d)
tar -xzf $BACKUP_FILE -C $TEMP_DIR

# 2. 停止服务
docker-compose down

# 3. 恢复 PostgreSQL
docker-compose up -d postgres
sleep 10
docker exec -i kb_postgres pg_restore -U postgres -d knowledge_db -c \
    < $TEMP_DIR/*/postgres_*.dump

# 4. 恢复 MinIO
docker-compose up -d minio
sleep 5
docker exec kb_minio mc mirror $TEMP_DIR/*/minio/ /data/documents/

# 5. 恢复 Redis
docker cp $TEMP_DIR/*/redis_*.rdb kb_redis:/data/dump.rdb
docker-compose restart redis

# 6. 启动所有服务
docker-compose up -d

# 7. 清理
rm -rf $TEMP_DIR

echo "恢复完成！"
```

## 🚀 部署检查清单

部署到生产环境前，请确认：

### 安全
- [ ] 已修改所有默认密码
- [ ] 已配置 HTTPS/SSL
- [ ] 已配置防火墙规则
- [ ] API Key 使用密钥管理服务
- [ ] 已启用访问日志

### 性能
- [ ] Worker 数量已调优
- [ ] 数据库连接池已配置
- [ ] 数据库索引已创建
- [ ] 缓存已启用
- [ ] 资源限制已设置

### 监控
- [ ] 监控系统已部署（Prometheus/Grafana）
- [ ] 日志收集已配置
- [ ] 告警规则已设置
- [ ] 健康检查已配置

### 备份
- [ ] 自动备份脚本已部署
- [ ] 备份策略已测试
- [ ] 恢复流程已验证
- [ ] 异地备份已配置

### 文档
- [ ] 部署文档已更新
- [ ] 运维手册已准备
- [ ] 应急预案已制定
- [ ] 联系方式已确认

---

**相关文档**:
- [监控告警](Monitoring)
- [高可用部署](High-Availability)
- [性能调优](Performance-Tuning)
- [故障排查](Troubleshooting)
