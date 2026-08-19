"""视频监控调度器"""
import time
from datetime import datetime
from typing import List, Dict, Any
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.database import SessionLocal, Blogger, Video
from app.douyin_client import DouyinClient
from app.notifier.manager import notifier_manager
from app.config import get_config, load_config


class VideoMonitor:
    """视频监控器"""

    def __init__(self):
        self.scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
        self.client = DouyinClient(
            user_agent=get_config("douyin.user_agent"),
            timeout=get_config("douyin.request_timeout", 10),
            max_retry=get_config("douyin.max_retry", 3),
        )
        self.is_running = False
        self.job_id = "video_monitor"

    def start(self):
        """启动监控"""
        if self.is_running:
            return

        interval = get_config("scheduler.check_interval_minutes", 10)
        enable_at_startup = get_config("scheduler.enable_at_startup", True)

        # 添加定时任务
        self.scheduler.add_job(
            self.check_all_bloggers,
            trigger=IntervalTrigger(minutes=interval),
            id=self.job_id,
            replace_existing=True,
        )

        self.scheduler.start()
        self.is_running = True

        # 启动时立即执行一次
        if enable_at_startup:
            self.scheduler.add_job(
                self.check_all_bloggers,
                id="initial_check",
                replace_existing=True,
                max_instances=1,
            )

        print(f"[监控器] 已启动，检查间隔: {interval}分钟")

    def stop(self):
        """停止监控"""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
        self.is_running = False
        print("[监控器] 已停止")

    def restart(self):
        """重启监控"""
        self.stop()
        time.sleep(1)
        self.start()

    def update_interval(self, minutes: int):
        """更新检查间隔"""
        if self.scheduler.running:
            self.scheduler.reschedule_job(
                self.job_id,
                trigger=IntervalTrigger(minutes=minutes),
            )
            print(f"[监控器] 检查间隔已更新为: {minutes}分钟")

    def get_status(self) -> Dict[str, Any]:
        """获取监控状态"""
        job = self.scheduler.get_job(self.job_id)
        next_run_time = None
        if job and job.next_run_time:
            next_run_time = job.next_run_time.strftime("%Y-%m-%d %H:%M:%S")

        return {
            "running": self.is_running,
            "next_run_time": next_run_time,
            "interval_minutes": get_config("scheduler.check_interval_minutes", 10),
        }

    def check_all_bloggers(self):
        """检查所有启用的博主"""
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 开始检查博主新视频...")

        db = SessionLocal()
        try:
            # 获取所有启用监控的重要博主
            bloggers = db.query(Blogger).filter(
                Blogger.enabled == True,
                Blogger.is_important == True
            ).all()

            if not bloggers:
                print("[监控器] 没有需要监控的博主")
                return

            new_videos_count = 0
            for blogger in bloggers:
                try:
                    new_videos = self._check_blogger_videos(db, blogger)
                    new_videos_count += len(new_videos)
                    # 避免请求过快
                    time.sleep(2)
                except Exception as e:
                    print(f"[监控器] 检查博主 {blogger.nickname} 失败: {e}")

            print(f"[监控器] 检查完成，发现 {new_videos_count} 个新视频")

        except Exception as e:
            print(f"[监控器] 检查异常: {e}")
        finally:
            db.close()

    def _check_blogger_videos(self, db, blogger: Blogger) -> List[Dict[str, Any]]:
        """检查单个博主的新视频"""
        # 获取最新视频
        videos = self.client.get_user_videos(blogger.sec_uid, count=10)

        if not videos:
            print(f"[监控器] 无法获取博主 {blogger.nickname} 的视频")
            return []

        new_videos = []
        for video_data in videos:
            video_id = video_data["video_id"]

            # 检查是否已存在
            existing = db.query(Video).filter(Video.video_id == video_id).first()
            if existing:
                continue

            # 保存新视频
            video = Video(
                video_id=video_id,
                blogger_id=blogger.id,
                blogger_sec_uid=blogger.sec_uid,
                blogger_nickname=blogger.nickname,
                title=video_data.get("title", ""),
                description=video_data.get("desc", ""),
                cover_url=video_data.get("cover_url", ""),
                share_url=video_data.get("share_url", ""),
                create_time=video_data.get("create_time"),
                duration=video_data.get("duration", 0),
                is_pushed=False,
            )
            db.add(video)
            new_videos.append(video_data)

        # 更新博主最新视频信息
        if videos:
            latest = videos[0]
            blogger.latest_video_id = latest["video_id"]
            blogger.latest_video_title = latest.get("title", "")
            blogger.latest_video_time = latest.get("create_time")
            blogger.updated_at = datetime.now()

        db.commit()

        # 推送新视频通知
        for video_data in new_videos:
            self._push_new_video(blogger, video_data)
            # 更新视频推送状态
            video = db.query(Video).filter(
                Video.video_id == video_data["video_id"]
            ).first()
            if video:
                video.is_pushed = True
                video.pushed_at = datetime.now()
                video.push_channels = ",".join(notifier_manager.get_enabled_channels())
        db.commit()

        if new_videos:
            print(f"[监控器] 博主 {blogger.nickname} 发布了 {len(new_videos)} 个新视频")

        return new_videos

    def _push_new_video(self, blogger: Blogger, video_data: Dict[str, Any]):
        """推送新视频通知"""
        title = f"🎬 {blogger.nickname} 发布新视频啦！"

        # 格式化内容
        duration = video_data.get("duration", 0)
        duration_str = f"{duration // 60}:{duration % 60:02d}" if duration else "未知"

        content = f"""
**博主**：{blogger.nickname}
**标题**：{video_data.get('title', '无标题')}
**时长**：{duration_str}
**发布时间**：{video_data.get('create_time', datetime.now()).strftime('%Y-%m-%d %H:%M') if isinstance(video_data.get('create_time'), datetime) else '未知'}

[👉 点击观看视频]({video_data.get('share_url', '')})
        """.strip()

        # 发送推送
        results = notifier_manager.send_to_all(
            title=title,
            content=content,
            video_id=video_data["video_id"],
            url=video_data.get("share_url", ""),
        )

        success_count = sum(1 for v in results.values() if v)
        print(f"  [推送] 视频「{video_data.get('title', '')[:20]}...」"
              f"推送结果: {success_count}/{len(results)} 成功")


# 全局监控器实例
video_monitor = VideoMonitor()
