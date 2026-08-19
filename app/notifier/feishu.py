"""飞书机器人推送"""
import requests
from typing import Dict, Any
from .base import BaseNotifier


class FeishuNotifier(BaseNotifier):
    """飞书群机器人推送通知"""

    name = "feishu"

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.webhook_url = config.get("webhook_url", "")

    def send(self, title: str, content: str, **kwargs) -> bool:
        if not self.enabled or not self.webhook_url:
            return False

        # 飞书富文本格式
        data = {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": title
                    },
                    "template": "blue"
                },
                "elements": [
                    {
                        "tag": "markdown",
                        "content": content
                    }
                ]
            }
        }

        try:
            resp = requests.post(self.webhook_url, json=data, timeout=10)
            result = resp.json()
            return result.get("code", -1) == 0
        except Exception:
            return False