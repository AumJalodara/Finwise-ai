import abc
import re
import uuid
import logging
from datetime import date, datetime
from typing import List, Dict, Any, Optional
from uuid import UUID
from dateutil.relativedelta import relativedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract

from app.models.transaction import Transaction, PaymentMethod
from app.models.category import Category, CategoryType
from app.models.budget import Budget
from app.models.goal import Goal, GoalStatus
from app.services.financial_insights_service import FinancialInsightsService
from app.schemas.chat import FinancialChatRequest, FinancialChatResponse

logger = logging.getLogger("finwise.financial_chat_service")

DEFAULT_SUGGESTED_QUESTIONS = [
    "How much did I spend this month?",
    "What is my biggest expense category?",
    "How much money did I save?",
    "Am I exceeding any budgets?",
    "How are my financial goals progressing?"
]

FINANCIAL_ADVICE_DISCLAIMER = "\n\n*Note: These insights are for informational purposes and are not professional financial advice.*"


class FinancialChatProvider(abc.ABC):
    """
    Abstract provider for Financial Chat Assistant.
    Supports native rule-based operation offline, with an extensible path
    for optional future LLM provider implementations (OpenAI, Gemini, LocalLLM).
    """

    @abc.abstractmethod
    async def process_chat(self, user_id: UUID, message: str) -> FinancialChatResponse:
        pass


