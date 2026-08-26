# FinWise AI — Production Deployment Guide

## 1. Architecture Overview

```
                      [ User Browser / Web Client ]
                                    │
                                    ▼ (HTTPS / Port 443)
                        [ Nginx Production Web Server ]
                          │                       │
           (Serves React SPA /dist)         (Proxy Pass /api/*)
                          │                       │
                          ▼                       ▼
                     [ Static Assets ]     [ FastAPI Backend ]
                                                  │
                         ┌────────────────────────┼────────────────────────┐
                         │                        │                        │
                         ▼                        ▼                        ▼
                [ PostgreSQL DB ]        [ SMTP Mail Gateway ]   [ Recurring Scheduler ]
             (Async SQLAlchemy / asyncpg)     (TLS Port 587)      (Worker / Cron CLI)
```

FinWise AI is built as a production-grade multi-container application:
- **Frontend**: React 18 + Vite SPA compiled to static HTML/JS/CSS assets, served via Nginx with SPA route fallback (`try_files $uri $uri/ /index.html;`) and reverse proxy for backend API endpoints.
- **Backend API**: Python 3.12 + FastAPI + Uvicorn ASGI server with rate limiting (`slowapi`), JWT authentication, security headers, and structured JSON logging.
- **Database**: PostgreSQL 15+ managed instance with async SQLAlchemy 2.0 and `asyncpg` driver. Schema migrations managed via Alembic (`alembic upgrade head`).
- **Worker / Scheduler**: Independent background worker calling `python -m app.cli.recurring_processor` on a daily schedule.
- **Email Gateway**: Standard SMTP integration (TLS/SSL port 587) for secure single-use password reset tokens.

---

## 2. Recommended Hosting Platforms

For student portfolio or production deployment, choose one of the following simple architectures:

### Option A: Render / Railway (Recommended PaaS — Simplest Setup)
- **Frontend**: Render Static Site (Deploy `./frontend/dist` or build from Git repository).
- **Backend**: Render Web Service (Docker runtime using `./backend/Dockerfile`).
- **Database**: Render PostgreSQL Managed Instance (PostgreSQL 15+).
- **Scheduler**: Render Cron Job (`python -m app.cli.recurring_processor` scheduled daily at 00:05 UTC).

