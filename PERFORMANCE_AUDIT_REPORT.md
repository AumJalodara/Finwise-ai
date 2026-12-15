# Performance review

Category analytics previously fetched all expense categories then issued three statements per category. One grouped outer join now computes the current month, previous month and historical average for visible categories. SMTP work runs in a thread with a socket timeout. Concurrent requests sharing a refresh token share a rotation promise.

Remaining work includes measuring budget queries per active budget, checking PostgreSQL query plans on representative records and measuring request latency under concurrent traffic. No throughput claim has been established.
