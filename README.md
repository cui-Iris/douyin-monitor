# 抖音博主新视频监控系统

自动监控你关注的重要抖音博主，发布新视频时第一时间推送到你的手机/电脑。

## ✨ 功能特点

- 🎬 **博主监控**：添加你关注的博主，设置为"重要博主"即可开启监控
- 🔔 **多渠道推送**：支持 Server酱、PushPlus、企业微信、飞书、Bark、Telegram 等多种推送渠道
- ⏰ **定时轮询**：可自定义检查间隔，及时发现新视频
- 🌐 **Web管理界面**：简洁美观的管理后台，可视化配置
- 📊 **推送日志**：完整记录每次推送状态，便于排查问题
- 🐳 **Docker部署**：一键部署，轻松上手

## 🚀 快速开始

### 方式一：Docker 部署（推荐）

```bash
# 克隆项目
git clone https://github.com/cui-Iris/douyin-monitor.git
cd douyin-monitor

# 复制配置文件
cp config.example.json config.json

# 启动服务
docker-compose up -d
```

访问 `http://localhost:8080` 即可打开管理界面。

### 方式二：本地运行

```bash
# 克隆项目
git clone https://github.com/cui-Iris/douyin-monitor.git
cd douyin-monitor

# 安装依赖
pip install -r requirements.txt

# 复制配置文件
cp config.example.json config.json

# 启动服务
python main.py
```

## 📱 推送渠道配置

### 1. Server酱（推荐微信用户）

1. 访问 [Server酱官网](https://sct.ftqq.com/) 注册账号
2. 获取 SendKey
3. 在管理后台 → 推送配置 → Server酱 → 配置 → 填入 SendKey
4. 启用渠道，点击测试验证

### 2. PushPlus

1. 访问 [PushPlus官网](https://www.pushplus.plus/) 注册
2. 获取 Token
3. 在管理后台配置并启用

### 3. 企业微信机器人

1. 在企业微信群中添加"群机器人"
2. 复制 Webhook 地址
3. 在管理后台配置并启用

### 4. 飞书机器人

1. 在飞书群中添加"自定义机器人"
2. 复制 Webhook 地址
3. 在管理后台配置并启用

### 5. Bark（iOS 用户推荐）

1. 在 App Store 下载 Bark
2. 打开 App 获取设备 Key
3. 在管理后台配置并启用

### 6. Telegram Bot

1. 在 Telegram 中联系 @BotFather 创建机器人
2. 获取 Bot Token
3. 获取你的 Chat ID（可通过 @userinfobot 获取）
4. 在管理后台配置并启用

## 🎯 使用说明

### 添加博主

有两种方式添加博主：

**方式一：通过分享链接（推荐）**
1. 打开抖音 App，进入博主主页
2. 点击右上角分享按钮，选择"复制链接"
3. 在管理后台 → 博主管理 → 添加博主 → 通过分享链接
4. 粘贴链接，点击添加

**方式二：通过 sec_uid**
1. 获取博主的 sec_uid
2. 在管理后台 → 博主管理 → 添加博主 → 通过 sec_uid
3. 输入 sec_uid，点击添加

> **重要博主**：添加后默认设为重要博主，只有重要博主发布新视频时才会推送通知。你可以随时在博主列表中调整。

### 监控设置

在"系统设置"页面可以调整：
- **检查间隔**：多久检查一次博主是否发布新视频（建议 5-30 分钟）
- **启动时自动开始监控**：服务启动后是否自动开始监控

## 📁 项目结构

```
douyin-monitor/
├── app/
│   ├── __init__.py
│   ├── config.py          # 配置管理
│   ├── database.py        # 数据库模型
│   ├── douyin_client.py   # 抖音API客户端
│   ├── monitor.py         # 视频监控调度器
│   ├── api.py             # API接口
│   └── notifier/          # 推送模块
│       ├── __init__.py
│       ├── base.py        # 推送基类
│       ├── manager.py     # 推送管理器
│       ├── serverchan.py  # Server酱
│       ├── pushplus.py    # PushPlus
│       ├── wecom.py       # 企业微信
│       ├── feishu.py      # 飞书
│       ├── bark.py        # Bark
│       └── telegram.py    # Telegram
├── web/
│   ├── index.html         # 管理界面
│   └── static/
│       ├── style.css      # 样式
│       └── app.js         # 前端逻辑
├── data/                  # 数据目录
├── main.py                # 主入口
├── requirements.txt       # Python依赖
├── config.example.json    # 示例配置
├── Dockerfile             # Docker配置
├── docker-compose.yml     # Docker Compose配置
└── README.md              # 说明文档
```

## ⚙️ 配置说明

完整配置文件 `config.json` 结构：

```json
{
  "server": {
    "host": "0.0.0.0",
    "port": 8080,
    "password": "admin123"
  },
  "scheduler": {
    "check_interval_minutes": 10,
    "enable_at_startup": true
  },
  "douyin": {
    "request_timeout": 10,
    "max_retry": 3,
    "user_agent": "Mozilla/5.0 ..."
  },
  "notifier": {
    "default_channels": ["serverchan"],
    "serverchan": {
      "enabled": false,
      "send_key": ""
    },
    "pushplus": {
      "enabled": false,
      "token": ""
    },
    "wecom": {
      "enabled": false,
      "webhook_url": ""
    },
    "feishu": {
      "enabled": false,
      "webhook_url": ""
    },
    "bark": {
      "enabled": false,
      "server_url": "https://api.day.app",
      "device_key": ""
    },
    "telegram": {
      "enabled": false,
      "bot_token": "",
      "chat_id": ""
    }
  }
}
```

## ⚠️ 注意事项

1. **频率控制**：建议检查间隔不低于 5 分钟，避免请求过于频繁
2. **数据来源**：本项目通过抖音网页版公开接口获取数据，可能存在不稳定的情况
3. **合规使用**：请遵守抖音平台相关规定，仅用于个人学习和使用
4. **签名问题**：抖音接口有签名验证机制，如遇获取失败可尝试更新 Cookie 或降低频率

## 🔧 常见问题

### Q: 为什么添加博主后获取不到信息？
A: 可能是抖音接口的签名验证问题。可以尝试：
- 刷新博主信息
- 检查网络连接
- 降低检查频率

### Q: 推送收不到怎么办？
A: 
1. 确认推送渠道配置正确
2. 在推送配置页面点击"测试"按钮验证
3. 查看推送日志确认是否发送成功
4. 检查是否被拦截或进入垃圾箱

### Q: 可以监控多少个博主？
A: 理论上没有限制，但博主越多，检查一轮需要的时间越长，建议根据实际情况调整检查间隔。

## 📄 License

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！
