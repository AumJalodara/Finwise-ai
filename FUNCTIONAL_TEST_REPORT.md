# Functional coverage

The automated backend suite includes authentication, session security, password reset, transaction CRUD, import, recurring transactions, budgets, goals, categories, dashboard, notifications, profile and settings, reports, insights, chat and analytics. Frontend tests exercise component rendering and selected interactions with mocked data.

The separate smoke test creates two fresh accounts, logs in both, creates one expense and checks that only the owner can retrieve it. Analytics responds for both the populated and empty account. This ran against a migrated temporary SQLite database.

Still needed on staging are browser journeys, visual checks on mobile, delivered reset emails, exported file inspection, import round trips and concurrent session rotation under load.
