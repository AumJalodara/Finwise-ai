import asyncio
import logging
import sys
from datetime import date
from typing import Optional

from app.database.session import AsyncSessionLocal, engine
from app.services.recurring_transaction_service import RecurringTransactionService
from app.repositories.notification_repository import NotificationRepository
from app.models.notification import Notification, NotificationType

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("recurring_processor")


async def run_processor(as_of: Optional[date] = None) -> int:
    """Orchestrate recurring transaction generation and notification dispatch."""
    as_of = as_of or date.today()
    print("Recurring transaction processor started.\n")

    async with AsyncSessionLocal() as db:
        service = RecurringTransactionService(db)
        notif_repo = NotificationRepository(db)

        total_count, user_counts = await service.process_due_transactions(as_of=as_of)
        notifications_created = 0

        if total_count > 0:
            print("Generated:")
            for user_id, u_count in user_counts.items():
                if u_count > 0:
                    print(f"  User {user_id}: {u_count}")
                    msg = f"{u_count} recurring transaction{'s were' if u_count > 1 else ' was'} generated."
                    notif = Notification(
                        user_id=user_id,
                        title="Recurring Transactions Generated",
                        message=msg,
                        type=NotificationType.SYSTEM,
                        is_read=False,
                    )
                    await notif_repo.create(notif)
                    notifications_created += 1
            await db.commit()
            print(f"\nTotal generated: {total_count}")
            print(f"Notifications created: {notifications_created}\n")
            print("Processor completed successfully.")
        else:
            print("Total generated: 0")
            print("Notifications created: 0\n")
            print("Processor completed successfully.")

        return total_count


async def main() -> None:
    try:
        await run_processor()
    except Exception as e:
        logger.error("Error processing recurring transactions: %s", e, exc_info=True)
        sys.exit(1)
    finally:
        await engine.dispose()



if __name__ == "__main__":
    asyncio.run(main())
