# Environment checks

Local production configuration passed the database readiness, disabled documentation, registration, login, transaction isolation and analytics checks. These used an in-process API and temporary SQLite database.

Pending checks include persistence across restarts, SMTP delivery, scheduled processing and backup restoration. See PRODUCTION_E2E_TEST_REPORT.md for the acceptance sequence.

## Render demo on 16 December 2026

Revision 6f4c4e2 deployed with free PostgreSQL and automatic service deployment after CI checks. The database expires after 30 days. Use sample data only.

[Frontend](https://finwise-aumjl.onrender.com/login) served the app over HTTPS. [API readiness](https://finwise-api-aumjl.onrender.com/ready) returned 200 with the frontend origin allowed. Two temporary users registered and logged in. The owner read a new expense and the other account was denied. Analytics succeeded for both. Insights and chat returned 200. Both temporary accounts were removed. This was an HTTP test. Full browser workflows remain pending.
