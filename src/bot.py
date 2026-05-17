import asyncio
import time
import logging
from collections import defaultdict
from aiogram import Bot, Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.client.default import DefaultBotProperties
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram.filters import BaseFilter

from src.config import config
from src.xui_client import create_manager
from src.notifier import format_expiry_message, send_expiry_notification
from src.scheduler import create_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

router = Router()

rate_limits: dict = defaultdict(float)


class RateLimitFilter(BaseFilter):
    async def __call__(self, message: Message) -> bool:
        user_id = message.from_user.id
        current_time = time.time()

        if current_time - rate_limits[user_id] < config.RATE_LIMIT_SECONDS:
            return False

        rate_limits[user_id] = current_time
        return True


def is_admin(user_id: int) -> bool:
    return user_id == config.ADMIN_CHAT_ID


@router.message(Command("start"))
async def cmd_start(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещён")
        return
    await message.answer(
        "✅ VPN Expiry Bot запущен!\n\n"
        "Команды:\n"
        "/start - Показать это сообщение\n"
        "/check - Проверить истекающие подписки\n"
        "/status - Показать статус"
    )


@router.message(Command("check"), RateLimitFilter())
async def cmd_check(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещён")
        return

    await message.answer("🔄 Проверяю серверы...")
    manager = create_manager()
    try:
        expiring = manager.get_all_expiring(config.EXPIRY_THRESHOLD_DAYS)
        result_text = format_expiry_message(expiring)
        await message.answer(result_text, parse_mode="HTML")
    except Exception as e:
        logger.error(f"Check command error: {e}")
        await message.answer("❌ Ошибка при проверке. Попробуйте позже.")
    finally:
        manager.close_all()


@router.message(Command("status"))
async def cmd_status(message: Message):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ Доступ запрещён")
        return

    servers = config.get_servers()
    status_text = f"📊 <b>Статус бота:</b>\n\n"
    status_text += f"Порог уведомления: {config.EXPIRY_THRESHOLD_DAYS} дней\n"
    status_text += f"Интервал проверки: {config.CHECK_INTERVAL_HOURS} часов\n"
    status_text += f"Настроено серверов: {len(servers)}\n\n"

    for i, s in enumerate(servers, 1):
        status_text += f"{i}. {s.name} - {s.url}\n"

    await message.answer(status_text, parse_mode="HTML")


async def main():
    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode="HTML")
    )
    dp = Dispatcher()
    dp.include_router(router)

    scheduler = create_scheduler(bot)
    scheduler.start()
    logger.info("Scheduler started")

    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Bot started, polling...")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())