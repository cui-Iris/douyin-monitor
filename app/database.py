"""数据库模块"""
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

DB_PATH = os.environ.get("DB_PATH", "data/douyin_monitor.db")
DB_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Blogger(Base):
    """博主表"""
    __tablename__ = "bloggers"

    id = Column(Integer, primary_key=True, index=True)
    sec_uid = Column(String(255), unique=True, index=True, comment="抖音用户sec_uid")
    nickname = Column(String(255), comment="博主昵称")
    avatar = Column(String(500), comment="头像URL")
    signature = Column(String(500), comment="简介")
    is_important = Column(Boolean, default=True, comment="是否为重要博主")
    enabled = Column(Boolean, default=True, comment="是否启用监控")
    latest_video_id = Column(String(255), comment="最新视频ID")
    latest_video_title = Column(String(500), comment="最新视频标题")
    latest_video_time = Column(DateTime, comment="最新视频发布时间")
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)


class Video(Base):
    """视频记录表"""
    __tablename__ = "videos"

    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(String(255), unique=True, index=True, comment="视频ID")
    blogger_id = Column(Integer, index=True, comment="博主ID")
    blogger_sec_uid = Column(String(255), index=True, comment="博主sec_uid")
    blogger_nickname = Column(String(255), comment="博主昵称")
    title = Column(String(500), comment="视频标题")
    description = Column(Text, comment="视频描述")
    cover_url = Column(String(500), comment="封面URL")
    video_url = Column(String(500), comment="视频链接")
    share_url = Column(String(500), comment="分享链接")
    create_time = Column(DateTime, comment="发布时间")
    duration = Column(Integer, comment="视频时长(秒)")
    is_pushed = Column(Boolean, default=False, comment="是否已推送")
    pushed_at = Column(DateTime, comment="推送时间")
    push_channels = Column(String(500), comment="推送渠道")
    created_at = Column(DateTime, default=datetime.now)


class PushLog(Base):
    """推送日志表"""
    __tablename__ = "push_logs"

    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(String(255), index=True, comment="视频ID")
    channel = Column(String(50), comment="推送渠道")
    title = Column(String(500), comment="推送标题")
    content = Column(Text, comment="推送内容")
    success = Column(Boolean, default=False, comment="是否成功")
    error_msg = Column(String(500), comment="错误信息")
    created_at = Column(DateTime, default=datetime.now)


def init_db():
    """初始化数据库"""
    import os
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    Base.metadata.create_all(bind=engine)


def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
