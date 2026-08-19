"""企业微信机器人推送"""
import requests
from typing import Dict, Any
from .base import BaseNotifier


class WeComNotifier(BaseNotifier):
    """企业微信群机器人推送通知"""

    name = "wecom"

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.webhook_url = config.get("webhook_url", "")

    def send(self, title: str, content: str, **kwargs) -> bool:
        if not self.enabled or not self.webhook_url:
            return False

        # 企业微信Markdown格式
        markdown_content = f"## {title}\n\n{content}"

        data = {
            "msgtype": "markdown",
            "markdown": {
                "content": markdown_content
            }
        }

        try:
            resp = requests.post(self.webhook_url, json=data, timeout=10)
            result = resp.json()
            return result.get("errcode", -1) == 0
        except Exception:
            return False