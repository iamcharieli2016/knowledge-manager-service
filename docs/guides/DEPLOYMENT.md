# Deployment Guide

Complete guide for deploying Knowledge Manager Service.

## 📋 Prerequisites

### System Requirements

- **OS**: Linux, macOS, or Windows with WSL2
- **RAM**: 8GB minimum, 16GB recommended
- **Disk**: 20GB free space
- **Docker**: 20.10.0+
- **Docker Compose**: 2.0.0+

### External Services

- **Qwen API Key**: [Get it here](https://dashscope.aliyun.com)

## 🚀 Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/knowledge-manager-service.git
cd knowledge-manager-service
```

### 2. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env and configure:
# - QWEN_API_KEY=your_api_key_here
# - Other settings as needed
```

### 3. Start Services

```bash
# Using start script (recommended)
./start.sh

# Or manually with docker-compose
docker-compose up -d
```

### 4. Verify Deployment

```bash
# Run verification script
./verify.sh

# Or manually check services
curl http://localhost:8000/health
```

## ⚙️ Configuration

### Environment Variables

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `QWEN_API_KEY` | Qwen API key | - | ✅ Yes |
| `POSTGRES_HOST` | PostgreSQL host | postgres | No |
| `POSTGRES_PORT` | PostgreSQL port | 5433 | No |
| `POSTGRES_USER` | Database user | postgres | No |
| `POSTGRES_PASSWORD` | Database password | postgres | No |
| `POSTGRES_DB` | Database name | kb_manager | No |
| `REDIS_HOST` | Redis host | redis | No |
| `REDIS_PORT` | Redis port | 6380 | No |
| `MILVUS_HOST` | Milvus host | milvus | No |
| `MILVUS_PORT` | Milvus port | 19530 | No |
| `MINIO_ENDPOINT` | MinIO endpoint | minio:9000 | No |
| `MINIO_ACCESS_KEY` | MinIO access key | minioadmin | No |
| `MINIO_SECRET_KEY` | MinIO secret key | minioadmin | No |

### Port Configuration

To avoid conflicts, custom ports are used:

| Service | Internal Port | External Port |
|---------|--------------|---------------|
| FastAPI | 8000 | 8000 |
| PostgreSQL | 5432 | 5433 |
| Redis | 6379 | 6380 |
| MinIO API | 9000 | 9002 |
| MinIO Console | 9001 | 9003 |
| Milvus | 19530 | 19530 |
| Milvus HTTP | 9091 | 9091 |
| Flower | 5555 | 5555 |

## 🐳 Docker Deployment

### Services Overview

```yaml
services:
  - app: FastAPI application
  - celery_worker: Background task processor
  - flower: Celery monitoring
  - postgres: Relational database
  - redis: Cache and message broker
  - milvus-standalone: Vector database
  - minio: Object storage
```

### Container Management

```bash
# Start all services
docker-compose up -d

# Start specific service
docker-compose up -d app

# Stop all services
docker-compose stop

# Stop specific service
docker-compose stop app

# Restart service
docker-compose restart app

# View logs
docker-compose logs -f app

# View logs for all services
docker-compose logs -f

# Execute command in container
docker-compose exec app bash

# Remove containers (keeps data)
docker-compose down

# Remove containers and volumes (deletes data!)
docker-compose down -v
```

### Health Checks

```bash
# Check all containers
docker-compose ps

# Check application health
curl http://localhost:8000/health

# Check Milvus health
curl http://localhost:9091/healthz

# Check MinIO
curl http://localhost:9003

# Check Flower
curl http://localhost:5555
```

## 🔧 Troubleshooting

### Service Won't Start

**PostgreSQL**:
```bash
# Check status
docker-compose ps postgres

# View logs
docker-compose logs postgres

# Restart
docker-compose restart postgres

# Recreate container
docker-compose up -d --force-recreate postgres
```

**Milvus**:
```bash
# Milvus needs ~90 seconds to start
# Check status
curl http://localhost:9091/healthz

# View logs
docker-compose logs milvus-standalone

# Restart
docker-compose restart milvus-standalone
```

**Application**:
```bash
# View logs
docker-compose logs -f app

# Common issues:
# 1. Database not ready -> Wait 30 seconds
# 2. Milvus not ready -> Wait 90 seconds
# 3. Missing API key -> Check .env file
```

### Port Conflicts

If ports are already in use:

1. **Check what's using the port**:
   ```bash
   # Linux/Mac
   lsof -i :8000
   
   # Windows
   netstat -ano | findstr :8000
   ```

2. **Modify docker-compose.yml**:
   ```yaml
   app:
     ports:
       - "8080:8000"  # Change external port
   ```

3. **Or stop conflicting service**:
   ```bash
   # Example: Stop another service using port 8000
   sudo systemctl stop other-service
   ```

### Database Connection Issues

```bash
# 1. Check PostgreSQL is running
docker-compose ps postgres

# 2. Test connection from app container
docker-compose exec app bash
psql -h postgres -U postgres -d kb_manager

# 3. Check environment variables
docker-compose exec app env | grep POSTGRES

# 4. Reset database (WARNING: Deletes all data!)
docker-compose down -v
docker-compose up -d
```

### Milvus Connection Timeout

```bash
# 1. Wait for Milvus to fully start (90 seconds)
sleep 90

# 2. Check Milvus status
curl http://localhost:9091/healthz

# 3. Check logs for errors
docker-compose logs milvus-standalone

# 4. Restart Milvus
docker-compose restart milvus-standalone

# 5. If still failing, check system resources
docker stats
```

### Out of Memory

```bash
# Check memory usage
docker stats

# Increase Docker memory limit:
# Docker Desktop: Settings -> Resources -> Memory

# Or limit individual containers in docker-compose.yml:
services:
  milvus-standalone:
    deploy:
      resources:
        limits:
          memory: 4G
```

## 📊 Monitoring

### Log Monitoring

```bash
# Real-time logs for all services
docker-compose logs -f

# Logs for specific service
docker-compose logs -f app

# Last 100 lines
docker-compose logs --tail=100 app

# Follow logs with timestamps
docker-compose logs -f -t app
```

### Celery Monitoring

Access Flower dashboard:
```
http://localhost:5555
```

Features:
- Task monitoring
- Worker status
- Task history
- Real-time metrics

### MinIO Monitoring

Access MinIO console:
```
http://localhost:9003
Username: minioadmin
Password: minioadmin
```

## 🔄 Updates and Maintenance

### Updating the Application

```bash
# 1. Pull latest code
git pull origin main

# 2. Rebuild containers
docker-compose build app

# 3. Restart services
docker-compose up -d

# 4. Check status
./verify.sh
```

### Database Migrations

```bash
# Run migrations
docker-compose exec app alembic upgrade head

# Create new migration
docker-compose exec app alembic revision --autogenerate -m "description"

# Rollback migration
docker-compose exec app alembic downgrade -1
```

### Backup and Restore

**PostgreSQL**:
```bash
# Backup
docker-compose exec postgres pg_dump -U postgres kb_manager > backup.sql

# Restore
cat backup.sql | docker-compose exec -T postgres psql -U postgres kb_manager
```

**MinIO**:
```bash
# Backup (copy files)
docker-compose exec minio mc cp -r /data/kb-manager backup/

# Or backup entire volume
docker run --rm -v knowledge-manager-service_minio_data:/data -v $(pwd):/backup \
  busybox tar czf /backup/minio_backup.tar.gz /data
```

**Milvus**:
```bash
# Backup collection
docker-compose exec app python -c "
from app.utils.milvus_client import backup_collection
backup_collection('kb_chunks', 'backup/')
"
```

## 🔐 Security

### Production Checklist

- [ ] Change default passwords in `.env`
- [ ] Use strong PostgreSQL password
- [ ] Use strong MinIO credentials
- [ ] Set `DEBUG=false` in production
- [ ] Configure HTTPS/TLS
- [ ] Set up firewall rules
- [ ] Enable authentication on APIs
- [ ] Regular backups configured
- [ ] Monitoring and alerting set up

### HTTPS Configuration

For production, use nginx as reverse proxy:

```nginx
server {
    listen 443 ssl;
    server_name your-domain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 📈 Scaling

### Horizontal Scaling

Scale Celery workers:
```bash
docker-compose up -d --scale celery_worker=3
```

### Resource Limits

```yaml
# In docker-compose.yml
services:
  app:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 4G
        reservations:
          cpus: '1'
          memory: 2G
```

## 🆘 Support

- **Issues**: [GitHub Issues](https://github.com/yourusername/knowledge-manager-service/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/knowledge-manager-service/discussions)
- **Email**: your-email@example.com

---

**Last Updated**: 2024-12-30
