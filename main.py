"""抖音博主新视频推送监控 - 主应用入口"""
import os
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.api import router as api_router
from app.monitor import video_monitor
from app.config import get_config, load_config

# 初始化数据库
init_db()

app = FastAPI(
    title="抖音博主新视频监控",
    description="监控重要博主的新视频并实时推送通知",
    version="1.0.0",
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件
app.mount("/static", StaticFiles(directory="web/static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index():
    """管理界面首页"""
    with open("web/index.html", "r", encoding="utf-8") as f:
        return f.read()


# API路由
app.include_router(api_router)


@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    print("=" * 50)
    print("抖音博主新视频监控系统启动中...")
    print("=" * 50)

    # 启动监控
    enable_at_startup = get_config("scheduler.enable_at_startup", True)
    if enable_at_startup:
        video_monitor.start()
    else:
        print("[系统] 监控器未自动启动（配置中禁用）")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    print("[系统] 正在关闭...")
    video_monitor.stop()


if __name__ == "__main__":
    import uvicorn

    config = load_config()
    host = config.get("server", {}).get("host", "0.0.0.0")
    port = config.get("server", {}).get("port", 8080)

    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=False,
        log_level="info",
    )
