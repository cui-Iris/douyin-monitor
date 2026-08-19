"""Server酱推送"""
import requests
from typing import Dict, Any
from .base import BaseNotifier


class ServerChanNotifier(BaseNotifier):
    """Server酱推送通知"""

    name = "serverchan"

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.send_key = config.get("send_key", "")

    def send(self, title: str, content: str, **kwargs) -> bool:
        if not self.enabled or not self.send_key:
            return False

        url = f"https://sctapi.ftqq.com/{self.send_key}.send"
        data = {
            "title": title,
            "desp": content
        }

        try:
            resp = requests.post(url, data=data, timeout=10)
            result = resp.json()
            return result.get("code", -1) == 0
        except Exception:
            return False