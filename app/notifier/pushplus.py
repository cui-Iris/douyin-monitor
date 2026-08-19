"""PushPlus推送"""
import requests
from typing import Dict, Any
from .base import BaseNotifier


class PushPlusNotifier(BaseNotifier):
    """PushPlus推送通知"""

    name = "pushplus"

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.token = config.get("token", "")

    def send(self, title: str, content: str, **kwargs) -> bool:
        if not self.enabled or not self.token:
            return False

        url = "https://www.pushplus.plus/send"
        data = {
            "token": self.token,
            "title": title,
            "content": content,
            "template": "markdown"
        }

        try:
            resp = requests.post(url, json=data, timeout=10)
            result = resp.json()
            return result.get("code", -1) == 200
        except Exception:
            return False