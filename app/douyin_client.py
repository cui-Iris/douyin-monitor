"""抖音API客户端模块

通过抖音网页版公开接口获取博主信息和视频列表
"""
import re
import time
import hashlib
import requests
from typing import List, Dict, Any, Optional
from datetime import datetime


class DouyinClient:
    """抖音网页版API客户端"""

    BASE_URL = "https://www.douyin.com"
    AWEME_URL = "https://www.iesdouyin.com/web/api/v2/aweme/post/"

    def __init__(self, user_agent: str = None, timeout: int = 10, max_retry: int = 3):
        self.timeout = timeout
        self.max_retry = max_retry
        self.user_agent = user_agent or (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": self.user_agent,
            "Referer": self.BASE_URL,
            "Accept-Language": "zh-CN,zh;q=0.9",
        })
        # 获取必要的cookie
        self._init_cookies()

    def _init_cookies(self):
        """初始化cookies"""
        try:
            self.session.get(self.BASE_URL, timeout=self.timeout)
        except Exception:
            pass

    def _get_ms_token(self) -> str:
        """生成msToken（简单模拟）"""
        chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
        import random
        return ''.join(random.choice(chars) for _ in range(128))

    def _get_x_bogus(self, url_path: str, params: str = "") -> str:
        """生成X-Bogus签名（简化版本，实际需要JS逆向）"""
        # 注意：这是一个简化的占位实现
        # 实际使用中可能需要调用JS引擎执行抖音的签名算法
        # 对于个人使用的低频访问，直接请求有时也能返回数据
        return ""

    def get_user_info(self, sec_uid: str) -> Optional[Dict[str, Any]]:
        """
        获取用户信息

        Args:
            sec_uid: 用户的sec_uid

        Returns:
            用户信息字典
        """
        url = f"{self.BASE_URL}/aweme/v1/web/user/profile/other/"
        params = {
            "sec_user_id": sec_uid,
            "publish_video_strategy_type": 2,
            "source": "channel_pc_web",
            "pc_client_type": 1,
            "version_code": "170400",
            "version_name": "17.4.0",
            "cookie_enabled": "true",
            "screen_width": 1920,
            "screen_height": 1080,
            "browser_language": "zh-CN",
            "browser_platform": "Win32",
            "browser_name": "Chrome",
            "browser_version": "120.0.0.0",
            "browser_online": "true",
            "engine_name": "Blink",
            "engine_version": "120.0.0.0",
            "os_name": "Windows",
            "os_version": "10",
            "cpu_core_num": 8,
            "device_memory": 8,
            "platform": "PC",
            "downlink": 10,
            "effective_type": "4g",
            "round_trip_time": 50,
            "webid": self._get_web_id(),
            "msToken": self._get_ms_token(),
        }

        for attempt in range(self.max_retry):
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
                data = resp.json()
                if data.get("status_code") == 0:
                    user = data.get("user", {})
                    return {
                        "sec_uid": user.get("sec_uid", sec_uid),
                        "nickname": user.get("nickname", ""),
                        "avatar": user.get("avatar_thumb", {}).get("url_list", [""])[0],
                        "signature": user.get("signature", ""),
                        "total_favorited": user.get("total_favorited", 0),
                        "follower_count": user.get("follower_count", 0),
                        "following_count": user.get("following_count", 0),
                        "aweme_count": user.get("aweme_count", 0),
                    }
            except Exception as e:
                if attempt == self.max_retry - 1:
                    print(f"获取用户信息失败: {e}")
                time.sleep(1)
        return None

    def get_user_videos(self, sec_uid: str, count: int = 20, max_cursor: int = 0) -> List[Dict[str, Any]]:
        """
        获取用户发布的视频列表

        Args:
            sec_uid: 用户的sec_uid
            count: 获取数量
            max_cursor: 分页游标

        Returns:
            视频列表
        """
        url = f"{self.BASE_URL}/aweme/v1/web/aweme/post/"
        params = {
            "sec_user_id": sec_uid,
            "count": count,
            "max_cursor": max_cursor,
            "locate_item_id": "",
            "locate_query": False,
            "show_live_replay_strategy": 1,
            "need_time_list": 1,
            "time_list_query": 0,
            "whale_cut_token": "",
            "cut_version": 1,
            "rcFT": "",
            "publish_video_strategy_type": 2,
            "source": "channel_pc_web",
            "pc_client_type": 1,
            "version_code": "170400",
            "version_name": "17.4.0",
            "cookie_enabled": "true",
            "screen_width": 1920,
            "screen_height": 1080,
            "browser_language": "zh-CN",
            "browser_platform": "Win32",
            "browser_name": "Chrome",
            "browser_version": "120.0.0.0",
            "browser_online": "true",
            "engine_name": "Blink",
            "engine_version": "120.0.0.0",
            "os_name": "Windows",
            "os_version": "10",
            "cpu_core_num": 8,
            "device_memory": 8,
            "platform": "PC",
            "downlink": 10,
            "effective_type": "4g",
            "round_trip_time": 50,
            "webid": self._get_web_id(),
            "msToken": self._get_ms_token(),
        }

        for attempt in range(self.max_retry):
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
                data = resp.json()
                if data.get("status_code") == 0:
                    aweme_list = data.get("aweme_list", [])
                    videos = []
                    for aweme in aweme_list:
                        video = self._parse_aweme(aweme)
                        if video:
                            videos.append(video)
                    return videos
            except Exception as e:
                if attempt == self.max_retry - 1:
                    print(f"获取视频列表失败: {e}")
                time.sleep(1)
        return []

    def _parse_aweme(self, aweme: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """解析aweme数据"""
        try:
            aweme_id = aweme.get("aweme_id", "")
            if not aweme_id:
                return None

            author = aweme.get("author", {})
            video = aweme.get("video", {})
            statistics = aweme.get("statistics", {})

            # 获取封面图
            cover_url = ""
            if video.get("cover"):
                url_list = video["cover"].get("url_list", [])
                if url_list:
                    cover_url = url_list[0]
            elif aweme.get("video"):
                # 尝试其他封面字段
                origin_cover = video.get("origin_cover", {})
                url_list = origin_cover.get("url_list", [])
                if url_list:
                    cover_url = url_list[0]

            # 获取分享链接
            share_url = aweme.get("share_url", "")
            if not share_url:
                share_url = f"https://www.douyin.com/video/{aweme_id}"

            # 创建时间
            create_time = aweme.get("create_time", 0)
            if create_time:
                create_time = datetime.fromtimestamp(create_time)

            return {
                "video_id": aweme_id,
                "desc": aweme.get("desc", ""),
                "title": aweme.get("desc", "")[:50] if aweme.get("desc") else "无标题",
                "author_sec_uid": author.get("sec_uid", ""),
                "author_nickname": author.get("nickname", ""),
                "author_avatar": author.get("avatar_thumb", {}).get("url_list", [""])[0],
                "cover_url": cover_url,
                "share_url": share_url,
                "create_time": create_time,
                "duration": video.get("duration", 0) // 1000 if video.get("duration") else 0,
                "digg_count": statistics.get("digg_count", 0),
                "comment_count": statistics.get("comment_count", 0),
                "share_count": statistics.get("share_count", 0),
                "play_count": statistics.get("play_count", 0),
            }
        except Exception as e:
            print(f"解析视频数据失败: {e}")
            return None

    def _get_web_id(self) -> str:
        """生成webid"""
        import random
        return str(int(time.time() * 1000)) + str(random.randint(100, 999))

    def search_user(self, keyword: str) -> List[Dict[str, Any]]:
        """
        搜索用户（备用方法）

        Args:
            keyword: 搜索关键词

        Returns:
            用户列表
        """
        # 注意：搜索接口需要更复杂的签名验证
        # 这里提供一个简化版本，可能无法正常工作
        url = f"{self.BASE_URL}/aweme/v1/web/general/search/single/"
        params = {
            "keyword": keyword,
            "count": 10,
            "offset": 0,
            "source": "channel_pc_web",
            "search_channel": "aweme_video_web",
            "sort_type": 0,
            "publish_time": 0,
            "pc_client_type": 1,
            "webid": self._get_web_id(),
            "msToken": self._get_ms_token(),
        }

        try:
            resp = self.session.get(url, params=params, timeout=self.timeout)
            data = resp.json()
            if data.get("status_code") == 0:
                users = []
                for item in data.get("user_list", []):
                    user_info = item.get("user_info", {})
                    users.append({
                        "sec_uid": user_info.get("sec_uid", ""),
                        "nickname": user_info.get("nickname", ""),
                        "avatar": user_info.get("avatar_thumb", {}).get("url_list", [""])[0],
                        "signature": user_info.get("signature", ""),
                        "follower_count": user_info.get("follower_count", 0),
                    })
                return users
        except Exception as e:
            print(f"搜索用户失败: {e}")
        return []

    def get_sec_uid_from_share_url(self, share_url: str) -> Optional[str]:
        """
        从分享链接中提取sec_uid

        Args:
            share_url: 分享链接

        Returns:
            sec_uid
        """
        try:
            # 处理短链接，跟随重定向
            resp = self.session.get(share_url, timeout=self.timeout, allow_redirects=True)
            final_url = resp.url

            # 从URL中提取sec_uid
            # 格式1: https://www.douyin.com/user/MS4wLjABAAAA...
            match = re.search(r'/user/([A-Za-z0-9_\-]+)', final_url)
            if match:
                return match.group(1)

            # 格式2: 从页面中提取
            match = re.search(r'sec_uid["\s:]+["\']([A-Za-z0-9_\-]+)["\']', resp.text)
            if match:
                return match.group(1)

            # 格式3: 从__NEXT_DATA__中提取
            match = re.search(r'"secUid":"([A-Za-z0-9_\-]+)"', resp.text)
            if match:
                return match.group(1)

        except Exception as e:
            print(f"解析分享链接失败: {e}")
        return None
