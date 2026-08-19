"""推送管理器"""
from typing import Dict, List, Any, Optional
from datetime import datetime

from .base import BaseNotifier
from .serverchan import ServerChanNotifier
from .pushplus import PushPlusNotifier
from .wecom import WeComNotifier
from .feishu import FeishuNotifier
from .bark import BarkNotifier
from .telegram import TelegramNotifier
from app.config import get_config, load_config
from app.database import SessionLocal, PushLog


class NotifierManager:
    """推送管理器"""

    def __init__(self):
        self.notifiers: Dict[str, BaseNotifier] = {}
        self._load_notifiers()

    def _load_notifiers(self):
        """加载所有推送渠道"""
        config = load_config()
        notifier_config = config.get("notifier", {})

        notifier_classes = {
            "serverchan": ServerChanNotifier,
            "pushplus": PushPlusNotifier,
            "wecom": WeComNotifier,
            "feishu": FeishuNotifier,
            "bark": BarkNotifier,
            "telegram": TelegramNotifier,
        }

        for name, cls in notifier_classes.items():
            channel_config = notifier_config.get(name, {})
            self.notifiers[name] = cls(channel_config)

    def reload(self):
        """重新加载配置"""
        self._load_notifiers()

    def get_channels(self) -> List[Dict[str, Any]]:
        """获取所有推送渠道信息"""
        channels = []
        for name, notifier in self.notifiers.items():
            channels.append({
                "name": name,
                "enabled": notifier.enabled,
                "label": self._get_channel_label(name),
            })
        return channels

    def _get_channel_label(self, name: str) -> str:
        """获取渠道显示名称"""
        labels = {
            "serverchan": "Server酱",
            "pushplus": "PushPlus",
            "wecom": "企业微信",
            "feishu": "飞书",
            "bark": "Bark (iOS)",
            "telegram": "Telegram",
        }
        return labels.get(name, name)

    def get_enabled_channels(self) -> List[str]:
        """获取已启用的渠道列表"""
        return [name for name, n in self.notifiers.items() if n.enabled]

    def send_to_channel(self, channel: str, title: str, content: str,
                        video_id: str = None, **kwargs) -> bool:
        """
        通过指定渠道发送推送

        Args:
            channel: 渠道名称
            title: 标题
            content: 内容
            video_id: 视频ID（用于记录日志）
            **kwargs: 其他参数

        Returns:
            是否成功
        """
        notifier = self.notifiers.get(channel)
        if not notifier or not notifier.enabled:
            self._log_push(video_id, channel, title, content, False, "渠道未启用或不存在")
            return False

        try:
            success = notifier.send(title, content, **kwargs)
            self._log_push(video_id, channel, title, content, success,
                           "" if success else "发送失败")
            return success
        except Exception as e:
            self._log_push(video_id, channel, title, content, False, str(e))
            return False

    def send_to_all(self, title: str, content: str, video_id: str = None,
                    channels: List[str] = None, **kwargs) -> Dict[str, bool]:
        """
        发送推送到所有启用的渠道

        Args:
            title: 标题
            content: 内容
            video_id: 视频ID
            channels: 指定渠道列表，None表示所有启用的渠道
            **kwargs: 其他参数

        Returns:
            各渠道发送结果 {渠道名: 是否成功}
        """
        if channels is None:
            channels = self.get_enabled_channels()

        results = {}
        for channel in channels:
            results[channel] = self.send_to_channel(
                channel, title, content, video_id, **kwargs
            )
        return results

    def test_channel(self, channel: str) -> tuple[bool, str]:
        """测试指定渠道"""
        notifier = self.notifiers.get(channel)
        if not notifier:
            return False, "渠道不存在"
        return notifier.test()

    def _log_push(self, video_id: Optional[str], channel: str, title: str,
                  content: str, success: bool, error_msg: str):
        """记录推送日志"""
        try:
            db = SessionLocal()
            log = PushLog(
                video_id=video_id or "",
                channel=channel,
                title=title,
                content=content[:2000] if content else "",
                success=success,
                error_msg=error_msg,
                created_at=datetime.now()
            )
            db.add(log)
            db.commit()
            db.close()
        except Exception as e:
            print(f"记录推送日志失败: {e}")


# 全局推送管理器实例
notifier_manager = NotifierManager()