class RuleBasedFinancialChatProvider(FinancialChatProvider):
    """
    Deterministic Rule-Based Financial Chat Provider.
    Operates 100% offline using user-isolated database queries and pattern matching.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    def normalize_question(self, text: str) -> str:
        """Clean and normalize user question."""
        text = text.lower().strip()
        text = re.sub(r'[^\w\s]', ' ', text)  # remove punctuation
        text = re.sub(r'\s+', ' ', text)  # collapse whitespace
        return text

    def detect_intent(self, q: str) -> str:
        """Match normalized question against financial intents."""
        if any(k in q for k in ["how much did i spend", "total expense", "total expenses", "my spending", "expenses this month", "monthly expense", "outflow"]):
            return "EXPENSE_SUMMARY"
        elif any(k in q for k in ["how much did i earn", "total income", "income this month", "my salary", "my earnings", "earnings"]):
            return "INCOME_SUMMARY"
        elif any(k in q for k in ["how much did i save", "savings this month", "net savings", "my savings", "saved this month"]):
            return "SAVINGS"
        elif any(k in q for k in ["biggest expense", "highest spending", "highest category", "where did i spend the most", "top category", "most money spent"]):
            return "TOP_CATEGORY"
        elif any(k in q for k in ["budget status", "am i over budget", "budget warning", "which budget is close", "my budgets", "budget limit"]):
            return "BUDGET_STATUS"
        elif any(k in q for k in ["how are my goals", "goal progress", "closest goal", "savings goal", "my goals", "goal status"]):
            return "GOAL_PROGRESS"
        elif any(k in q for k in ["recent transactions", "latest expenses", "last transactions", "recent spending", "history"]):
            return "RECENT_TRANSACTIONS"
        elif any(k in q for k in ["compared to last month", "spending trend", "did my expenses increase", "previous month", "trend"]):
            return "SPENDING_COMPARISON"
        elif any(k in q for k in ["what should i improve", "financial advice", "how can i save more", "help me manage money", "recommendation", "financial tips"]):
            return "FINANCIAL_ADVICE"
        
        # Secondary keyword fallbacks
        if "spend" in q or "expense" in q:
            return "EXPENSE_SUMMARY"
        if "income" in q or "earn" in q:
            return "INCOME_SUMMARY"
        if "save" in q or "savings" in q:
            return "SAVINGS"
        if "budget" in q:
            return "BUDGET_STATUS"
        if "goal" in q:
            return "GOAL_PROGRESS"

        return "UNSUPPORTED"

    async def process_chat(self, user_id: UUID, message: str) -> FinancialChatResponse:
        norm_q = self.normalize_question(message)
        intent = self.detect_intent(norm_q)

        today = date.today()
        curr_month = today.month
        curr_year = today.year

        if intent == "EXPENSE_SUMMARY":
            return await self._handle_expense_summary(user_id, curr_month, curr_year, message)
        elif intent == "INCOME_SUMMARY":
            return await self._handle_income_summary(user_id, curr_month, curr_year, message)
        elif intent == "SAVINGS":
            return await self._handle_savings(user_id, curr_month, curr_year, message)
        elif intent == "TOP_CATEGORY":
            return await self._handle_top_category(user_id, curr_month, curr_year, message)
        elif intent == "BUDGET_STATUS":
            return await self._handle_budget_status(user_id, curr_month, curr_year, message)
        elif intent == "GOAL_PROGRESS":
            return await self._handle_goal_progress(user_id, message)
        elif intent == "RECENT_TRANSACTIONS":
            return await self._handle_recent_transactions(user_id, message)
        elif intent == "SPENDING_COMPARISON":
            return await self._handle_spending_comparison(user_id, curr_month, curr_year, message)
        elif intent == "FINANCIAL_ADVICE":
            return await self._handle_financial_advice(user_id, message)
        else:
            return FinancialChatResponse(
                message=message,
                intent="UNSUPPORTED",
                answer="I can help you with your spending, income, savings, budgets, goals, recent transactions, and financial insights. Try asking: 'How much did I spend this month?'",
                data=None,
                suggested_questions=DEFAULT_SUGGESTED_QUESTIONS,
            )

    async def _handle_expense_summary(self, user_id: UUID, month: int, year: int, raw_msg: str) -> FinancialChatResponse:
        stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            extract('month', Transaction.date) == month,
            extract('year', Transaction.date) == year,
        )
        res = await self.db.execute(stmt)
        total_exp = float(res.scalar() or 0)

        month_name = date(year, month, 1).strftime("%B %Y")
        if total_exp > 0:
            ans = f"You have spent a total of ₹{total_exp:,.2f} in {month_name}."
        else:
            ans = f"You have no expenses recorded for {month_name}."

        return FinancialChatResponse(
            message=raw_msg,
            intent="EXPENSE_SUMMARY",
            answer=ans,
            data={"total_expense": total_exp, "period": month_name},
            suggested_questions=[
                "What is my biggest expense category?",
                "How much did I save this month?",
                "Am I exceeding any budgets?",
            ],
        )

    async def _handle_income_summary(self, user_id: UUID, month: int, year: int, raw_msg: str) -> FinancialChatResponse:
        stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.INCOME,
            extract('month', Transaction.date) == month,
            extract('year', Transaction.date) == year,
        )
        res = await self.db.execute(stmt)
        total_inc = float(res.scalar() or 0)

        month_name = date(year, month, 1).strftime("%B %Y")
        if total_inc > 0:
            ans = f"Your total income for {month_name} is ₹{total_inc:,.2f}."
        else:
            ans = f"You have no income recorded for {month_name}."

        return FinancialChatResponse(
            message=raw_msg,
            intent="INCOME_SUMMARY",
            answer=ans,
            data={"total_income": total_inc, "period": month_name},
            suggested_questions=[
                "How much did I save this month?",
                "How much did I spend this month?",
                "What should I improve financially?",
            ],
        )

    async def _handle_savings(self, user_id: UUID, month: int, year: int, raw_msg: str) -> FinancialChatResponse:
        inc_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.INCOME,
            extract('month', Transaction.date) == month,
            extract('year', Transaction.date) == year,
        )
        exp_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            extract('month', Transaction.date) == month,
            extract('year', Transaction.date) == year,
        )
        r_inc = await self.db.execute(inc_stmt)
        r_exp = await self.db.execute(exp_stmt)
        tot_inc = float(r_inc.scalar() or 0)
        tot_exp = float(r_exp.scalar() or 0)
        net_savings = tot_inc - tot_exp

        month_name = date(year, month, 1).strftime("%B %Y")

        if tot_inc > 0:
            savings_rate = (net_savings / tot_inc) * 100
            if net_savings >= 0:
                ans = f"In {month_name}, you earned ₹{tot_inc:,.2f} and spent ₹{tot_exp:,.2f}, giving you net savings of ₹{net_savings:,.2f} (Savings Rate: {savings_rate:.1f}%)."
            else:
                ans = f"In {month_name}, your expenses (₹{tot_exp:,.2f}) exceeded income (₹{tot_inc:,.2f}) by ₹{abs(net_savings):,.2f}."
        elif tot_exp > 0:
            savings_rate = 0.0
            ans = f"You have ₹{tot_exp:,.2f} in expenses with ₹0 income recorded for {month_name}."
        else:
            savings_rate = 0.0
            ans = f"No income or expense transactions recorded for {month_name}."

        return FinancialChatResponse(
            message=raw_msg,
            intent="SAVINGS",
            answer=ans,
            data={
                "total_income": tot_inc,
                "total_expense": tot_exp,
                "net_savings": net_savings,
                "savings_rate": savings_rate,
                "period": month_name,
            },
            suggested_questions=[
                "How can I save more money?",
                "Am I exceeding any budgets?",
                "Which goal is closest to completion?",
            ],
        )

    async def _handle_top_category(self, user_id: UUID, month: int, year: int, raw_msg: str) -> FinancialChatResponse:
        tot_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            extract('month', Transaction.date) == month,
            extract('year', Transaction.date) == year,
        )
        res_tot = await self.db.execute(tot_stmt)
        total_exp = float(res_tot.scalar() or 0)

        if total_exp <= 0:
            return FinancialChatResponse(
                message=raw_msg,
                intent="TOP_CATEGORY",
                answer="No expense transactions recorded for this month.",
                data={"top_category": None, "amount": 0, "percentage": 0},
                suggested_questions=DEFAULT_SUGGESTED_QUESTIONS,
            )

        cat_stmt = (
            select(Category.name, func.sum(Transaction.amount))
            .join(Category, Transaction.category_id == Category.id)
            .where(
                Transaction.user_id == user_id,
                Transaction.type == CategoryType.EXPENSE,
                extract('month', Transaction.date) == month,
                extract('year', Transaction.date) == year,
            )
            .group_by(Category.name)
            .order_by(func.sum(Transaction.amount).desc())
            .limit(1)
        )
        res_cat = await self.db.execute(cat_stmt)
        top_row = res_cat.first()

        if top_row:
            cat_name, cat_amt = top_row[0], float(top_row[1])
            pct = (cat_amt / total_exp) * 100
            ans = f"Your highest spending category this month is '{cat_name}', accounting for ₹{cat_amt:,.2f} ({pct:.1f}% of total expenses)."
        else:
            cat_name, cat_amt, pct = "Uncategorized", total_exp, 100.0
            ans = f"Your highest spending category is Uncategorized expenses totaling ₹{cat_amt:,.2f}."

        return FinancialChatResponse(
            message=raw_msg,
            intent="TOP_CATEGORY",
            answer=ans,
            data={"category": cat_name, "amount": cat_amt, "percentage": pct},
            suggested_questions=[
                "Am I exceeding any budgets?",
                "How much did I spend this month?",
                "What should I improve financially?",
            ],
        )

    async def _handle_budget_status(self, user_id: UUID, month: int, year: int, raw_msg: str) -> FinancialChatResponse:
        b_stmt = select(Budget).where(
            Budget.user_id == user_id,
            Budget.month == month,
            Budget.year == year,
        )
        res_b = await self.db.execute(b_stmt)
        budgets = res_b.scalars().all()

        if not budgets:
            return FinancialChatResponse(
                message=raw_msg,
                intent="BUDGET_STATUS",
                answer="You have no active budget targets set for this month.",
                data={"budgets": []},
                suggested_questions=DEFAULT_SUGGESTED_QUESTIONS,
            )

        budget_details = []
        warnings = []

        for b in budgets:
            limit = float(b.amount_limit)
            if limit <= 0:
                continue

            if b.category_id:
                exp_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                    Transaction.user_id == user_id,
                    Transaction.category_id == b.category_id,
                    Transaction.type == CategoryType.EXPENSE,
                    extract('month', Transaction.date) == month,
                    extract('year', Transaction.date) == year,
                )
                cat = b.category.name if b.category else "Category"
            else:
                exp_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                    Transaction.user_id == user_id,
                    Transaction.type == CategoryType.EXPENSE,
                    extract('month', Transaction.date) == month,
                    extract('year', Transaction.date) == year,
                )
                cat = "Overall Budget"

            res_exp = await self.db.execute(exp_stmt)
            spent = float(res_exp.scalar() or 0)
            pct = (spent / limit) * 100

            status = "OK"
            if spent >= limit:
                status = "EXCEEDED"
                warnings.append(f"🔴 {cat} (Exceeded by ₹{spent - limit:,.2f})")
            elif pct >= 80:
                status = "WARNING"
                warnings.append(f"🟡 {cat} ({pct:.0f}% used)")

            budget_details.append({
                "category": cat,
                "limit": limit,
                "spent": spent,
                "percentage_used": pct,
                "status": status,
            })

        if warnings:
            ans = f"Budget Alert: {', '.join(warnings)}. Total active budgets: {len(budget_details)}."
        else:
            ans = f"Great news! All your {len(budget_details)} active budgets are well within limits."

        return FinancialChatResponse(
            message=raw_msg,
            intent="BUDGET_STATUS",
            answer=ans,
            data={"budgets": budget_details},
            suggested_questions=[
                "What is my biggest expense category?",
                "How much did I save this month?",
                "What should I improve financially?",
            ],
        )

    async def _handle_goal_progress(self, user_id: UUID, raw_msg: str) -> FinancialChatResponse:
        g_stmt = select(Goal).where(Goal.user_id == user_id)
        res_g = await self.db.execute(g_stmt)
        goals = res_g.scalars().all()

        if not goals:
            return FinancialChatResponse(
                message=raw_msg,
                intent="GOAL_PROGRESS",
                answer="You have not created any financial goals yet.",
                data={"goals": []},
                suggested_questions=DEFAULT_SUGGESTED_QUESTIONS,
            )

        goal_list = []
        for g in goals:
            target = float(g.target_amount)
            current = float(g.current_amount)
            pct = (current / target * 100) if target > 0 else 0.0
            goal_list.append({
                "title": g.title,
                "target_amount": target,
                "current_amount": current,
                "remaining": max(0.0, target - current),
                "completion_percentage": pct,
                "status": g.status.value if hasattr(g.status, 'value') else str(g.status),
            })

        goal_list.sort(key=lambda x: x["completion_percentage"], reverse=True)
        top_g = goal_list[0]

        if top_g["completion_percentage"] >= 100:
            ans = f"Your goal '{top_g['title']}' is 100% completed! You have tracked {len(goal_list)} financial goal(s)."
        else:
            ans = f"Your closest goal is '{top_g['title']}' at {top_g['completion_percentage']:.0f}% progress (₹{top_g['current_amount']:,.0f} of ₹{top_g['target_amount']:,.0f}). Remaining: ₹{top_g['remaining']:,.0f}."

        return FinancialChatResponse(
            message=raw_msg,
            intent="GOAL_PROGRESS",
            answer=ans,
            data={"top_goal": top_g, "goals": goal_list},
            suggested_questions=[
                "How much did I save this month?",
                "What should I improve financially?",
                "Show my recent transactions",
            ],
        )

    async def _handle_recent_transactions(self, user_id: UUID, raw_msg: str) -> FinancialChatResponse:
        # Enforce maximum 10 transactions cutoff
        tx_stmt = (
            select(Transaction)
            .where(Transaction.user_id == user_id)
            .order_by(Transaction.date.desc(), Transaction.created_at.desc())
            .limit(10)
        )
        res_tx = await self.db.execute(tx_stmt)
        txs = res_tx.scalars().all()

        if not txs:
            return FinancialChatResponse(
                message=raw_msg,
                intent="RECENT_TRANSACTIONS",
                answer="You have no transactions logged yet.",
                data={"transactions": []},
                suggested_questions=DEFAULT_SUGGESTED_QUESTIONS,
            )

        tx_data = []
        for t in txs:
            tx_data.append({
                "date": str(t.date),
                "merchant": t.merchant or (t.category.name if t.category else "Transaction"),
                "amount": float(t.amount),
                "type": t.type.value if hasattr(t.type, 'value') else str(t.type),
                "payment_method": t.payment_method.value if hasattr(t.payment_method, 'value') else str(t.payment_method),
            })

        latest = tx_data[0]
        ans = f"Here are your latest {len(tx_data)} transactions. Most recent: ₹{latest['amount']:,.2f} for '{latest['merchant']}' on {latest['date']}."

        return FinancialChatResponse(
            message=raw_msg,
            intent="RECENT_TRANSACTIONS",
            answer=ans,
            data={"count": len(tx_data), "transactions": tx_data},
            suggested_questions=[
                "How much did I spend this month?",
                "What is my biggest expense category?",
                "Am I exceeding any budgets?",
            ],
        )

    async def _handle_spending_comparison(self, user_id: UUID, curr_m: int, curr_y: int, raw_msg: str) -> FinancialChatResponse:
        curr_exp_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            extract('month', Transaction.date) == curr_m,
            extract('year', Transaction.date) == curr_y,
        )
        res_curr = await self.db.execute(curr_exp_stmt)
        curr_exp = float(res_curr.scalar() or 0)

        prev_date = date(curr_y, curr_m, 1) - relativedelta(months=1)
        prev_m, prev_y = prev_date.month, prev_date.year

        prev_exp_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            extract('month', Transaction.date) == prev_m,
            extract('year', Transaction.date) == prev_y,
        )
        res_prev = await self.db.execute(prev_exp_stmt)
        prev_exp = float(res_prev.scalar() or 0)

        if prev_exp > 0:
            diff = curr_exp - prev_exp
            pct = (diff / prev_exp) * 100
            if pct > 0:
                ans = f"Your current month spending (₹{curr_exp:,.2f}) has increased by {pct:.1f}% (₹{diff:,.2f}) compared to last month (₹{prev_exp:,.2f})."
            elif pct < 0:
                ans = f"Your current month spending (₹{curr_exp:,.2f}) has decreased by {abs(pct):.1f}% (₹{abs(diff):,.2f}) compared to last month (₹{prev_exp:,.2f})."
            else:
                ans = f"Your current month spending (₹{curr_exp:,.2f}) is identical to last month's spending."
        else:
            diff = curr_exp
            pct = 0.0
            ans = f"Current month spending is ₹{curr_exp:,.2f} (no expenses recorded in the previous month)."

        return FinancialChatResponse(
            message=raw_msg,
            intent="SPENDING_COMPARISON",
            answer=ans,
            data={"current_month_expense": curr_exp, "previous_month_expense": prev_exp, "percentage_change": pct},
            suggested_questions=[
                "What is my biggest expense category?",
                "What should I improve financially?",
                "Am I exceeding any budgets?",
            ],
        )

    async def _handle_financial_advice(self, user_id: UUID, raw_msg: str) -> FinancialChatResponse:
        insights_svc = FinancialInsightsService(self.db)
        insights_res = await insights_svc.get_insights(user_id)

        if not insights_res.insights:
            ans = "Based on your financial activity, keep logging your daily transactions and set monthly budgets to unlock tailored recommendations." + FINANCIAL_ADVICE_DISCLAIMER
            return FinancialChatResponse(
                message=raw_msg,
                intent="FINANCIAL_ADVICE",
                answer=ans,
                data={"top_insight": None},
                suggested_questions=DEFAULT_SUGGESTED_QUESTIONS,
            )

        top_item = insights_res.insights[0]
        rec_action = top_item.actionable or "Audit high-spending categories and stick to your monthly budget target."
        ans = f"Top Recommendation ({top_item.title}): {top_item.message} Suggested Action: {rec_action}" + FINANCIAL_ADVICE_DISCLAIMER

        return FinancialChatResponse(
            message=raw_msg,
            intent="FINANCIAL_ADVICE",
            answer=ans,
            data={"top_insight": top_item.model_dump()},
            suggested_questions=[
                "Am I exceeding any budgets?",
                "How much did I save this month?",
                "What is my biggest expense category?",
            ],
        )


class FinancialChatService:
    """
    High-level service for handling user chat queries.
    Utilizes RuleBasedFinancialChatProvider by default.
    """

    def __init__(self, db: AsyncSession, provider: Optional[FinancialChatProvider] = None):
        self.db = db
        self.provider = provider or RuleBasedFinancialChatProvider(db)

    async def answer_chat(self, user_id: UUID, request: FinancialChatRequest) -> FinancialChatResponse:
        return await self.provider.process_chat(user_id, request.message)
