# FinWise AI v1.0.0 release candidate

**NOT PRODUCTION READY**

The local suites passed 102 tests in total. The frontend built successfully. The separate two-account smoke test passed. See TEST_VERIFICATION_REPORT.md for reproduction and SECURITY_AUDIT_REPORT.md for residual risks.

The public demo still needs durable storage, SMTP setup and full browser acceptance testing. No public release or stable tag is claimed. Build the source snapshot from the reviewed commit with git archive --format=zip --output=FinWise-v1.0.0-rc.zip HEAD. Store backups separately.

[GitHub Actions run 49618125485](https://github.com/AumJalodara/Finwise-ai/actions/runs/49618125485) passed on 8051b27. PostgreSQL 15 migration, schema comparison and the two-account smoke test succeeded in CI. The Python suite, clean npm installation, frontend tests and build also passed. The database was disposable.

## Render demo on 16 December 2026

Revision 6f4c4e2 deployed with free PostgreSQL and automatic service deployment after CI checks. The database expires after 30 days. Use sample data only.

[Frontend](https://finwise-aumjl.onrender.com/login) served the app over HTTPS. [API readiness](https://finwise-api-aumjl.onrender.com/ready) returned 200 with the frontend origin allowed. Two temporary users registered and logged in. The owner read a new expense and the other account was denied. Analytics succeeded for both. Insights and chat returned 200. Both temporary accounts were removed. This was an HTTP test. Full browser workflows remain pending.
