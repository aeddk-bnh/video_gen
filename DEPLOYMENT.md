# Deployment Guide - YouTube-to-AI Video Generator

This guide covers deploying the system to production environments.

## Table of Contents

1. [Production Readiness Checklist](#production-readiness-checklist)
2. [Environment Setup](#environment-setup)
3. [Database Migration](#database-migration)
4. [Deployment Options](#deployment-options)
5. [Monitoring & Logging](#monitoring--logging)
6. [Scaling Considerations](#scaling-considerations)
7. [Security](#security)

---

## Production Readiness Checklist

Before deploying to production:

### Configuration
- [ ] All API keys configured via environment variables
- [ ] Redis connection secured with password
- [ ] CORS origins restricted to allowed domains
- [ ] Debug mode disabled (`DEBUG=false`)
- [ ] Logging level set appropriately
- [ ] File upload limits configured
- [ ] Rate limiting enabled

### Infrastructure
- [ ] PostgreSQL database provisioned
- [ ] Redis instance provisioned (persistent)
- [ ] S3 bucket created for media storage
- [ ] CDN configured for video delivery
- [ ] Load balancer configured
- [ ] SSL certificates installed

### Monitoring
- [ ] Application monitoring (e.g., Sentry)
- [ ] Performance monitoring (e.g., New Relic)
- [ ] Log aggregation (e.g., ELK stack)
- [ ] Uptime monitoring
- [ ] Alert rules configured

### Security
- [ ] API authentication implemented
- [ ] HTTPS enforced
- [ ] Secrets managed via vault
- [ ] Input validation comprehensive
- [ ] Rate limiting configured
- [ ] Firewall rules applied

---

## Environment Setup

### Required Services

1. **Application Server** (API + Workers)
   - CPU: 4+ cores
   - RAM: 8+ GB
   - Storage: 50+ GB SSD

2. **Redis** (Task Queue)
   - RAM: 2+ GB
   - Persistence enabled

3. **PostgreSQL** (when implemented)
   - RAM: 4+ GB
   - Storage: 100+ GB

4. **Object Storage** (S3 or compatible)
   - Unlimited scalable storage

### Environment Variables

Production `.env`:

```env
# Application
DEBUG=false
APP_NAME=YouTube-to-AI Video Generator
APP_VERSION=1.0.0

# Database (future)
DATABASE_URL=postgresql://user:password@host:5432/dbname

# Redis
REDIS_URL=redis://:password@redis-host:6379/0
CELERY_BROKER_URL=redis://:password@redis-host:6379/0
CELERY_RESULT_BACKEND=redis://:password@redis-host:6379/0

# API Keys
OPENAI_API_KEY=sk-...
ELEVENLABS_API_KEY=...

# Storage
STORAGE_TYPE=s3
S3_BUCKET=video-generation-media
S3_REGION=us-east-1
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...

# Security
SECRET_KEY=your-secret-key-here
ALLOWED_ORIGINS=https://yourdomain.com,https://app.yourdomain.com

# Monitoring
SENTRY_DSN=https://...@sentry.io/...

# Limits
MAX_WORD_COUNT=5000
MAX_VIDEO_DURATION_SECONDS=3600
MAX_CONCURRENT_PROJECTS=10
```

---

## Database Migration

### From In-Memory to PostgreSQL

1. **Install database dependencies**:
   ```bash
   pip install psycopg2-binary sqlalchemy alembic
   ```

2. **Create database models** (in `app/models/db.py`):
   ```python
   from sqlalchemy import Column, String, Integer, DateTime, Float
   from sqlalchemy.ext.declarative import declarative_base
   
   Base = declarative_base()
   
   class ProjectDB(Base):
       __tablename__ = "projects"
       id = Column(String, primary_key=True)
       youtube_url = Column(String, nullable=False)
       # ... other fields
   ```

3. **Setup Alembic**:
   ```bash
   alembic init migrations
   alembic revision --autogenerate -m "Initial migration"
   alembic upgrade head
   ```

4. **Replace storage layer**:
   - Update `app/core/storage.py` to use SQLAlchemy
   - Maintain same interface for backwards compatibility

---

## Deployment Options

### Option 1: Docker Deployment (Recommended)

**Dockerfile** (create in `backend/`):

```dockerfile
FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**docker-compose.yml**:

```yaml
version: '3.8'

services:
  api:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis
    volumes:
      - ./media:/app/media

  worker:
    build: ./backend
    command: celery -A app.workers.celery_app worker --loglevel=info
    environment:
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis
    volumes:
      - ./media:/app/media

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis-data:/data

volumes:
  redis-data:
```

Deploy:
```bash
docker-compose up -d
```

### Option 2: Kubernetes Deployment

**deployment.yaml**:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: video-gen-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: video-gen-api
  template:
    metadata:
      labels:
        app: video-gen-api
    spec:
      containers:
      - name: api
        image: your-registry/video-gen-api:latest
        ports:
        - containerPort: 8000
        env:
        - name: REDIS_URL
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: redis-url
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: video-gen-worker
spec:
  replicas: 2
  selector:
    matchLabels:
      app: video-gen-worker
  template:
    metadata:
      labels:
        app: video-gen-worker
    spec:
      containers:
      - name: worker
        image: your-registry/video-gen-api:latest
        command: ["celery", "-A", "app.workers.celery_app", "worker"]
```

### Option 3: Traditional Server Deployment

**Using systemd** (Linux):

1. Create service file `/etc/systemd/system/video-gen-api.service`:
   ```ini
   [Unit]
   Description=Video Generation API
   After=network.target

   [Service]
   Type=simple
   User=www-data
   WorkingDirectory=/opt/video_gen/backend
   Environment="PATH=/opt/video_gen/backend/venv/bin"
   ExecStart=/opt/video_gen/backend/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

2. Create worker service `/etc/systemd/system/video-gen-worker.service`:
   ```ini
   [Unit]
   Description=Video Generation Worker
   After=network.target

   [Service]
   Type=simple
   User=www-data
   WorkingDirectory=/opt/video_gen/backend
   Environment="PATH=/opt/video_gen/backend/venv/bin"
   ExecStart=/opt/video_gen/backend/venv/bin/celery -A app.workers.celery_app worker
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

3. Enable and start:
   ```bash
   systemctl enable video-gen-api
   systemctl enable video-gen-worker
   systemctl start video-gen-api
   systemctl start video-gen-worker
   ```

---

## Monitoring & Logging

### Application Monitoring (Sentry)

1. Install Sentry SDK:
   ```bash
   pip install sentry-sdk[fastapi]
   ```

2. Configure in `main.py`:
   ```python
   import sentry_sdk
   
   sentry_sdk.init(
       dsn=settings.SENTRY_DSN,
       environment="production",
       traces_sample_rate=0.1
   )
   ```

### Structured Logging (ELK Stack)

Configure log shipping to Elasticsearch:

```python
# In app/core/logging.py
from pythonjsonlogger import jsonlogger

handler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter()
handler.setFormatter(formatter)
```

### Metrics (Prometheus)

Add metrics endpoint:

```bash
pip install prometheus-fastapi-instrumentator
```

```python
# In main.py
from prometheus_fastapi_instrumentator import Instrumentator

Instrumentator().instrument(app).expose(app)
```

---

## Scaling Considerations

### Horizontal Scaling

1. **API Servers**: Run multiple instances behind load balancer
2. **Workers**: Scale worker count based on queue depth
3. **Database**: Use read replicas for heavy read workloads

### Queue Management

Monitor queue depth:
```bash
redis-cli LLEN celery
```

Auto-scale workers based on queue depth:
```python
# celery autoscale
celery -A app.workers.celery_app worker --autoscale=10,2
```

### Caching Strategy

Implement Redis caching for:
- Video metadata
- Generated scripts (for regeneration)
- Image URLs (temporary)

### CDN Integration

Use CDN for video delivery:
- Upload to S3
- Distribute via CloudFront
- Return CDN URL in API response

---

## Security

### API Authentication

Implement JWT authentication:

```bash
pip install python-jose[cryptography] passlib[bcrypt]
```

Add auth middleware:
```python
from fastapi.security import HTTPBearer
security = HTTPBearer()

@router.post("/projects")
async def create_project(
    request: ProjectCreateRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    # Verify JWT token
    ...
```

### Rate Limiting

Implement rate limiting:

```bash
pip install slowapi
```

```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.post("/api/v1/projects")
@limiter.limit("10/hour")
async def create_project(...):
    ...
```

### Input Sanitization

- Validate YouTube URLs strictly
- Sanitize file paths
- Limit word count ranges
- Check file sizes

---

## Performance Optimization

1. **Parallel Scene Processing**: Process multiple scenes concurrently
2. **Image Caching**: Cache generated images for regeneration
3. **Lazy Loading**: Load Whisper model only when needed
4. **Connection Pooling**: Use connection pools for Redis/DB

---

## Backup & Disaster Recovery

1. **Database Backups**: Daily automated backups
2. **Media Backups**: S3 versioning enabled
3. **Configuration Backups**: Store in version control
4. **Disaster Recovery Plan**: Document recovery procedures

---

## Cost Optimization

1. **Use Edge TTS**: Free alternative to ElevenLabs
2. **Batch Processing**: Group API calls to reduce costs
3. **Auto-scaling**: Scale down during low usage
4. **Object Storage Lifecycle**: Archive old videos to Glacier

---

## Maintenance

### Regular Tasks

- [ ] Monitor API key usage
- [ ] Review error logs weekly
- [ ] Update dependencies monthly
- [ ] Audit security quarterly
- [ ] Review costs monthly
- [ ] Clean up old projects

### Health Checks

Implement comprehensive health checks:

```python
@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "redis": check_redis(),
        "disk_space": check_disk_space(),
        "ffmpeg": check_ffmpeg(),
    }
```

---

For deployment assistance, contact the DevOps team.
