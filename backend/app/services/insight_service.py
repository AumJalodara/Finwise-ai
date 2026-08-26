import calendar
import uuid
import logging
from datetime import date, datetime
from decimal import Decimal
from typing import List, Dict, Any, Optional
from uuid import UUID
from dateutil.relativedelta import relativedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, extract

from app.models.transaction import Transaction, RecurringTransaction, RecurringFrequency
from app.models.category import Category, CategoryType
from app.models.budget import Budget
from app.schemas.insight import InsightItem, InsightListResponse, InsightType, InsightSeverity

logger = logging.getLogger("finwise.insight_service")

class InsightService:
    """
    Service for generating explainable, deterministic financial insights
    and spend intelligence metrics.

    Note: This initial implementation uses transparent, rule-based financial analysis
    algorithms. The architecture is decoupled so a trained ML/LLM model can be
    integrated seamlessly in future releases.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def generate_insights(self, user_id: UUID) -> InsightListResponse:
        try:
            today = date.today()
            curr_month = today.month
            curr_year = today.year

            # 1. Total transaction count check for Cold-Start Protection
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

            # Determine historical months available in database for user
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

            # Generate individual insight categories
            await self._analyze_savings_rate(user_id, curr_month, curr_year, insights)
            await self._analyze_budget_risks(user_id, curr_month, curr_year, today, insights)
            await self._analyze_category_trends(user_id, curr_month, curr_year, hist_months_count, insights)
            await self._analyze_spending_anomalies(user_id, curr_month, curr_year, hist_months_list, insights)
            await self._analyze_spending_forecast(user_id, curr_month, curr_year, hist_months_list, insights)
            await self._analyze_recurring_projections(user_id, today, insights)

            return InsightListResponse(
                insights=insights,
                has_sufficient_data=True,
                guidance_message=None,
                total_insights=len(insights),
            )
        except Exception as e:
            logger.error("Error generating insights for user %s: %s", user_id, e, exc_info=True)
            # Graceful fallback: return empty insight response without failing endpoint/Dashboard
            return InsightListResponse(
                insights=[],
                has_sufficient_data=True,
                guidance_message="Financial insights are currently being updated.",
                total_insights=0,
            )

    async def _analyze_savings_rate(
        self, user_id: UUID, curr_month: int, curr_year: int, insights: List[InsightItem]
    ) -> None:
        """Calculate income vs expense savings rate for current month."""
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
        r_inc = await self.db.execute(inc_stmt)
        r_exp = await self.db.execute(exp_stmt)
        tot_inc = float(r_inc.scalar() or 0)
        tot_exp = float(r_exp.scalar() or 0)
        net_savings = tot_inc - tot_exp

        now_str = datetime.now().isoformat()

        if tot_inc > 0:
            savings_rate = (net_savings / tot_inc) * 100
            if savings_rate >= 20.0:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.SAVINGS_RATE,
                        severity=InsightSeverity.SUCCESS,
                        title="Strong Monthly Savings Rate",
                        message=f"Your savings rate this month is {savings_rate:.1f}%, exceeding the 20% target.",
                        metric=f"{savings_rate:.1f}%",
                        metric_label="Savings Rate",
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
                        message=f"Your savings rate this month is {savings_rate:.1f}%. Aim for 20% to reach goals faster.",
                        metric=f"{savings_rate:.1f}%",
                        metric_label="Savings Rate",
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
                        created_at=now_str,
                    )
                )
        elif tot_exp > 0:
            insights.append(
                InsightItem(
                    id=str(uuid.uuid4()),
                    type=InsightType.SAVINGS_RATE,
                    severity=InsightSeverity.WARNING,
                    title="No Income Recorded This Month",
                    message=f"You have ₹{tot_exp:,.2f} in expenses with ₹0 in income logged for this month.",
                    metric=f"₹{tot_exp:,.2f}",
                    metric_label="Uncovered Expense",
                    created_at=now_str,
                )
            )

    async def _analyze_budget_risks(
        self, user_id: UUID, curr_month: int, curr_year: int, today: date, insights: List[InsightItem]
    ) -> None:
        """Evaluate spending pace and over-budget risks across active monthly budgets."""
        days_in_month = calendar.monthrange(curr_year, curr_month)[1]
        days_passed = max(1, today.day)
        days_remaining = max(0, days_in_month - days_passed)
        now_str = datetime.now().isoformat()

        # Fetch active budgets for current month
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

            # Calculate spent for this budget's category (or overall if category_id is None)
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
            projected_spent = (spent / days_passed) * days_in_month if days_passed > 0 else spent

            if spent >= limit:
                over_amt = spent - limit
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.BUDGET_RISK,
                        severity=InsightSeverity.CRITICAL,
                        title=f"{cat} Budget Exceeded",
                        message=f"Your {cat} budget of ₹{limit:,.2f} is exceeded by ₹{over_amt:,.2f}.",
                        metric=f"{pct_used:.0f}%",
                        metric_label="Used",
                        category=cat,
                        created_at=now_str,
                    )
                )
            elif pct_used >= 85.0:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.BUDGET_RISK,
                        severity=InsightSeverity.WARNING,
                        title=f"{cat} Budget High Usage",
                        message=f"Your {cat} budget is {pct_used:.0f}% used (₹{spent:,.2f} of ₹{limit:,.2f}) with {days_remaining} days left.",
                        metric=f"{pct_used:.0f}%",
                        metric_label="Used",
                        category=cat,
                        created_at=now_str,
                    )
                )
            elif projected_spent > limit and days_passed >= 5:
                excess = projected_spent - limit
                daily_pace = spent / days_passed
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.BUDGET_RISK,
                        severity=InsightSeverity.WARNING,
                        title=f"{cat} Spending Pace Alert",
                        message=f"At your current spending pace (₹{daily_pace:,.0f}/day), you may exceed your {cat} budget by ₹{excess:,.2f}.",
                        metric=f"₹{projected_spent:,.0f}",
                        metric_label="Pace Forecast",
                        category=cat,
                        created_at=now_str,
                    )
                )

    async def _analyze_category_trends(
        self, user_id: UUID, curr_month: int, curr_year: int, hist_months_count: int, insights: List[InsightItem]
    ) -> None:
        """Compare current month spending per category vs previous month."""
        if hist_months_count < 1:
            return

        now_str = datetime.now().isoformat()
        prev_date = date(curr_year, curr_month, 1) - relativedelta(months=1)
        prev_month = prev_date.month
        prev_year = prev_date.year

        # Current month category totals
        c_stmt = (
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
        res_c = await self.db.execute(c_stmt)
        curr_cat_map = {row[0]: float(row[1]) for row in res_c.all()}

        # Previous month category totals
        p_stmt = (
            select(Category.name, func.sum(Transaction.amount))
            .join(Category, Transaction.category_id == Category.id)
            .where(
                Transaction.user_id == user_id,
                Transaction.type == CategoryType.EXPENSE,
                extract('month', Transaction.date) == prev_month,
                extract('year', Transaction.date) == prev_year,
            )
            .group_by(Category.name)
        )
        res_p = await self.db.execute(p_stmt)
        prev_cat_map = {row[0]: float(row[1]) for row in res_p.all()}

        for cat_name, curr_amt in curr_cat_map.items():
            prev_amt = prev_cat_map.get(cat_name, 0.0)
            if prev_amt > 0:
                abs_change = curr_amt - prev_amt
                pct_change = (abs_change / prev_amt) * 100
                if pct_change >= 15.0 and abs_change >= 500:
                    insights.append(
                        InsightItem(
                            id=str(uuid.uuid4()),
                            type=InsightType.CATEGORY_TREND,
                            severity=InsightSeverity.WARNING,
                            title=f"{cat_name} Spend Increased",
                            message=f"{cat_name} spending increased by ₹{abs_change:,.2f} ({pct_change:.0f}%) compared to last month.",
                            metric=f"+{pct_change:.0f}%",
                            metric_label="vs Last Month",
                            category=cat_name,
                            created_at=now_str,
                        )
                    )
                elif pct_change <= -15.0 and abs_change <= -500:
                    insights.append(
                        InsightItem(
                            id=str(uuid.uuid4()),
                            type=InsightType.CATEGORY_TREND,
                            severity=InsightSeverity.SUCCESS,
                            title=f"{cat_name} Spend Reduced",
                            message=f"{cat_name} spending decreased by ₹{abs(abs_change):,.2f} ({abs(pct_change):.0f}%) compared to last month.",
                            metric=f"{pct_change:.0f}%",
                            metric_label="vs Last Month",
                            category=cat_name,
                            created_at=now_str,
                        )
                    )
            elif prev_amt == 0 and curr_amt >= 1000:
                insights.append(
                    InsightItem(
                        id=str(uuid.uuid4()),
                        type=InsightType.CATEGORY_TREND,
                        severity=InsightSeverity.INFO,
                        title=f"New Category Expense",
                        message=f"You spent ₹{curr_amt:,.2f} on {cat_name} this month (no spending in previous month).",
                        metric=f"₹{curr_amt:,.2f}",
                        metric_label="New Category",
                        category=cat_name,
                        created_at=now_str,
                    )
                )

    async def _analyze_spending_anomalies(
        self, user_id: UUID, curr_month: int, curr_year: int, hist_months_list: list, insights: List[InsightItem]
    ) -> None:
        """Detect unusually high spending compared with 3-month category average baseline."""
        if len(hist_months_list) < 2:
            return

        now_str = datetime.now().isoformat()
        past_months = hist_months_list[:3]  # Up to 3 baseline months
        num_baseline_months = len(past_months)

        # Baseline category totals across past 2-3 months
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

        # Current month category totals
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

            # Minimum threshold rule: average >= 500 and absolute difference >= 500
            # to avoid false positive warnings on small amounts (e.g. ₹10 -> ₹25)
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
                            created_at=now_str,
                        )
                    )

    async def _analyze_spending_forecast(
        self, user_id: UUID, curr_month: int, curr_year: int, hist_months_list: list, insights: List[InsightItem]
    ) -> None:
        """
        Calculate next-month expense estimate using a weighted 3-month average formula:
        Formula: Forecast = (M3*1 + M2*2 + M1*3) / 6 where M1 is most recent month.
        """
        if len(hist_months_list) < 2:
            return

        now_str = datetime.now().isoformat()
        # Include current month expense as M1, and past 2 months as M2, M3
        # Fetch total expense per month
        monthly_expenses = []

        # Current month
        m1_stmt = select(func.coalesce(func.sum(Transaction.amount), 0)).where(
            Transaction.user_id == user_id,
            Transaction.type == CategoryType.EXPENSE,
            extract('month', Transaction.date) == curr_month,
            extract('year', Transaction.date) == curr_year,
        )
        res_m1 = await self.db.execute(m1_stmt)
        m1_val = float(res_m1.scalar() or 0)
        monthly_expenses.append(m1_val)

        # Historical months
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
            # M1 weight 3, M2 weight 2, M3 weight 1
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
                    metric_label="Recurring Commitment",
                    created_at=now_str,
                )
            )
