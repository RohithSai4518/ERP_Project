# Nexus ERP - Enterprise Production Deployment & Runbook

This guide covers production deployment architectures, database configuration, security hardening, load balancing, caching, and backup/disaster recovery procedures.

---

## 1. System Requirements & Architecture Stack

```
[ Clients / Mobile / Browsers ]
               │
               ▼  (HTTPS / TLS 1.3 - Port 443)
       ┌───────────────┐
       │ Nginx Reverse │  --> SSL Termination, Static Asset Caching, Rate Limiting
       │ Proxy Gateway │
       └───────┬───────┘
               │  (Unix Domain Socket / HTTP Proxy)
       ┌───────▼───────┐
       │  Gunicorn /   │  --> WSGI Application Server (4-8 Worker Processes)
       │    Uvicorn    │
       └───────┬───────┘
               │
      ┌────────┴────────┬──────────────────┐
      ▼                 ▼                  ▼
┌──────────────┐ ┌───────────────┐ ┌──────────────┐
│  PostgreSQL  │ │  Redis Cache  │ │ Local / S3   │
│  16+ Database│ │  & Session DB │ │ Media Vault  │
└──────────────┘ └───────────────┘ └──────────────┘
```

### 1.1. Minimum Hardware Recommendations
- **Small Enterprise (1-100 Concurrent Users)**: 4 vCPUs, 8 GB RAM, 100 GB NVMe SSD.
- **Mid-to-Large Enterprise (100-1,000 Concurrent Users)**: 8-16 vCPUs, 32 GB RAM, 500 GB NVMe SSD, Managed PostgreSQL Cluster.

---

## 2. Environment Configuration (`.env`)

Never store production secrets, master database credentials, or encryption keys in source control. Create a `.env` file in the project root:

```ini
# Production Django Environment
DJANGO_SECRET_KEY=production-cryptographic-random-secret-key-min-64-characters
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=erp.nexus-corp.com,127.0.0.1,localhost

# Database Connection (PostgreSQL)
DB_ENGINE=django.db.backends.postgresql
DB_NAME=nexus_erp_production
DB_USER=nexus_db_admin
DB_PASSWORD=SecureProductionDatabasePassword2026!
DB_HOST=127.0.0.1
DB_PORT=5432

# Redis Cache & Sessions
REDIS_URL=redis://127.0.0.1:6379/1

# Security & Cookie Flags
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True
```

---

## 3. Database Initialization & Data Seeding

Run the standard migration pipeline:

```bash
# 1. Apply Schema Migrations
python manage.py makemigrations
python manage.py migrate

# 2. Collect Static CSS/JS Assets
python manage.py collectstatic --noinput

# 3. Populate Master Enterprise Demo / Seed Data
python manage.py seed_erp
```

---

## 4. Nginx Reverse Proxy Configuration

Create `/etc/nginx/sites-available/nexus_erp`:

```nginx
upstream nexus_app {
    server unix:/run/gunicorn/nexus_erp.sock fail_timeout=0;
}

server {
    listen 80;
    server_name erp.nexus-corp.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name erp.nexus-corp.com;

    ssl_certificate /etc/letsencrypt/live/erp.nexus-corp.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/erp.nexus-corp.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;

    client_max_body_size 50M;

    # Static Assets Cache
    location /static/ {
        alias /var/www/nexus_erp/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, no-transform";
    }

    # Uploaded Media Documents
    location /media/ {
        alias /var/www/nexus_erp/media/;
        expires 7d;
    }

    # WSGI Proxy Pass
    location / {
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Host $http_host;
        proxy_redirect off;
        proxy_pass http://nexus_app;
    }
}
```

---

## 5. Systemd Gunicorn Service

Create `/etc/systemd/system/nexus_erp.service`:

```ini
[Unit]
Description=Nexus ERP Gunicorn Daemon
After=network.target postgresql.service

[Service]
User=nexus
Group=www-data
WorkingDirectory=/var/www/nexus_erp
ExecStart=/var/www/nexus_erp/venv/bin/gunicorn \
          --access-logfile - \
          --workers 5 \
          --bind unix:/run/gunicorn/nexus_erp.sock \
          config.wsgi:application

Restart=always
RestartSec=5s

[Install]
WantedBy=multi-user.target
```

---

## 6. Disaster Recovery & Automated Backup Runbook

### 6.1. Daily Database Dump Script
Create `/usr/local/bin/backup_nexus_erp.sh`:
```bash
#!/bin/bash
BACKUP_DIR="/var/backups/nexus_erp"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
FILENAME="nexus_backup_${TIMESTAMP}.sql.gz"

mkdir -p ${BACKUP_DIR}
pg_dump -U nexus_db_admin nexus_erp_production | gzip > ${BACKUP_DIR}/${FILENAME}

# Retain 30 days of daily backups
find ${BACKUP_DIR} -type f -name "*.sql.gz" -mtime +30 -delete
```

### 6.2. Disaster Recovery Database Restoration
To restore from a backup archive:
```bash
gunzip -c /var/backups/nexus_erp/nexus_backup_YYYYMMDD_HHMMSS.sql.gz | psql -U nexus_db_admin -d nexus_erp_production
```