### Option B: Docker Compose on VPS (DigitalOcean / Hetzner / AWS EC2)
- Deploy using the production [`docker-compose.yml`](file:///c:/Users/Aum/Desktop/Finwise-Ai/Finwise-ai/docker-compose.yml) included in the project repository.
- Reverse proxy via Nginx / Traefik with Let's Encrypt SSL (`certbot`).

---

## 3. Environment Variables Reference

Copy `.env.example` to `.env` in production and populate real credentials. **NEVER commit `.env` files to Git.**

| Variable Name | Required | Example Production Value | Description |
|---|---|---|---|
| `PROJECT_NAME` | Yes | `"FinWise AI"` | Application display name |
| `ENVIRONMENT` | Yes | `"production"` | Enables production security checks (fails if secret key is default) |
| `API_V1_STR` | Yes | `"/api/v1"` | API URL prefix |
| `SECRET_KEY` | **Yes** | `f83a9d...` *(min 32 chars)* | Cryptographically secure random secret key |
| `JWT_ALGORITHM` | Yes | `"HS256"` | Algorithm for signing JWT access & refresh tokens |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Yes | `30` | Access token lifespan in minutes |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Yes | `7` | Refresh token lifespan in days |
| `POSTGRES_SERVER` | Yes | `"db"` or managed host | Database hostname |
| `POSTGRES_PORT` | Yes | `5432` | Database port |
| `POSTGRES_USER` | Yes | `"finwise_prod"` | Database user |
| `POSTGRES_PASSWORD` | **Yes** | *[Strong Password]* | Database password |
| `POSTGRES_DB` | Yes | `"finwise_db"` | Database name |
| `DATABASE_URL` | Optional | `postgresql+asyncpg://...` | Full connection string (overrides individual POSTGRES_* params) |
| `CORS_ORIGINS` | **Yes** | `"https://finwise.yourdomain.com"` | Comma-separated list of allowed frontend origins (No `*` allowed) |
| `FRONTEND_URL` | Yes | `"https://finwise.yourdomain.com"` | Public frontend domain for password reset links |
| `SMTP_HOST` | Yes | `"smtp.sendgrid.net"` / `"smtp.gmail.com"` | SMTP mail server host |
| `SMTP_PORT` | Yes | `587` | SMTP mail server port (587 for STARTTLS) |
| `SMTP_USER` | Yes | `"apikey"` | SMTP authentication username |
| `SMTP_PASSWORD` | Yes | *[SMTP Password / API Key]* | SMTP authentication password |
| `EMAILS_FROM_EMAIL` | Yes | `"noreply@finwise.ai"` | Sender email address for password reset messages |
| `VITE_API_BASE_URL` | Yes | `"/api/v1"` | Frontend API base endpoint URL |

---

## 4. Step-by-Step Deployment Instructions

### Step 4.1: Database Provisioning & Schema Migrations
1. Provision a PostgreSQL 15+ database instance.
2. Export `DATABASE_URL` pointing to your PostgreSQL instance:
   ```bash
   export DATABASE_URL="postgresql+asyncpg://user:password@host:5432/finwise_db"
   ```
3. Run Alembic database migrations:
   ```bash
   cd backend
   alembic upgrade head
   ```
4. Verify schema is up to date:
   ```bash
   alembic check
   ```

### Step 4.2: Backend Deployment (FastAPI)
1. Build and run backend container:
   ```bash
   docker build -t finwise-backend ./backend
   docker run -d --name finwise_backend \
     -p 8000:8000 \
     --env-file .env \
     finwise-backend
   ```
2. Verify backend startup & health endpoint:
   ```bash
   curl -i http://localhost:8000/health
   # Expected response: {"status":"healthy","project":"FinWise AI","version":"1.0.0"}
   ```

### Step 4.3: Frontend Deployment (React + Nginx)
1. Build production static bundle:
   ```bash
   cd frontend
   npm ci
   npm run build
   ```
2. Build Nginx container:
   ```bash
   docker build -t finwise-frontend ./frontend
   docker run -d --name finwise_frontend -p 80:80 finwise-frontend
   ```

### Step 4.4: Recurring Transactions Scheduler Setup
Run the scheduler worker using Docker Compose or Cron:
- **Docker Container**: Included in `docker-compose.yml` (`finwise_scheduler` service).
- **Crontab (System Cron)**:
  ```cron
  5 0 * * * cd /var/www/finwise/backend && /usr/bin/python3 -m app.cli.recurring_processor >> /var/log/finwise_recurring.log 2>&1
  ```

---

## 5. Security & Verification Checklist

- [x] **Production Secret Enforcement**: Application startup fails if `SECRET_KEY` is missing or default.
- [x] **Security Headers**: Response headers contain `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`.
- [x] **CORS Origins**: Production restricts origins exclusively to configured domain (`CORS_ORIGINS`).
- [x] **Password Reset Security**: Reset tokens stored exclusively as SHA-256 hashes, expiring in 15 minutes, with full session revocation on successful reset.
- [x] **OpenAPI Documentation**: Swagger (`/docs`) and ReDoc (`/redoc`) disabled when `ENVIRONMENT=production`.
- [x] **Exception Sanitization**: 500 internal server errors return generic user messages in production without exposing stack traces or database info.

---

## 6. Troubleshooting & Rollback Procedures

### Troubleshooting
- **Database Connection Failure**: Verify `POSTGRES_SERVER`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and database firewall rules.
- **CORS Rejected**: Check browser console logs for CORS origin mismatches. Ensure `CORS_ORIGINS` exact match including protocol (`https://`).
- **Migrations Out of Sync**: Run `alembic current` to inspect database revision and `alembic upgrade head` to catch up.

### Rollback Procedure
1. Revert Git repository to previous verified release tag:
   ```bash
   git checkout tags/v1.0.0
   ```
2. Downgrade Alembic database schema if necessary:
   ```bash
   cd backend
   alembic downgrade -1
   ```
3. Rebuild and restart Docker production containers:
   ```bash
   docker-compose down
   docker-compose up -d --build
   ```
