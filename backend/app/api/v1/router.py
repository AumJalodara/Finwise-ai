from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth, users, categories, transactions, recurring_transactions, budgets, goals, notifications, dashboard, reports, insights, chat, analytics
)

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(categories.router)
api_router.include_router(transactions.router)
api_router.include_router(recurring_transactions.router)
api_router.include_router(budgets.router)
api_router.include_router(goals.router)
api_router.include_router(notifications.router)
api_router.include_router(dashboard.router)
api_router.include_router(reports.router)
api_router.include_router(insights.router)
api_router.include_router(chat.router)
api_router.include_router(analytics.router)
