import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from aiogram import Bot
from src.xui_client import create_manager
from src.notifier import send_expiry_notification, send_error_notification
from src.config import Config

logger = logging.getLogger(__name__)


async def check_expiry(bot: Bot):
    logger.info("Running scheduled expiry check...")
    manager = create_manager()
    try:
        expiring = manager.get_all_expiring(Config.EXPIRY_THRESHOLD_DAYS)
        if expiring:
            await send_expiry_notification(bot, expiring)
        else:
            logger.info("No expiring clients found")
    except Exception as e:
        logger.error(f"Error during scheduled check: {e}")
        await send_error_notification(bot, "Scheduler", str(e))
    finally:
        manager.close_all()


def create_scheduler(bot: Bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        check_expiry,
        trigger=IntervalTrigger(hours=Config.CHECK_INTERVAL_HOURS),
        id="expiry_check",
        name="Check expiring VPN subscriptions",
        replace_existing=True
    )
    return scheduler