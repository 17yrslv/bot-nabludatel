import logging
from typing import List, Dict, Any
from aiogram import Bot
from src.config import Config

logger = logging.getLogger(__name__)


def format_expiry_message(expiring_clients: List[Dict[str, Any]]) -> str:
    if not expiring_clients:
        return "✅ Нет клиентов с истекающей подпиской."

    message = "⚠️ <b>Истекающие подписки:</b>\n\n"

    for client in expiring_clients:
        email = client.get("email", "Unknown")
        days = client.get("days_until_expiry", 0)
        expiry_date = client.get("expiry_date", "Unknown")
        server_name = client.get("server_name", "Unknown")
        inbound_tag = client.get("inbound_tag", "Unknown")

        message += f"• <b>{email}</b>\n"
        message += f"  Сервер: {server_name}\n"
        message += f"  Inbound: {inbound_tag}\n"
        message += f"  Истекает через: {days} дн. ({expiry_date})\n\n"

    return message


async def send_expiry_notification(bot: Bot, expiring_clients: List[Dict[str, Any]]):
    if not expiring_clients:
        return

    message = format_expiry_message(expiring_clients)
    try:
        await bot.send_message(
            chat_id=Config.ADMIN_CHAT_ID,
            text=message,
            parse_mode="HTML"
        )
        logger.info(f"Sent expiry notification with {len(expiring_clients)} clients")
    except Exception as e:
        logger.error(f"Failed to send notification: {e}")


async def send_error_notification(bot: Bot, server_name: str, error: str):
    message = f"❌ <b>Ошибка проверки сервера</b>\n\nСервер: {server_name}\nОшибка: {error}"
    try:
        await bot.send_message(
            chat_id=Config.ADMIN_CHAT_ID,
            text=message,
            parse_mode="HTML"
        )
    except Exception as e:
        logger.error(f"Failed to send error notification: {e}")