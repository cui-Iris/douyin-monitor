"""推送通知基类"""
from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseNotifier(ABC):
    """推送通知基类"""

    name: str = "base"

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.enabled = config.get("enabled", False)

    @abstractmethod
    def send(self, title: str, content: str, **kwargs) -> bool:
        """
        发送推送通知

        Args:
            title: 通知标题
            content: 通知内容（支持Markdown）
            **kwargs: 其他参数

        Returns:
            是否发送成功
        """
        pass

    def test(self) -> tuple[bool, str]:
        """
        测试推送通道

        Returns:
            (是否成功, 消息)
        """
        try:
            success = self.send(
                title="🔔 推送测试",
                content="这是一条测试消息，如果你看到了它，说明推送通道配置成功！\n\n来自：抖音博主新视频监控"
            )
            if success:
                return True, "测试成功"
            return False, "发送失败"
        except Exception as e:
            return False, str(e)