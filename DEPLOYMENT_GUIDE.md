# Deploying FinWise AI

## Render

1. Provision PostgreSQL and an API web service in the same region. Use backend as the Docker root. Configure ENVIRONMENT=production, a random SECRET_KEY from openssl rand -hex 32, and DATABASE_URL from the database private connection details. Keep credentials in service secrets. The image runs Alembic before Uvicorn and respects PORT. Use one instance during migration. Set the health check to /ready.
2. Create a static site rooted at frontend. Use Node 24, npm ci && npm run build and publish dist. Set VITE_API_BASE_URL to the HTTPS API origin followed by /api/v1. Rewrite /* to /index.html for client navigation. Rebuild after changing the API URL.
3. Set FRONTEND_URL and BACKEND_CORS_ORIGINS on the API to the exact HTTPS site origin without a trailing slash. Set SMTP_HOST, SMTP_PORT (587 for STARTTLS), SMTP_USER, SMTP_PASSWORD and EMAILS_FROM_EMAIL. Verify sender approval and outbound connectivity.
4. Configure one daily job from backend running python -m app.cli.recurring_processor with the same database and environment settings. Check the first execution before enabling recurring use.

## Docker Compose

Copy .env.example to .env locally. Set unique POSTGRES_PASSWORD and SECRET_KEY values, FRONTEND_URL, CORS_ORIGINS and SMTP settings. Use docker compose up -d --build. Terminate HTTPS at a trusted proxy and restrict direct access to port 8000. Nginx forwards /api to the backend. Keep the database volume across deployments.

## Operations

Monitor /health for process availability and /ready for database access. Alert on readiness failures, repeated 5xx responses, failed scheduler jobs and mail delivery errors. Correlate requests by X-Request-ID.

Enable daily managed backups. Take a snapshot before migrations and periodically restore into a separate database to verify row counts and login. Roll back application code to the last compatible commit if needed. Avoid downgrading the initial migration on a populated database because it drops tables. Restore a verified snapshot if a schema recovery is required.
