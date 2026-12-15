import calendar
import logging
from datetime import date, datetime
from typing import List, Dict, Any, Optional
from uuid import UUID
from dateutil.relativedelta import relativedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract, case, and_, or_

from app.models.transaction import Transaction
from app.models.category import Category, CategoryType
from app.models.budget import Budget
from app.models.goal import Goal, GoalStatus, GoalContribution
from app.schemas.analytics import (
    MonthlyFinancialTrend,
    ExpenseForecast,
    CategoryAnalytics,
    CashFlowAnalytics,
    SavingsAnalytics,
    GoalProjection,
    FinancialRiskIndicator,
    FinancialAnalyticsResponse,
)

logger = logging.getLogger("finwise.financial_analytics_service")


class FinancialAnalyticsService:
    """
    Advanced Financial Analytics & Predictive Intelligence Service.
    Runs 100% offline using deterministic statistical algorithms,
    isolated strictly by the authenticated user's ID.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_complete_analytics(self, user_id: UUID, months: int = 6) -> FinancialAnalyticsResponse:
        """
        Calculates and aggregates complete financial analytics for the specified user.
        """
        trends = await self.get_monthly_trends(user_id, months=months)
        forecast = await self.get_expense_forecast(user_id)
        category_analytics = await self.get_category_analytics(user_id)
        cash_flow = await self.get_cash_flow_analytics(user_id)
        savings = await self.get_savings_analytics(user_id, trends=trends)
        goal_projections = await self.get_goal_projections(user_id)
        risks = await self.get_risk_indicators(
            user_id,
            cash_flow=cash_flow,
            trends=trends,
            category_analytics=category_analytics,
            goal_projections=goal_projections,
        )

        # Check total user transactions for data sufficiency
        count_stmt = select(func.count()).where(Transaction.user_id == user_id)
        res_count = await self.db.execute(count_stmt)
        tx_count = res_count.scalar() or 0

        return FinancialAnalyticsResponse(
            trends=trends,
            forecast=forecast,
            category_analytics=category_analytics,
            cash_flow=cash_flow,
            savings=savings,
            goal_projections=goal_projections,
            risks=risks,
            has_sufficient_data=tx_count >= 3,
        )

    async def get_monthly_trends(self, user_id: UUID, months: int = 6) -> List[MonthlyFinancialTrend]:
        """
        Calculates monthly income, expenses, savings, and savings rate for the past N months.
        Missing months are zero-filled in chronological order.
        """
        today = date.today()
        # Build month list in chronological order
        target_months: List[date] = []
        for i in range(months - 1, -1, -1):
            m_date = today - relativedelta(months=i)
            target_months.append(date(m_date.year, m_date.month, 1))

        start_date = target_months[0]

        # Query aggregated transactions
        stmt = (
            select(
                extract('year', Transaction.date).label('y'),
                extract('month', Transaction.date).label('m'),
                Transaction.type,
                func.sum(Transaction.amount).label('total_amount'),
            )
            .where(
                Transaction.user_id == user_id,
                Transaction.date >= start_date,
            )
            .group_by('y', 'm', Transaction.type)
        )
        res = await self.db.execute(stmt)

        monthly_data: Dict[str, Dict[str, float]] = {}
        for row in res.all():
            m_str = f"{int(row.y):04d}-{int(row.m):02d}"
            if m_str not in monthly_data:
                monthly_data[m_str] = {"income": 0.0, "expenses": 0.0}
            t_type = row.type.value if hasattr(row.type, 'value') else str(row.type)
            if t_type == CategoryType.INCOME.value or t_type == "income":
                monthly_data[m_str]["income"] += float(row.total_amount)
            else:
                monthly_data[m_str]["expenses"] += float(row.total_amount)

        trends: List[MonthlyFinancialTrend] = []
        for d in target_months:
            m_str = d.strftime("%Y-%m")
            data = monthly_data.get(m_str, {"income": 0.0, "expenses": 0.0})
            inc = round(data["income"], 2)
            exp = round(data["expenses"], 2)
            sav = round(inc - exp, 2)
            if inc > 0:
                sav_rate = round((sav / inc) * 100.0, 2)
            else:
                sav_rate = 0.0 if sav >= 0 else -100.0

            trends.append(
                MonthlyFinancialTrend(
                    month=m_str,
                    income=inc,
                    expenses=exp,
                    savings=sav,
                    savings_rate=sav_rate,
                )
            )

        return trends

    async def get_expense_forecast(self, user_id: UUID) -> ExpenseForecast:
        """
        Forecasts next month expenses using Weighted Moving Average (50%, 30%, 20%).
        """
        today = date.today()
        # Query monthly expense totals for up to the last 12 historical months
        stmt = (
            select(
                extract('year', Transaction.date).label('y'),
                extract('month', Transaction.date).label('m'),
                func.sum(Transaction.amount).label('total_expenses'),
            )
            .where(
                Transaction.user_id == user_id,
                Transaction.type == CategoryType.EXPENSE,
            )
            .where(Transaction.date < today.replace(day=1) + relativedelta(months=1))
            .group_by('y', 'm')
            .order_by(extract('year', Transaction.date).desc(), extract('month', Transaction.date).desc())
            .limit(12)
        )
        res = await self.db.execute(stmt)
        rows = res.all()

        monthly_expenses = [float(row.total_expenses) for row in rows]
        hist_count = len(monthly_expenses)

        method = "Weighted Moving Average (50%, 30%, 20%)"
        disclaimer = "Estimated using a weighted moving average of your recent monthly expenses. This is an estimate, not a guarantee."

        if hist_count == 0:
            return ExpenseForecast(
                predicted_expenses=0.0,
                historical_average=0.0,
                forecast_method=method,
                confidence_level="low",
                historical_months_used=0,
                disclaimer=disclaimer,
            )

        hist_avg = round(sum(monthly_expenses) / hist_count, 2)

        if hist_count == 1:
            predicted = round(monthly_expenses[0], 2)
            confidence = "low"
        elif hist_count == 2:
            # Re-normalize 50% and 30% weights across 2 months
            predicted = round((monthly_expenses[0] * 0.5 + monthly_expenses[1] * 0.3) / 0.8, 2)
            confidence = "medium"
        else:
            predicted = round(
                monthly_expenses[0] * 0.5 + monthly_expenses[1] * 0.3 + monthly_expenses[2] * 0.2, 2
            )
            confidence = "high" if hist_count >= 4 else "medium"

        return ExpenseForecast(
            predicted_expenses=predicted,
            historical_average=hist_avg,
            forecast_method=method,
            confidence_level=confidence,
            historical_months_used=hist_count,
            disclaimer=disclaimer,
        )

    async def get_category_analytics(self, user_id: UUID) -> List[CategoryAnalytics]:
        """
        Analyzes category spending for current month vs previous month and historical averages.
        """
        today = date.today()
        curr_first = date(today.year, today.month, 1)
        prev_month_date = curr_first - relativedelta(months=1)
        prev_first = date(prev_month_date.year, prev_month_date.month, 1)

        # Aggregate once. Scope both sides of the join to the authenticated user.
        month_key = extract("year", Transaction.date) * 100 + extract("month", Transaction.date)
        stmt = (
            select(
                Category,
                func.sum(case((Transaction.date >= curr_first, Transaction.amount), else_=0)),
                func.sum(case((and_(Transaction.date >= prev_first, Transaction.date < curr_first),
                               Transaction.amount), else_=0)),
                func.sum(Transaction.amount),
                func.count(func.distinct(month_key)),
            )
            .outerjoin(Transaction, and_(
                Transaction.category_id == Category.id,
                Transaction.user_id == user_id,
                Transaction.type == CategoryType.EXPENSE,
                Transaction.date < curr_first + relativedelta(months=1),
            ))
            .where(
                Category.type == CategoryType.EXPENSE,
                or_(Category.user_id == user_id,
                    and_(Category.user_id.is_(None), Category.is_system.is_(True))),
            )
            .group_by(Category.id)
        )
        category_analytics: List[CategoryAnalytics] = []
        for cat, current, previous, total, months in await self.db.execute(stmt):
            curr_spent = float(current or 0)
            prev_spent = float(previous or 0)
            avg_spent = round(float(total or 0) / max(1, months), 2)

            if prev_spent > 0:
                pct_change = round(((curr_spent - prev_spent) / prev_spent) * 100.0, 2)
            else:
                pct_change = 100.0 if curr_spent > 0 else 0.0

            if pct_change > 5.0:
                trend = "increasing"
            elif pct_change < -5.0:
                trend = "decreasing"
            else:
                trend = "stable"

            category_analytics.append(
                CategoryAnalytics(
                    category_id=cat.id,
                    category_name=cat.name,
                    category_type=CategoryType.EXPENSE,
                    current_spending=round(curr_spent, 2),
                    previous_spending=round(prev_spent, 2),
                    percentage_change=pct_change,
                    average_monthly_spending=avg_spent,
                    trend=trend,
                )
            )

        # Sort by current spending descending
        category_analytics.sort(key=lambda x: x.current_spending, reverse=True)
        return category_analytics

    async def get_cash_flow_analytics(self, user_id: UUID) -> CashFlowAnalytics:
        """
        Analyzes cash flow for current month vs previous month and stability indicator.
        """
        today = date.today()
        curr_first = date(today.year, today.month, 1)
        prev_month_date = curr_first - relativedelta(months=1)
        prev_first = date(prev_month_date.year, prev_month_date.month, 1)

        # Current month income & expenses
        curr_inc_stmt = select(func.sum(Transaction.amount)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.INCOME,
            Transaction.date >= curr_first,
            Transaction.date < curr_first + relativedelta(months=1),
        )
        curr_inc = float((await self.db.execute(curr_inc_stmt)).scalar() or 0.0)

        curr_exp_stmt = select(func.sum(Transaction.amount)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            Transaction.date >= curr_first,
            Transaction.date < curr_first + relativedelta(months=1),
        )
        curr_exp = float((await self.db.execute(curr_exp_stmt)).scalar() or 0.0)

        # Previous month income & expenses
        prev_inc_stmt = select(func.sum(Transaction.amount)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.INCOME,
            Transaction.date >= prev_first,
            Transaction.date < curr_first,
        )
        prev_inc = float((await self.db.execute(prev_inc_stmt)).scalar() or 0.0)

        prev_exp_stmt = select(func.sum(Transaction.amount)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            Transaction.date >= prev_first,
            Transaction.date < curr_first,
        )
        prev_exp = float((await self.db.execute(prev_exp_stmt)).scalar() or 0.0)

        curr_cf = round(curr_inc - curr_exp, 2)
        prev_cf = round(prev_inc - prev_exp, 2)

        if curr_cf > prev_cf + 1.0:
            trend = "improving"
        elif curr_cf < prev_cf - 1.0:
            trend = "declining"
        else:
            trend = "stable"

        if curr_cf > 0:
            stability = "positive"
        elif curr_cf < 0:
            stability = "negative"
        else:
            stability = "neutral"

        return CashFlowAnalytics(
            current_month_cash_flow=curr_cf,
            previous_month_cash_flow=prev_cf,
            cash_flow_trend=trend,
            financial_stability_indicator=stability,
        )

    async def get_savings_analytics(
        self, user_id: UUID, trends: Optional[List[MonthlyFinancialTrend]] = None
    ) -> SavingsAnalytics:
        """
        Analyzes historical savings metrics and savings trend.
        """
        if trends is None:
            trends = await self.get_monthly_trends(user_id, months=6)

        if not trends:
            return SavingsAnalytics(
                average_savings=0.0,
                best_savings_month=None,
                worst_savings_month=None,
                savings_trend="stable",
            )

        savings_list = [t.savings for t in trends]
        avg_sav = round(sum(savings_list) / len(savings_list), 2)

        best_t = max(trends, key=lambda t: t.savings)
        worst_t = min(trends, key=lambda t: t.savings)

        # Compare last month savings with previous month savings
        if len(trends) >= 2:
            curr_sav = trends[-1].savings
            prev_sav = trends[-2].savings
            if curr_sav > prev_sav + 1.0:
                trend = "improving"
            elif curr_sav < prev_sav - 1.0:
                trend = "declining"
            else:
                trend = "stable"
        else:
            trend = "stable"

        return SavingsAnalytics(
            average_savings=avg_sav,
            best_savings_month=best_t.month,
            worst_savings_month=worst_t.month,
            savings_trend=trend,
        )

    async def get_goal_projections(self, user_id: UUID) -> List[GoalProjection]:
        """
        Calculates completion projections for active financial goals.
        """
        stmt = select(Goal).where(Goal.user_id == user_id)
        res = await self.db.execute(stmt)
        goals = res.scalars().all()

        projections: List[GoalProjection] = []
        today = date.today()

        for g in goals:
            curr_amt = float(g.current_amount or 0.0)
            target_amt = float(g.target_amount or 0.0)
            rem_amt = max(0.0, round(target_amt - curr_amt, 2))

            # Query contributions for this goal
            contrib_stmt = select(GoalContribution).where(GoalContribution.goal_id == g.id)
            res_contrib = await self.db.execute(contrib_stmt)
            contribs = res_contrib.scalars().all()

            total_contrib = sum(float(c.amount) for c in contribs)

            # Determine months elapsed since goal creation or first contribution
            created_date = g.created_at.date() if hasattr(g, 'created_at') and g.created_at else today
            months_elapsed = max(1, (today.year - created_date.year) * 12 + (today.month - created_date.month) + 1)

            avg_monthly_contrib = round(total_contrib / months_elapsed, 2) if total_contrib > 0 else 0.0

            if curr_amt >= target_amt:
                est_months = 0.0
                status = "completed"
            elif avg_monthly_contrib > 0:
                est_months = round(rem_amt / avg_monthly_contrib, 1)
                status = "on_track"
            else:
                est_months = None
                status = "insufficient_history" if not contribs else "stagnant"

            projections.append(
                GoalProjection(
                    goal_id=g.id,
                    goal_name=getattr(g, 'title', getattr(g, 'name', 'Goal')),
                    current_amount=curr_amt,
                    target_amount=target_amt,
                    remaining_amount=rem_amt,
                    average_monthly_contribution=avg_monthly_contrib,
                    estimated_months_remaining=est_months,
                    projection_status=status,
                )
            )

        return projections

    async def get_risk_indicators(
        self,
        user_id: UUID,
        cash_flow: Optional[CashFlowAnalytics] = None,
        trends: Optional[List[MonthlyFinancialTrend]] = None,
        category_analytics: Optional[List[CategoryAnalytics]] = None,
        goal_projections: Optional[List[GoalProjection]] = None,
    ) -> List[FinancialRiskIndicator]:
        """
        Evaluates deterministic financial risk indicators.
        """
        if cash_flow is None:
            cash_flow = await self.get_cash_flow_analytics(user_id)
        if trends is None:
            trends = await self.get_monthly_trends(user_id, months=6)
        if goal_projections is None:
            goal_projections = await self.get_goal_projections(user_id)

        risks: List[FinancialRiskIndicator] = []

        # A. High Expense Growth (>25% increase compared to previous month)
        if len(trends) >= 2:
            curr_exp = trends[-1].expenses
            prev_exp = trends[-2].expenses
            if prev_exp > 0 and ((curr_exp - prev_exp) / prev_exp) > 0.25:
                pct_inc = round(((curr_exp - prev_exp) / prev_exp) * 100.0, 1)
                risks.append(
                    FinancialRiskIndicator(
                        risk_type="high_expense_growth",
                        title="High Expense Growth",
                        description=f"Your monthly expenses increased by {pct_inc}% compared to last month.",
                        severity="warning",
                        suggested_action="Review your recent transactions to identify non-essential spending spikes.",
                    )
                )

        # B. Negative Cash Flow (Expenses > Income)
        if len(trends) >= 1:
            curr_inc = trends[-1].income
            curr_exp = trends[-1].expenses
            if curr_exp > curr_inc and curr_exp > 0:
                deficit = round(curr_exp - curr_inc, 2)
                risks.append(
                    FinancialRiskIndicator(
                        risk_type="negative_cash_flow",
                        title="Negative Cash Flow",
                        description=f"Expenses exceed income by ₹{deficit:,.2f} this month.",
                        severity="critical",
                        suggested_action="Cut discretionary expenses immediately to avoid cash deficit.",
                    )
                )

        # C. Low Savings Rate (<10%)
        if len(trends) >= 1:
            curr_inc = trends[-1].income
            sav_rate = trends[-1].savings_rate
            if curr_inc > 0 and sav_rate < 10.0:
                risks.append(
                    FinancialRiskIndicator(
                        risk_type="low_savings_rate",
                        title="Low Savings Rate",
                        description=f"Your current savings rate is {sav_rate}%, which is below the recommended 10% benchmark.",
                        severity="warning",
                        suggested_action="Automate savings contributions at the beginning of each month.",
                    )
                )

        # D. Budget Pressure (>= 80% warning, >= 100% critical)
        today = date.today()
        curr_first = date(today.year, today.month, 1)
        budget_stmt = select(Budget).where(Budget.user_id == user_id, Budget.month == today.month, Budget.year == today.year)
        res_budgets = await self.db.execute(budget_stmt)
        budgets = res_budgets.scalars().all()

        for b in budgets:
            # Query spending for budget's category in current month
            spent_stmt = select(func.sum(Transaction.amount)).where(
                Transaction.user_id == user_id,
                Transaction.type == CategoryType.EXPENSE,
                Transaction.date >= curr_first,
                Transaction.date < curr_first + relativedelta(months=1),
            )
            if b.category_id is not None:
                spent_stmt = spent_stmt.where(Transaction.category_id == b.category_id)
            spent_res = await self.db.execute(spent_stmt)
            spent = float(spent_res.scalar() or 0.0)
            limit = float(b.amount_limit)

            if limit > 0:
                util_pct = (spent / limit) * 100.0
                if util_pct >= 100.0:
                    risks.append(
                        FinancialRiskIndicator(
                            risk_type="budget_pressure",
                            title=f"Budget Exceeded",
                            description=f"Budget has been exceeded by {round(util_pct - 100.0, 1)}%.",
                            severity="critical",
                            suggested_action="Pause non-essential spending in this category for the remainder of the month.",
                        )
                    )
                elif util_pct >= b.alert_threshold:
                    risks.append(
                        FinancialRiskIndicator(
                            risk_type="budget_pressure",
                            title=f"Budget Pressure",
                            description=f"Budget is at {round(util_pct, 1)}% capacity.",
                            severity="warning",
                            suggested_action="Monitor upcoming purchases in this category carefully.",
                        )
                    )

        # E. Goal Stagnation (Active goal with no contributions or insufficient history)
        for g in goal_projections:
            if g.projection_status == "stagnant":
                risks.append(
                    FinancialRiskIndicator(
                        risk_type="goal_stagnation",
                        title=f"Goal Stagnant: {g.goal_name}",
                        description=f"No recent contributions have been made toward your goal '{g.goal_name}'.",
                        severity="warning",
                        suggested_action="Allocate a small monthly recurring contribution to maintain goal progress.",
                    )
                )

        return risks
