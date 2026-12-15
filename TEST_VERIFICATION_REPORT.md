# Reproducing the checks

Use Python 3.12 for CI and Node 24. Install backend/requirements.txt in an isolated environment. Run python -m pytest -q from backend. In frontend run npm ci, npm test, npm run build and npm audit --omit=dev.

Local results on Python 3.14 and Node 24 were 63 backend tests passed with 393 warnings, 39 frontend tests passed in 14 files, and a successful TypeScript and Vite build. Warnings remain to be triaged.

For the independent smoke test use an empty disposable database only. Set DATABASE_URL, ENVIRONMENT=production and a random SECRET_KEY. Run alembic upgrade head, alembic check and python -m smoke_test in backend. The test leaves two users and a transaction in that database.

[GitHub Actions run 49618125485](https://github.com/AumJalodara/Finwise-ai/actions/runs/49618125485) passed on 8051b27. PostgreSQL 15 migration, schema comparison and the two-account smoke test succeeded in CI. The Python suite, clean npm installation, frontend tests and build also passed. The database was disposable.
