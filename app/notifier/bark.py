"""Bark推送（iOS）"""
import requests
from typing import Dict, Any
from .base import BaseNotifier
from urllib.parse import quote


class BarkNotifier(BaseNotifier):
    """Bark iOS推送通知"""

    name = "bark"

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.server_url = config.get("server_url", "https://api.day.app")
        self.device_key = config.get("device_key", "")

    def send(self, title: str, content: str, **kwargs) -> bool:
        if not self.enabled or not self.device_key:
            return False

        # 移除末尾的斜杠
        server_url = self.server_url.rstrip("/")
        url = f"{server_url}/{self.device_key}/{quote(title)}/{quote(content)}"

        params = {}
        if "url" in kwargs:
            params["url"] = kwargs["url"]
        if "group" in kwargs:
            params["group"] = kwargs["group"]
        else:
            params["group"] = "抖音监控"

        try:
            resp = requests.get(url, params=params, timeout=10)
            result = resp.json()
            return result.get("code", -1) == 200
        except Exception:
            return False