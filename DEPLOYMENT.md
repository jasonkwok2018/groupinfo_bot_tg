# GroupInfo Bot 部署指南

## 项目概述
这是一个Telegram bot，当被添加到群组时会自动显示群ID。采用Webhook模式，可以持续运行在云端。

## 功能
- ✅ 自动显示群组ID（当bot被添加到群时）
- ✅ `/groupid` 命令查询当前群ID
- ✅ `/start` 命令获取帮助信息

## 部署选项

### 选项1: Railway.app (推荐，简单快速)

#### 步骤1: 准备项目
```bash
cd /Users/jason/my_projects/groupinfo_bot_tg
git init
git add .
git commit -m "Initial commit"
```

#### 步骤2: 部署到Railway
1. 访问 https://railway.app
2. 使用GitHub账号登录
3. 点击 "New Project" → "Deploy from GitHub"
4. 连接你的GitHub仓库
5. 选择这个项目
6. 在环境变量中设置：
   - `BOT_TOKEN`: `5672103389:AAHoMjP10573orh48XNGaCZrEf6I5kukKM0`
   - `PORT`: `5000` (Railway会自动处理)

#### 步骤3: 获取Webhook URL
1. Railway部署后会生成一个域名，如: `https://groupinfo-bot-prod.up.railway.app`
2. 在本地运行以下命令设置webhook：

```bash
curl -X POST https://api.telegram.org/bot5672103389:AAHoMjP10573orh48XNGaCZrEf6I5kukKM0/setWebhook \
  -d "url=https://groupinfo-bot-prod.up.railway.app/webhook"
```

### 选项2: Render.com (免费，稳定)

#### 步骤1: 推送到GitHub
```bash
cd /Users/jason/my_projects/groupinfo_bot_tg
git init
git add .
git commit -m "Initial commit"
git push origin main
```

#### 步骤2: 在Render创建服务
1. 访问 https://render.com
2. 点击 "New +" → "Web Service"
3. 连接GitHub仓库
4. 配置：
   - Name: `groupinfo-bot`
   - Runtime: `Python 3.11`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn groupInfo:app`
   - Environment Variables:
     - `BOT_TOKEN`: `5672103389:AAHoMjP10573orh48XNGaCZrEf6I5kukKM0`

#### 步骤3: 设置Webhook
部署完成后，获取你的服务URL（如 `https://groupinfo-bot.onrender.com`）：

```bash
curl -X POST https://api.telegram.org/bot5672103389:AAHoMjP10573orh48XNGaCZrEf6I5kukKM0/setWebhook \
  -d "url=https://groupinfo-bot.onrender.com/webhook"
```

### 选项3: PythonAnywhere (免费+付费)

1. 访问 https://www.pythonanywhere.com
2. 注册免费账号
3. 上传项目文件
4. 创建Web App (选择Flask + Python 3.11)
5. 在Web App配置中：
   - 设置WSGI配置文件指向 `groupInfo.py`
   - 添加环境变量 `BOT_TOKEN`
6. 设置Webhook URL

## 本地测试

### 安装依赖
```bash
pip install -r requirements.txt
```

### 运行本地服务
```bash
python groupInfo.py
```

服务会在 `http://localhost:5000` 启动。

### 测试Webhook（使用ngrok暴露本地端口）
```bash
# 安装ngrok
brew install ngrok

# 启动ngrok
ngrok http 5000

# 会获得一个公网URL，如: https://xxxx-xxxx-xxxx.ngrok.io
# 设置webhook：
curl -X POST https://api.telegram.org/bot5672103389:AAHoMjP10573orh48XNGaCZrEf6I5kukKM0/setWebhook \
  -d "url=https://xxxx-xxxx-xxxx.ngrok.io/webhook"
```

## 验证Webhook设置

查看当前webhook配置：
```bash
curl https://api.telegram.org/bot5672103389:AAHoMjP10573orh48XNGaCZrEf6I5kukKM0/getWebhookInfo
```

应该返回类似的信息：
```json
{
  "ok": true,
  "result": {
    "url": "https://your-domain.com/webhook",
    "has_custom_certificate": false,
    "pending_update_count": 0,
    "last_error_date": null
  }
}
```

## 使用机器人

1. 在Telegram中搜索 `@firewheel_bot`
2. 点击 "Start" 或发送 `/start` 命令
3. 邀请bot加入你的群组
4. Bot会自动发送该群的ID

也可以在群组中使用 `/groupid` 命令获取群ID。

## 常见问题

### Q: 为什么bot没有响应？
A: 检查以下几点：
1. Webhook是否正确设置：`curl https://api.telegram.org/bot{TOKEN}/getWebhookInfo`
2. 服务是否在线且运行
3. 检查服务日志是否有错误

### Q: 如何更新bot代码？
A:
- Railway/Render: 推送到GitHub，自动重新部署
- 本地修改 `groupInfo.py` 后重新推送

### Q: 如何移除webhook并改用轮询？
```bash
curl -X POST https://api.telegram.org/bot{TOKEN}/deleteWebhook
```

## 监控和维护

### 查看服务状态
```bash
curl https://your-domain.com/health
```

### 查看最近的webhook更新
```bash
curl https://api.telegram.org/bot{TOKEN}/getUpdates
```

## 安全建议

1. 不要在代码中硬编码BOT_TOKEN，使用环境变量
2. 定期检查webhook日志
3. 使用HTTPS（所有云服务都支持）
4. 定期备份代码
