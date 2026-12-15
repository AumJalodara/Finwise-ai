# Public deployment acceptance

The public API was verified separately below. The local TestClient check bypasses actual DNS, TLS, reverse proxies and browsers.

Before launch, record both HTTPS URLs and the deployed commit. Verify readiness and direct navigation to a nested page. Register two disposable accounts. Import a sample file, confirm totals, edit an expense and compare reports and forecasts. Verify account isolation after switching users. Test a delivered password reset twice, sign out and reload. Restart the API and verify persistence. Record outcomes without personal data or tokens.

## Render demo on 16 December 2026

Revision 6f4c4e2 deployed with free PostgreSQL and automatic service deployment after CI checks. The database expires after 30 days. Use sample data only.

[Frontend](https://finwise-aumjl.onrender.com/login) served the app over HTTPS. [API readiness](https://finwise-api-aumjl.onrender.com/ready) returned 200 with the frontend origin allowed. Two temporary users registered and logged in. The owner read a new expense and the other account was denied. Analytics succeeded for both. Insights and chat returned 200. Both temporary accounts were removed. This was an HTTP test. Full browser workflows remain pending.
