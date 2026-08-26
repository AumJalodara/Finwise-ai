import asyncio
from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import AsyncSessionLocal, engine, Base
from app.core.security import get_password_hash
from app.models.user import User, UserPreference, UserRole
from app.models.category import Category, CategoryType
from app.models.transaction import Transaction, PaymentMethod
from app.models.budget import Budget
from app.models.goal import Goal, GoalStatus, GoalContribution
from app.models.notification import Notification, NotificationType

async def seed_data():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # Check if demo user exists
        stmt = await db.execute(Base.metadata.tables["users"].select().where(Base.metadata.tables["users"].c.email == "demo@finwise.ai"))
        if stmt.first():
            print("Database already seeded.")
            return

        # 1. Create Demo User
        user = User(
            email="demo@finwise.ai",
            password_hash=get_password_hash("Password123!"),
            full_name="Aarav Sharma",
            phone_number="+91 9876543210",
            avatar_url="https://images.unsplash.com/photo-1535713875002-d1d0cf377fde?auto=format&fit=crop&w=150&q=80",
            role=UserRole.USER,
            is_active=True,
            is_verified=True
        )
        db.add(user)
        await db.flush()

        pref = UserPreference(
            user_id=user.id,
            notification_email=True,
            notification_budget_alerts=True,
            notification_monthly_summary=True,
            theme="dark",
            currency="INR",
            currency_symbol="₹"
        )
        db.add(pref)

        # 2. Categories
        categories_data = [
            # Income
            {"name": "Salary (Infosys)", "type": CategoryType.INCOME, "icon": "briefcase", "color": "#10B981"},
            {"name": "Freelance Design", "type": CategoryType.INCOME, "icon": "laptop", "color": "#3B82F6"},
            {"name": "Mutual Fund Dividends", "type": CategoryType.INCOME, "icon": "trending-up", "color": "#8B5CF6"},
            # Expenses
            {"name": "Groceries & DMart", "type": CategoryType.EXPENSE, "icon": "shopping-cart", "color": "#EC4899"},
            {"name": "Dining & Swiggy/Zomato", "type": CategoryType.EXPENSE, "icon": "utensils", "color": "#EF4444"},
            {"name": "House Rent", "type": CategoryType.EXPENSE, "icon": "home", "color": "#6366F1"},
            {"name": "Utilities & Bills", "type": CategoryType.EXPENSE, "icon": "zap", "color": "#F59E0B"},
            {"name": "Shopping & Flipkart/Amazon", "type": CategoryType.EXPENSE, "icon": "shopping-bag", "color": "#8B5CF6"},
            {"name": "Petrol & Vehicle", "type": CategoryType.EXPENSE, "icon": "fuel", "color": "#10B981"},
            {"name": "SIP & Zerodha Investments", "type": CategoryType.EXPENSE, "icon": "piggy-bank", "color": "#14B8A6"},
            {"name": "Car EMI", "type": CategoryType.EXPENSE, "icon": "credit-card", "color": "#DC2626"},
            {"name": "Healthcare & Apollo Pharmacy", "type": CategoryType.EXPENSE, "icon": "activity", "color": "#06B6D4"}
        ]

        created_cats = {}
        for c in categories_data:
            cat = Category(
                user_id=user.id,
                name=c["name"],
                type=c["type"],
                icon=c["icon"],
                color=c["color"],
                is_system=True
            )
            db.add(cat)
            await db.flush()
            created_cats[c["name"]] = cat

        # 3. Transactions (Past 60 Days Indian Demo Data)
        today = date.today()

        txs_data = [
            # Income
            {"days_ago": 2, "type": CategoryType.INCOME, "cat": "Salary (Infosys)", "amt": "145000.00", "merchant": "Infosys Ltd", "pm": PaymentMethod.NET_BANKING, "notes": "Monthly Salary Credit - August"},
            {"days_ago": 32, "type": CategoryType.INCOME, "cat": "Salary (Infosys)", "amt": "145000.00", "merchant": "Infosys Ltd", "pm": PaymentMethod.NET_BANKING, "notes": "Monthly Salary Credit - July"},
            {"days_ago": 10, "type": CategoryType.INCOME, "cat": "Freelance Design", "amt": "28500.00", "merchant": "TechCorp India", "pm": PaymentMethod.UPI, "notes": "UI Redesign Consulting"},

            # Expenses
            {"days_ago": 1, "type": CategoryType.EXPENSE, "cat": "Dining & Swiggy/Zomato", "amt": "840.00", "merchant": "Swiggy", "pm": PaymentMethod.UPI, "notes": "Dinner order"},
            {"days_ago": 3, "type": CategoryType.EXPENSE, "cat": "Groceries & DMart", "amt": "4650.00", "merchant": "DMart", "pm": PaymentMethod.UPI, "notes": "Monthly ration & snacks"},
            {"days_ago": 4, "type": CategoryType.EXPENSE, "cat": "Petrol & Vehicle", "amt": "2000.00", "merchant": "IndianOil Petrol Pump", "pm": PaymentMethod.PHONEPE, "notes": "Car fuel refill"},
            {"days_ago": 5, "type": CategoryType.EXPENSE, "cat": "SIP & Zerodha Investments", "amt": "25000.00", "merchant": "Zerodha Broking", "pm": PaymentMethod.NET_BANKING, "notes": "Nifty 50 Index Fund SIP"},
            {"days_ago": 5, "type": CategoryType.EXPENSE, "cat": "House Rent", "amt": "32000.00", "merchant": "Landlord Rent via PhonePe", "pm": PaymentMethod.PHONEPE, "notes": "Apartment Rent - August"},
            {"days_ago": 7, "type": CategoryType.EXPENSE, "cat": "Car EMI", "amt": "14200.00", "merchant": "HDFC Auto Loan EMI", "pm": PaymentMethod.NET_BANKING, "notes": "Auto loan monthly installment"},
            {"days_ago": 8, "type": CategoryType.EXPENSE, "cat": "Shopping & Flipkart/Amazon", "amt": "3499.00", "merchant": "Amazon India", "pm": PaymentMethod.GPAY, "notes": "Wireless Earbuds"},
            {"days_ago": 12, "type": CategoryType.EXPENSE, "cat": "Utilities & Bills", "amt": "3150.00", "merchant": "TATA Power Electricity", "pm": PaymentMethod.PAYTM, "notes": "Electricity Bill Payment"},
            {"days_ago": 15, "type": CategoryType.EXPENSE, "cat": "Healthcare & Apollo Pharmacy", "amt": "1250.00", "merchant": "Apollo Pharmacy", "pm": PaymentMethod.UPI, "notes": "Medicines & Vitamin supplements"}
        ]

        for t in txs_data:
            cat_obj = created_cats.get(t["cat"])
            tx = Transaction(
                user_id=user.id,
                category_id=cat_obj.id if cat_obj else None,
                type=t["type"],
                amount=Decimal(t["amt"]),
                merchant=t["merchant"],
                payment_method=t["pm"],
                date=today - timedelta(days=t["days_ago"]),
                notes=t["notes"],
                is_recurring=False
            )
            db.add(tx)

        # 4. Monthly Budgets
        b1 = Budget(
            user_id=user.id,
            category_id=created_cats["Dining & Swiggy/Zomato"].id,
            amount_limit=Decimal("10000.00"),
            month=today.month,
            year=today.year,
            alert_threshold=80.0
        )
        b2 = Budget(
            user_id=user.id,
            category_id=created_cats["Groceries & DMart"].id,
            amount_limit=Decimal("15000.00"),
            month=today.month,
            year=today.year,
            alert_threshold=80.0
        )
        db.add_all([b1, b2])

        # 5. Financial Goals
        g1 = Goal(
            user_id=user.id,
            title="Emergency Reserve Fund",
            target_amount=Decimal("500000.00"),
            current_amount=Decimal("280000.00"),
            target_date=today + timedelta(days=180),
            category="Emergency",
            color="#10B981",
            icon="shield-check",
            status=GoalStatus.IN_PROGRESS
        )
        g2 = Goal(
            user_id=user.id,
            title="Goa Trip 2026",
            target_amount=Decimal("60000.00"),
            current_amount=Decimal("45000.00"),
            target_date=today + timedelta(days=90),
            category="Travel",
            color="#3B82F6",
            icon="plane",
            status=GoalStatus.IN_PROGRESS
        )
        db.add_all([g1, g2])

        # 6. Notifications
        n1 = Notification(
            user_id=user.id,
            title="Welcome to FinWise AI!",
            message="Your personal financial management dashboard is ready. Explore transactions, set budgets, and track your financial goals.",
            type=NotificationType.SYSTEM,
            is_read=False
        )
        n2 = Notification(
            user_id=user.id,
            title="Budget Alert: Dining & Swiggy",
            message="You have used 65% of your dining budget for this month.",
            type=NotificationType.BUDGET_ALERT,
            is_read=False
        )
        db.add_all([n1, n2])

        await db.commit()
        print("FinWise AI Indian Demo Data seeded successfully!")

if __name__ == "__main__":
    asyncio.run(seed_data())
