# FinWise AI release candidate inventory

The API router registers auth, users, categories, transactions, recurring transactions, budgets, goals, notifications, dashboard, reports, insights, chat and analytics. Password reset uses auth. Preferences use users. Import uses transactions. The route uniqueness test compares method and path pairs.

Module 16 was already present in the working tree. The financial analytics page consumes /api/v1/analytics, /forecast and /risks under the analytics prefix. Unlike chat and insights, analytics returns direct model data. The client accepts the direct response. InsightService delegates to FinancialInsightsService. Chat and projections use rules and historical data.

New work includes correcting category visibility, month boundaries and monthly budget selection. Open gates are listed in FINAL_RELEASE_REPORT.md.
