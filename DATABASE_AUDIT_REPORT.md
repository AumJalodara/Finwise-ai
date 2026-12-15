# Database verification

Alembic upgraded an empty SQLite database to 14c56d7c6104. Alembic check reported no new operations with type comparison disabled in env.py. The smoke test read a committed expense in another request. No live database was modified.

Hosted PostgreSQL URLs now use asyncpg. Alembic escapes encoded percent signs. Keep the internal URL in the hosting secret store. If an existing installation used create_all, compare the actual schema against the initial migration in a restored copy before attempting an upgrade. Never stamp an unknown schema blindly.

Check persisted rows after a service restart and restore a backup into a separate database before launch.

[GitHub Actions run 49618125485](https://github.com/AumJalodara/Finwise-ai/actions/runs/49618125485) passed on 8051b27. PostgreSQL 15 migration, schema comparison and the two-account smoke test succeeded in CI. The Python suite, clean npm installation, frontend tests and build also passed. The database was disposable.
