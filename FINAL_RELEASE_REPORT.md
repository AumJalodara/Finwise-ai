# FinWise AI v1.0.0 release candidate

**NOT PRODUCTION READY**

The local suites passed 102 tests in total. The frontend built successfully. The separate two-account smoke test passed. See TEST_VERIFICATION_REPORT.md for reproduction and SECURITY_AUDIT_REPORT.md for residual risks.

Public launch requires hosting access, managed database configuration, SMTP setup and the checks in PRODUCTION_E2E_TEST_REPORT.md. No public release or stable tag is claimed. Build the source snapshot from the reviewed commit with git archive --format=zip --output=FinWise-v1.0.0-rc.zip HEAD. Store backups separately.

[GitHub Actions run 49618125485](https://github.com/AumJalodara/Finwise-ai/actions/runs/49618125485) passed on 8051b27. PostgreSQL 15 migration, schema comparison and the two-account smoke test succeeded in CI. The Python suite, clean npm installation, frontend tests and build also passed. The database was disposable.
