import abc
import calendar
import uuid
import logging
from datetime import date, datetime
from typing import List, Dict, Any, Optional
from uuid import UUID
from dateutil.relativedelta import relativedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract

from app.models.transaction import Transaction, RecurringTransaction, RecurringFrequency
from app.models.category import Category, CategoryType
from app.models.budget import Budget
from app.models.goal import Goal, GoalStatus
from app.schemas.insight import (
    InsightItem,
    InsightListResponse,
    InsightSummaryResponse,
    InsightType,
    InsightSeverity,
)

logger = logging.getLogger("finwise.financial_insights_service")


class FinancialAdvisorProvider(abc.ABC):
    """
    Abstract interface for financial intelligence providers.
    Allows rule-based engine for offline native operation,
    with an extensible path for future LLM integration.
    """

    @abc.abstractmethod
    async def generate_insights(self, user_id: UUID) -> InsightListResponse:
        pass


class RuleBasedFinancialAdvisor(FinancialAdvisorProvider):
    """
    Deterministic rule-based financial insights engine.
    Runs 100% offline without requiring paid external AI API keys.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_insights(self, user_id: UUID) -> InsightListResponse:
        today = date.today()
        curr_month = today.month
        curr_year = today.year

        # Cold start check: count user transactions
        count_stmt = select(func.count()).where(Transaction.user_id == user_id)
        res_count = await self.db.execute(count_stmt)
        total_tx_count = res_count.scalar() or 0

        if total_tx_count < 3:
            return InsightListResponse(
                insights=[],
                has_sufficient_data=False,
                guidance_message="Keep tracking your expenses to unlock personalized spending insights.",
                total_insights=0,
            )

        # Retrieve available historical months
        hist_months_stmt = (
            select(
                extract('year', Transaction.date).label('y'),
                extract('month', Transaction.date).label('m'),
            )
            .where(
                Transaction.user_id == user_id,
                Transaction.date < date(curr_year, curr_month, 1),
            )
            .group_by('y', 'm')
            .order_by(extract('year', Transaction.date).desc(), extract('month', Transaction.date).desc())
        )
        res_hist_months = await self.db.execute(hist_months_stmt)
        hist_months_list = res_hist_months.all()
        hist_months_count = len(hist_months_list)

        insights: List[InsightItem] = []

        await self._analyze_spending_trend(user_id, curr_month, curr_year, hist_months_count, insights)
        await self._analyze_top_spending_category(user_id, curr_month, curr_year, insights)
        await self._analyze_budget_health(user_id, curr_month, curr_year, today, insights)
        await self._analyze_savings(user_id, curr_month, curr_year, insights)
        await self._analyze_goal_progress(user_id, insights)
        await self._analyze_unusual_spending(user_id, curr_month, curr_year, hist_months_list, insights)
        await self._analyze_spending_forecast(user_id, curr_month, curr_year, hist_months_list, insights)
        await self._analyze_recurring_projections(user_id, today, insights)

        return InsightListResponse(
            insights=insights,
            has_sufficient_data=True,
            guidance_message=None,
            total_insights=len(insights),
        )

    async def _analyze_spending_trend(
        self, user_id: UUID, curr_month: int, curr_year: int, hist_months_count: int, insights: List[InsightItem]
    ) -> None:
        """A. Spending Trend Insight: Compare current month's expenses with previous month."""
        now_str = datetime.now().isoformat()
        curr_exp_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            extract('month', Transaction.date) == curr_month,
            extract('year', Transaction.date) == curr_year,
        )
        res_curr = await self.db.execute(curr_exp_stmt)
        curr_exp = float(res_curr.scalar() or 0)

        if hist_months_count < 1:
            if curr_exp > 0:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.CATEGORY_TREND,
                        severity=InsightSeverity.INFO,
                        title="Initial Monthly Spending",
                        message=f"Total expenses recorded for this month stand at ₹{curr_exp:,.2f}.",
                        metric=f"₹{curr_exp:,.0f}",
                        metric_label="Current Expenses",
                        amount=curr_exp,
                        actionable="Continue logging expenses to build a baseline for monthly comparisons.",
                        created_at=now_str,
                    )
                )
            return

        prev_date = date(curr_year, curr_month, 1) - relativedelta(months=1)
        prev_month = prev_date.month
        prev_year = prev_date.year

        prev_exp_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            extract('month', Transaction.date) == prev_month,
            extract('year', Transaction.date) == prev_year,
        )
        res_prev = await self.db.execute(prev_exp_stmt)
        prev_exp = float(res_prev.scalar() or 0)

        if prev_exp > 0:
            diff = curr_exp - prev_exp
            pct_change = (diff / prev_exp) * 100

            if pct_change >= 15.0:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.CATEGORY_TREND,
                        severity=InsightSeverity.WARNING,
                        title="Monthly Spending Increased",
                        message=f"Your overall spending increased by {pct_change:.1f}% (₹{diff:,.2f}) compared to last month.",
                        metric=f"+{pct_change:.1f}%",
                        metric_label="vs Last Month",
                        amount=diff,
                        percentage=pct_change,
                        actionable="Review top categories to see where spending grew compared to last month.",
                        created_at=now_str,
                    )
                )
            elif pct_change <= -15.0:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.CATEGORY_TREND,
                        severity=InsightSeverity.SUCCESS,
                        title="Monthly Spending Reduced",
                        message=f"Great job! Your spending decreased by {abs(pct_change):.1f}% (₹{abs(diff):,.2f}) compared to last month.",
                        metric=f"{pct_change:.1f}%",
                        metric_label="vs Last Month",
                        amount=diff,
                        percentage=pct_change,
                        actionable="Maintain your reduced expense habits to boost your monthly savings.",
                        created_at=now_str,
                    )
                )
            else:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.CATEGORY_TREND,
                        severity=InsightSeverity.INFO,
                        title="Stable Spending Trend",
                        message=f"Your monthly spending is stable ({pct_change:+.1f}% change vs last month).",
                        metric=f"{pct_change:+.1f}%",
                        metric_label="vs Last Month",
                        amount=diff,
                        percentage=pct_change,
                        actionable="Keep monitoring your monthly outflow to stay consistent.",
                        created_at=now_str,
                    )
                )

    async def _analyze_top_spending_category(
        self, user_id: UUID, curr_month: int, curr_year: int, insights: List[InsightItem]
    ) -> None:
        """B. Top Spending Category: Identify the category with highest expense amount."""
        now_str = datetime.now().isoformat()
        tot_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            extract('month', Transaction.date) == curr_month,
            extract('year', Transaction.date) == curr_year,
        )
        res_tot = await self.db.execute(tot_stmt)
        total_exp = float(res_tot.scalar() or 0)

        if total_exp <= 0:
            return

        cat_stmt = (
            select(Category.name, func.sum(Transaction.amount))
            .join(Category, Transaction.category_id == Category.id)
            .where(
                Transaction.user_id == user_id,
                Transaction.type == CategoryType.EXPENSE,
                extract('month', Transaction.date) == curr_month,
                extract('year', Transaction.date) == curr_year,
            )
            .group_by(Category.name)
            .order_by(func.sum(Transaction.amount).desc())
            .limit(1)
        )
        res_cat = await self.db.execute(cat_stmt)
        top_row = res_cat.first()

        if top_row:
            cat_name, cat_amt = top_row[0], float(top_row[1])
            pct_of_total = (cat_amt / total_exp) * 100
            insights.append(
                InsightItem(
                    id=str(uuid.uuid4()),
                    type=InsightType.TOP_CATEGORY,
                    severity=InsightSeverity.INFO,
                    title=f"Top Expense: {cat_name}",
                    message=f"Your highest spending category this month is {cat_name}, accounting for ₹{cat_amt:,.2f} ({pct_of_total:.1f}% of total expenses).",
                    metric=f"{pct_of_total:.1f}%",
                    metric_label="Share of Outflow",
                    category=cat_name,
                    amount=cat_amt,
                    percentage=pct_of_total,
                    actionable=f"Consider setting a dedicated budget limit for {cat_name} to keep spending in check.",
                    created_at=now_str,
                )
            )

    async def _analyze_budget_health(
        self, user_id: UUID, curr_month: int, curr_year: int, today: date, insights: List[InsightItem]
    ) -> None:
        """C. Budget Health Insight: Detect warning (>= 80%) and critical (>= 100%) spending."""
        now_str = datetime.now().isoformat()
        b_stmt = select(Budget).where(
            Budget.user_id == user_id,
            Budget.month == curr_month,
            Budget.year == curr_year,
        )
        res_b = await self.db.execute(b_stmt)
        budgets = res_b.scalars().all()

        for b in budgets:
            limit = float(b.amount_limit)
            if limit <= 0:
                continue

            if b.category_id:
                exp_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                    Transaction.user_id == user_id,
                    Transaction.category_id == b.category_id,
                    Transaction.type == CategoryType.EXPENSE,
                    extract('month', Transaction.date) == curr_month,
                    extract('year', Transaction.date) == curr_year,
                )
                cat = b.category.name if b.category else "Category"
            else:
                exp_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                    Transaction.user_id == user_id,
                    Transaction.type == CategoryType.EXPENSE,
                    extract('month', Transaction.date) == curr_month,
                    extract('year', Transaction.date) == curr_year,
                )
                cat = "Overall Budget"

            res_exp = await self.db.execute(exp_stmt)
            spent = float(res_exp.scalar() or 0)
            pct_used = (spent / limit) * 100

            if spent >= limit:
                over_amt = spent - limit
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.BUDGET_RISK,
                        severity=InsightSeverity.CRITICAL,
                        title=f"{cat} Budget Exceeded",
                        message=f"You have used {pct_used:.0f}% of your {cat} budget (exceeded by ₹{over_amt:,.2f}).",
                        metric=f"{pct_used:.0f}%",
                        metric_label="Exceeded",
                        category=cat,
                        amount=spent,
                        percentage=pct_used,
                        actionable=f"Pause non-essential spending in {cat} to prevent further budget overrun.",
                        created_at=now_str,
                    )
                )
            elif pct_used >= 80.0:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.BUDGET_RISK,
                        severity=InsightSeverity.WARNING,
                        title=f"{cat} Budget Warning",
                        message=f"You have used {pct_used:.0f}% of your {cat} budget (₹{spent:,.2f} of ₹{limit:,.2f}).",
                        metric=f"{pct_used:.0f}%",
                        metric_label="Used",
                        category=cat,
                        amount=spent,
                        percentage=pct_used,
                        actionable=f"Slow down spending in {cat} for the rest of the month.",
                        created_at=now_str,
                    )
                )

    async def _analyze_savings(
        self, user_id: UUID, curr_month: int, curr_year: int, insights: List[InsightItem]
    ) -> None:
        """D. Savings Insight: Net Savings & Savings Rate calculation with zero-income handling."""
        now_str = datetime.now().isoformat()
        inc_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.INCOME,
            extract('month', Transaction.date) == curr_month,
            extract('year', Transaction.date) == curr_year,
        )
        exp_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            extract('month', Transaction.date) == curr_month,
            extract('year', Transaction.date) == curr_year,
        )
        res_inc = await self.db.execute(inc_stmt)
        res_exp = await self.db.execute(exp_stmt)
        tot_inc = float(res_inc.scalar() or 0)
        tot_exp = float(res_exp.scalar() or 0)
        net_savings = tot_inc - tot_exp

        if tot_inc > 0:
            savings_rate = (net_savings / tot_inc) * 100
            if savings_rate >= 20.0:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.SAVINGS_RATE,
                        severity=InsightSeverity.SUCCESS,
                        title="Excellent Savings Rate",
                        message=f"Your savings rate this month is {savings_rate:.1f}%, leaving net savings of ₹{net_savings:,.2f}.",
                        metric=f"{savings_rate:.1f}%",
                        metric_label="Savings Rate",
                        amount=net_savings,
                        percentage=savings_rate,
                        actionable="Consider putting your surplus savings into goal contributions or SIP investments.",
                        created_at=now_str,
                    )
                )
            elif savings_rate >= 0.0:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.SAVINGS_RATE,
                        severity=InsightSeverity.INFO,
                        title="Moderate Savings Rate",
                        message=f"Your savings rate is {savings_rate:.1f}% with net savings of ₹{net_savings:,.2f}. Target 20%+ for faster wealth building.",
                        metric=f"{savings_rate:.1f}%",
                        metric_label="Savings Rate",
                        amount=net_savings,
                        percentage=savings_rate,
                        actionable="Cut non-essential expenses to push your savings rate above 20%.",
                        created_at=now_str,
                    )
                )
            else:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.SAVINGS_RATE,
                        severity=InsightSeverity.WARNING,
                        title="Negative Monthly Cash Flow",
                        message=f"Monthly expenses exceed income by ₹{abs(net_savings):,.2f}.",
                        metric=f"{savings_rate:.1f}%",
                        metric_label="Deficit Rate",
                        amount=net_savings,
                        percentage=savings_rate,
                        actionable="Audit high-expense categories to restore positive monthly cashflow.",
                        created_at=now_str,
                    )
                )
        elif tot_exp > 0:
            insights.append(
                InsightItem(
                    id=str(uuid.uuid4()),
                    type=InsightType.SAVINGS_RATE,
                    severity=InsightSeverity.WARNING,
                    title="No Income Recorded",
                    message=f"You have logged ₹{tot_exp:,.2f} in expenses with ₹0 income for this month.",
                    metric=f"₹{tot_exp:,.2f}",
                    metric_label="Uncovered Expense",
                    amount=-tot_exp,
                    actionable="Log your monthly income transactions to get an accurate savings rate.",
                    created_at=now_str,
                )
            )

    async def _analyze_goal_progress(
        self, user_id: UUID, insights: List[InsightItem]
    ) -> None:
        """E. Goal Progress Insight: Identify completed, nearing completion, or low progress goals."""
        now_str = datetime.now().isoformat()
        g_stmt = select(Goal).where(Goal.user_id == user_id)
        res_g = await self.db.execute(g_stmt)
        goals = res_g.scalars().all()

        for g in goals:
            target = float(g.target_amount)
            current = float(g.current_amount)
            if target <= 0:
                continue

            pct = (current / target) * 100

            if g.status == GoalStatus.COMPLETED or pct >= 100.0:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.GOAL_PROGRESS,
                        severity=InsightSeverity.SUCCESS,
                        title=f"Goal Reached: {g.title}",
                        message=f"Congratulations! You have completed 100% of your '{g.title}' financial goal.",
                        metric="100%",
                        metric_label="Completed",
                        amount=current,
                        percentage=100.0,
                        actionable="Celebrate your success or set up a new financial target!",
                        created_at=now_str,
                    )
                )
            elif pct >= 80.0:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.GOAL_PROGRESS,
                        severity=InsightSeverity.SUCCESS,
                        title=f"Goal Nearing Completion: {g.title}",
                        message=f"You are {pct:.0f}% of the way toward your '{g.title}' goal (₹{current:,.0f} of ₹{target:,.0f}).",
                        metric=f"{pct:.0f}%",
                        metric_label="Progress",
                        amount=current,
                        percentage=pct,
                        actionable=f"Make a final deposit of ₹{target - current:,.0f} to complete this goal!",
                        created_at=now_str,
                    )
                )
            elif pct < 25.0:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.GOAL_PROGRESS,
                        severity=InsightSeverity.INFO,
                        title=f"Goal Needs Attention: {g.title}",
                        message=f"Your '{g.title}' goal is at {pct:.0f}% progress (₹{current:,.0f} of ₹{target:,.0f}).",
                        metric=f"{pct:.0f}%",
                        metric_label="Progress",
                        amount=current,
                        percentage=pct,
                        actionable="Set up small recurring goal contributions to build momentum.",
                        created_at=now_str,
                    )
                )

    async def _analyze_unusual_spending(
        self, user_id: UUID, curr_month: int, curr_year: int, hist_months_list: list, insights: List[InsightItem]
    ) -> None:
        """F. Unusual Spending Detection: Detect category spending significantly above recent baseline."""
        if len(hist_months_list) < 2:
            return

        now_str = datetime.now().isoformat()
        past_months = hist_months_list[:3]
        num_baseline_months = len(past_months)

        base_cat_totals: Dict[str, float] = {}
        for row in past_months:
            m_y, m_m = int(row.y), int(row.m)
            stmt = (
                select(Category.name, func.sum(Transaction.amount))
                .join(Category, Transaction.category_id == Category.id)
                .where(
                    Transaction.user_id == user_id,
                    Transaction.type == CategoryType.EXPENSE,
                    extract('month', Transaction.date) == m_m,
                    extract('year', Transaction.date) == m_y,
                )
                .group_by(Category.name)
            )
            res = await self.db.execute(stmt)
            for cat_name, amt in res.all():
                base_cat_totals[cat_name] = base_cat_totals.get(cat_name, 0.0) + float(amt)

        base_cat_avgs = {c: tot / num_baseline_months for c, tot in base_cat_totals.items()}

        curr_stmt = (
            select(Category.name, func.sum(Transaction.amount))
            .join(Category, Transaction.category_id == Category.id)
            .where(
                Transaction.user_id == user_id,
                Transaction.type == CategoryType.EXPENSE,
                extract('month', Transaction.date) == curr_month,
                extract('year', Transaction.date) == curr_year,
            )
            .group_by(Category.name)
        )
        res_curr = await self.db.execute(curr_stmt)

        for cat_name, curr_amt in res_curr.all():
            curr_val = float(curr_amt)
            avg_val = base_cat_avgs.get(cat_name, 0.0)

            if avg_val >= 500.0 and (curr_val - avg_val) >= 500.0:
                ratio = curr_val / avg_val
                if ratio > 1.35:
                    pct_above = (ratio - 1.0) * 100
                    severity = InsightSeverity.CRITICAL if ratio >= 1.75 else InsightSeverity.WARNING
                    insights.append(
                        InsightItem(
                            id=str(uuid.uuid4()),
                            type=InsightType.SPENDING_ANOMALY,
                            severity=severity,
                            title=f"Unusual {cat_name} Spending",
                            message=f"{cat_name} spending is {pct_above:.0f}% higher than your recent 3-month average of ₹{avg_val:,.2f}.",
                            metric=f"+{pct_above:.0f}%",
                            metric_label="Above Average",
                            category=cat_name,
                            amount=curr_val,
                            percentage=pct_above,
                            actionable=f"Review recent transactions in {cat_name} to verify all charges.",
                            created_at=now_str,
                        )
                    )

    async def _analyze_spending_forecast(
        self, user_id: UUID, curr_month: int, curr_year: int, hist_months_list: list, insights: List[InsightItem]
    ) -> None:
        """Calculate next-month expense estimate using weighted 3-month average."""
        if len(hist_months_list) < 2:
            return

        now_str = datetime.now().isoformat()
        monthly_expenses = []

        m1_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            extract('month', Transaction.date) == curr_month,
            extract('year', Transaction.date) == curr_year,
        )
        res_m1 = await self.db.execute(m1_stmt)
        m1_val = float(res_m1.scalar() or 0)
        monthly_expenses.append(m1_val)

        for row in hist_months_list[:2]:
            m_y, m_m = int(row.y), int(row.m)
            stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
                Transaction.user_id == user_id,
                Transaction.type == CategoryType.EXPENSE,
                extract('month', Transaction.date) == m_m,
                extract('year', Transaction.date) == m_y,
            )
            res = await self.db.execute(stmt)
            monthly_expenses.append(float(res.scalar() or 0))

        if len(monthly_expenses) == 3:
            w1, w2, w3 = monthly_expenses[0], monthly_expenses[1], monthly_expenses[2]
            forecast = (w1 * 3 + w2 * 2 + w3 * 1) / 6.0
        elif len(monthly_expenses) == 2:
            w1, w2 = monthly_expenses[0], monthly_expenses[1]
            forecast = (w1 * 2 + w2 * 1) / 3.0
        else:
            return

        if forecast > 0:
            insights.append(
                InsightItem(
                    id=str(uuid.uuid4()),
                    type=InsightType.SPENDING_FORECAST,
                    severity=InsightSeverity.INFO,
                    title="Next-Month Spending Forecast",
                    message=f"Estimated next-month spending is ₹{forecast:,.2f} based on recent 3-month weighted trends.",
                    metric=f"₹{forecast:,.0f}",
                    metric_label="Forecast Estimate",
                    amount=forecast,
                    actionable="Plan your next month's budget around this estimated outflow.",
                    created_at=now_str,
                )
            )

    async def _analyze_recurring_projections(
        self, user_id: UUID, today: date, insights: List[InsightItem]
    ) -> None:
        """Calculate total expected recurring obligations for the upcoming month."""
        now_str = datetime.now().isoformat()
        rec_stmt = select(RecurringTransaction).where(
            RecurringTransaction.user_id == user_id,
            RecurringTransaction.is_active == True,
        )
        res_rec = await self.db.execute(rec_stmt)
        active_templates = res_rec.scalars().all()

        total_recurring = 0.0
        for r in active_templates:
            if r.end_date and r.end_date < today:
                continue
            amt = float(r.amount)
            if r.frequency == RecurringFrequency.DAILY:
                total_recurring += amt * 30.0
            elif r.frequency == RecurringFrequency.WEEKLY:
                total_recurring += amt * 4.33
            elif r.frequency == RecurringFrequency.MONTHLY:
                total_recurring += amt * 1.0
            elif r.frequency == RecurringFrequency.YEARLY:
                total_recurring += amt / 12.0

        if total_recurring > 0:
            insights.append(
                InsightItem(
                    id=str(uuid.uuid4()),
                    type=InsightType.RECURRING_PROJECTION,
                    severity=InsightSeverity.INFO,
                    title="Upcoming Recurring Expenses",
                    message=f"You have ₹{total_recurring:,.2f} in active recurring obligations expected next month.",
                    metric=f"₹{total_recurring:,.0f}",
                    metric_label="Commitment",
                    amount=total_recurring,
                    actionable="Ensure sufficient bank balance before recurring debit due dates.",
                    created_at=now_str,
                )
            )


