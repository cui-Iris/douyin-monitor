"""Telegram Bot推送"""
import requests
from typing import Dict, Any
from .base import BaseNotifier


class TelegramNotifier(BaseNotifier):
    """Telegram Bot推送通知"""

    name = "telegram"

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.bot_token = config.get("bot_token", "")
        self.chat_id = config.get("chat_id", "")

    def send(self, title: str, content: str, **kwargs) -> bool:
        if not self.enabled or not self.bot_token or not self.chat_id:
            return False

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        text = f"*{title}*\n\n{content}"

        data = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": "Markdown",
            "disable_web_page_preview": False
        }

        try:
            resp = requests.post(url, json=data, timeout=10)
            result = resp.json()
            return result.get("ok", False)
        except Exception:
            return False