"""API路由模块"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from app.database import get_db, Blogger, Video, PushLog
from app.monitor import video_monitor
from app.notifier.manager import notifier_manager
from app.douyin_client import DouyinClient
from app.config import load_config, save_config, get_config

router = APIRouter(prefix="/api", tags=["API"])


# ============ Pydantic Models ============

class BloggerCreate(BaseModel):
    sec_uid: str
    is_important: bool = True
    enabled: bool = True


class BloggerUpdate(BaseModel):
    nickname: Optional[str] = None
    is_important: Optional[bool] = None
    enabled: Optional[bool] = None


class BloggerAddByUrl(BaseModel):
    share_url: str
    is_important: bool = True


class CheckNowRequest(BaseModel):
    blogger_id: Optional[int] = None


class TestNotifyRequest(BaseModel):
    channel: str


# ============ Blogger APIs ============

@router.get("/bloggers")
def get_bloggers(db: Session = Depends(get_db)):
    """获取博主列表"""
    bloggers = db.query(Blogger).order_by(Blogger.is_important.desc(), Blogger.id.desc()).all()
    return {
        "code": 0,
        "data": [
            {
                "id": b.id,
                "sec_uid": b.sec_uid,
                "nickname": b.nickname,
                "avatar": b.avatar,
                "signature": b.signature,
                "is_important": b.is_important,
                "enabled": b.enabled,
                "latest_video_id": b.latest_video_id,
                "latest_video_title": b.latest_video_title,
                "latest_video_time": b.latest_video_time.strftime("%Y-%m-%d %H:%M:%S") if b.latest_video_time else None,
                "created_at": b.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            }
            for b in bloggers
        ]
    }


@router.post("/bloggers")
def add_blogger(data: BloggerCreate, db: Session = Depends(get_db)):
    """添加博主"""
    # 检查是否已存在
    existing = db.query(Blogger).filter(Blogger.sec_uid == data.sec_uid).first()
    if existing:
        return {"code": 1, "msg": "该博主已存在"}

    # 获取用户信息
    client = DouyinClient()
    user_info = client.get_user_info(data.sec_uid)

    if not user_info:
        # 即使获取信息失败也添加，只是信息不全
        blogger = Blogger(
            sec_uid=data.sec_uid,
            nickname="未知博主",
            is_important=data.is_important,
            enabled=data.enabled,
        )
    else:
        blogger = Blogger(
            sec_uid=data.sec_uid,
            nickname=user_info.get("nickname", "未知博主"),
            avatar=user_info.get("avatar", ""),
            signature=user_info.get("signature", ""),
            is_important=data.is_important,
            enabled=data.enabled,
        )

    db.add(blogger)
    db.commit()
    db.refresh(blogger)

    return {"code": 0, "msg": "添加成功", "data": {"id": blogger.id}}


@router.post("/bloggers/add-by-url")
def add_blogger_by_url(data: BloggerAddByUrl, db: Session = Depends(get_db)):
    """通过分享链接添加博主"""
    client = DouyinClient()
    sec_uid = client.get_sec_uid_from_share_url(data.share_url)

    if not sec_uid:
        return {"code": 1, "msg": "无法从链接中提取博主信息，请检查链接是否正确"}

    # 检查是否已存在
    existing = db.query(Blogger).filter(Blogger.sec_uid == sec_uid).first()
    if existing:
        return {"code": 1, "msg": "该博主已存在"}

    # 获取用户信息
    user_info = client.get_user_info(sec_uid)

    blogger = Blogger(
        sec_uid=sec_uid,
        nickname=user_info.get("nickname", "未知博主") if user_info else "未知博主",
        avatar=user_info.get("avatar", "") if user_info else "",
        signature=user_info.get("signature", "") if user_info else "",
        is_important=data.is_important,
        enabled=True,
    )

    db.add(blogger)
    db.commit()
    db.refresh(blogger)

    return {"code": 0, "msg": "添加成功", "data": {"id": blogger.id, "sec_uid": sec_uid}}


@router.put("/bloggers/{blogger_id}")
def update_blogger(blogger_id: int, data: BloggerUpdate, db: Session = Depends(get_db)):
    """更新博主信息"""
    blogger = db.query(Blogger).filter(Blogger.id == blogger_id).first()
    if not blogger:
        return {"code": 1, "msg": "博主不存在"}

    if data.nickname is not None:
        blogger.nickname = data.nickname
    if data.is_important is not None:
        blogger.is_important = data.is_important
    if data.enabled is not None:
        blogger.enabled = data.enabled

    blogger.updated_at = datetime.now()
    db.commit()

    return {"code": 0, "msg": "更新成功"}


@router.delete("/bloggers/{blogger_id}")
def delete_blogger(blogger_id: int, db: Session = Depends(get_db)):
    """删除博主"""
    blogger = db.query(Blogger).filter(Blogger.id == blogger_id).first()
    if not blogger:
        return {"code": 1, "msg": "博主不存在"}

    db.delete(blogger)
    # 同时删除相关视频记录
    db.query(Video).filter(Video.blogger_id == blogger_id).delete()
    db.commit()

    return {"code": 0, "msg": "删除成功"}


@router.post("/bloggers/{blogger_id}/refresh")
def refresh_blogger(blogger_id: int, db: Session = Depends(get_db)):
    """刷新博主信息"""
    blogger = db.query(Blogger).filter(Blogger.id == blogger_id).first()
    if not blogger:
        return {"code": 1, "msg": "博主不存在"}

    client = DouyinClient()
    user_info = client.get_user_info(blogger.sec_uid)

    if user_info:
        blogger.nickname = user_info.get("nickname", blogger.nickname)
        blogger.avatar = user_info.get("avatar", blogger.avatar)
        blogger.signature = user_info.get("signature", blogger.signature)
        blogger.updated_at = datetime.now()
        db.commit()
        return {"code": 0, "msg": "刷新成功"}
    else:
        return {"code": 1, "msg": "刷新失败，无法获取博主信息"}


# ============ Video APIs ============

@router.get("/videos")
def get_videos(blogger_id: Optional[int] = None, page: int = 1, page_size: int = 20,
               db: Session = Depends(get_db)):
    """获取视频列表"""
    query = db.query(Video)

    if blogger_id:
        query = query.filter(Video.blogger_id == blogger_id)

    total = query.count()
    videos = query.order_by(Video.create_time.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    return {
        "code": 0,
        "data": {
            "total": total,
            "page": page,
            "page_size": page_size,
            "list": [
                {
                    "id": v.id,
                    "video_id": v.video_id,
                    "blogger_nickname": v.blogger_nickname,
                    "title": v.title,
                    "cover_url": v.cover_url,
                    "share_url": v.share_url,
                    "create_time": v.create_time.strftime("%Y-%m-%d %H:%M:%S") if v.create_time else None,
                    "duration": v.duration,
                    "is_pushed": v.is_pushed,
                    "pushed_at": v.pushed_at.strftime("%Y-%m-%d %H:%M:%S") if v.pushed_at else None,
                }
                for v in videos
            ]
        }
    }


# ============ Monitor APIs ============

@router.get("/monitor/status")
def get_monitor_status():
    """获取监控状态"""
    status = video_monitor.get_status()
    return {"code": 0, "data": status}


@router.post("/monitor/start")
def start_monitor():
    """启动监控"""
    video_monitor.start()
    return {"code": 0, "msg": "监控已启动"}


@router.post("/monitor/stop")
def stop_monitor():
    """停止监控"""
    video_monitor.stop()
    return {"code": 0, "msg": "监控已停止"}


@router.post("/monitor/check-now")
def check_now(data: CheckNowRequest = None):
    """立即检查"""
    if data and data.blogger_id:
        video_monitor.check_all_bloggers()
    else:
        video_monitor.check_all_bloggers()
    return {"code": 0, "msg": "检查完成"}


# ============ Notifier APIs ============

@router.get("/notifier/channels")
def get_notifier_channels():
    """获取推送渠道列表"""
    channels = notifier_manager.get_channels()
    return {"code": 0, "data": channels}


@router.post("/notifier/test")
def test_notifier(data: TestNotifyRequest):
    """测试推送渠道"""
    success, msg = notifier_manager.test_channel(data.channel)
    return {"code": 0 if success else 1, "msg": msg}


@router.get("/notifier/config")
def get_notifier_config():
    """获取推送配置"""
    config = load_config()
    return {"code": 0, "data": config.get("notifier", {})}


@router.put("/notifier/config")
def update_notifier_config(config_data: dict):
    """更新推送配置"""
    config = load_config()
    config["notifier"] = config_data
    save_config(config)
    # 重新加载推送管理器
    notifier_manager.reload()
    return {"code": 0, "msg": "配置已更新"}


# ============ System Config APIs ============

@router.get("/config")
def get_system_config():
    """获取系统配置"""
    config = load_config()
    safe_config = {
        "server": {
            "host": config.get("server", {}).get("host", "0.0.0.0"),
            "port": config.get("server", {}).get("port", 8080),
        },
        "scheduler": config.get("scheduler", {}),
        "douyin": config.get("douyin", {}),
    }
    return {"code": 0, "data": safe_config}


@router.put("/config/scheduler")
def update_scheduler_config(data: dict):
    """更新调度器配置"""
    config = load_config()
    if "scheduler" not in config:
        config["scheduler"] = {}
    config["scheduler"].update(data)
    save_config(config)

    if video_monitor.is_running and "check_interval_minutes" in data:
        video_monitor.update_interval(data["check_interval_minutes"])

    return {"code": 0, "msg": "配置已更新"}


# ============ Push Log APIs ============

@router.get("/push-logs")
def get_push_logs(page: int = 1, page_size: int = 20, db: Session = Depends(get_db)):
    """获取推送日志"""
    total = db.query(PushLog).count()
    logs = db.query(PushLog).order_by(PushLog.created_at.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    return {
        "code": 0,
        "data": {
            "total": total,
            "page": page,
            "page_size": page_size,
            "list": [
                {
                    "id": l.id,
                    "video_id": l.video_id,
                    "channel": l.channel,
                    "title": l.title,
                    "success": l.success,
                    "error_msg": l.error_msg,
                    "created_at": l.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                }
                for l in logs
            ]
        }
    }