class FinancialInsightsService:
    """
    High-level service orchestrating financial insights and summary generation.
    Plugs in RuleBasedFinancialAdvisor by default.
    """

    def __init__(self, db: AsyncSession, advisor: Optional[FinancialAdvisorProvider] = None):
        self.db = db
        self.advisor = advisor or RuleBasedFinancialAdvisor(db)

    async def get_insights(self, user_id: UUID) -> InsightListResponse:
        try:
            return await self.advisor.generate_insights(user_id)
        except Exception as e:
            logger.error("Error retrieving financial insights for user %s: %s", user_id, e, exc_info=True)
            return InsightListResponse(
                insights=[],
                has_sufficient_data=True,
                guidance_message="Financial insights are currently being updated.",
                total_insights=0,
            )

    async def get_summary(self, user_id: UUID) -> InsightSummaryResponse:
        insights_res = await self.get_insights(user_id)
        insights = insights_res.insights

        critical_count = sum(1 for i in insights if i.severity == InsightSeverity.CRITICAL)
        warning_count = sum(1 for i in insights if i.severity == InsightSeverity.WARNING)
        positive_count = sum(
            1 for i in insights if i.severity in (InsightSeverity.INFO, InsightSeverity.SUCCESS)
        )

        top_priority_message = None
        if insights:
            priority_order = {
                InsightSeverity.CRITICAL: 4,
                InsightSeverity.WARNING: 3,
                InsightSeverity.SUCCESS: 2,
                InsightSeverity.INFO: 1,
            }
            sorted_insights = sorted(insights, key=lambda x: priority_order.get(x.severity, 0), reverse=True)
            top_priority_message = sorted_insights[0].message

        return InsightSummaryResponse(
            total_insights=len(insights),
            critical_count=critical_count,
            warning_count=warning_count,
            positive_count=positive_count,
            top_priority_message=top_priority_message,
        )
