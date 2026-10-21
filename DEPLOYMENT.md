# GroupInfo Bot 部署指南

## 项目概述
这是一个Telegram bot，当被添加到群组时会自动显示群ID。采用Webhook模式，可以持续运行在云端。

## 功能
- ✅ 自动显示群组ID（当bot被添加到群时）
- ✅ `/groupid` 命令查询当前群ID
- ✅ `/start` 命令获取帮助信息

## 凭据配置与轮换

`BOT_TOKEN` 是必需环境变量。程序不再提供默认 Token；未设置或只有空白时会停止启动。

本仓库以前公开过 Token，必须先在官方 [@BotFather](https://t.me/BotFather) 撤销旧 Token，
再将新 Token 填入实际部署服务的 Secret/环境变量设置。仅删除文件中的 Token 不会使旧 Token 失效，
Git 历史和外部副本也可能仍包含旧值。更新环境变量后重启服务，核对 webhook 并验证机器人功能。

本地运行时，复制 `.env.example` 为 `.env`，由你在本地编辑器中填写新 Token，再加载环境变量：

```bash
cp .env.example .env
chmod 600 .env
# 在编辑器中填写 .env；不要把 Token 粘贴进命令行、聊天或提交记录。
set +x
set -a
. ./.env
set +a
```

`.env` 已被 Git 和 Docker 构建上下文忽略。不要使用 `git add -f` 强制加入它。
以下 curl 示例从标准输入读取配置，避免将含 Token 的 URL 写入进程参数；执行时保持 shell tracing 关闭。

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
   - `BOT_TOKEN`: 在平台的 Secret/环境变量中填写新 Token，禁止写入仓库
   - `PORT`: `5000` (Railway会自动处理)

#### 步骤3: 获取Webhook URL
1. Railway部署后会生成一个域名，如: `https://groupinfo-bot-prod.up.railway.app`
2. 在本地运行以下命令设置webhook：

```bash
curl --config - <<EOF
url = "https://api.telegram.org/bot${BOT_TOKEN}/setWebhook"
request = "POST"
data-urlencode = "url=https://groupinfo-bot-prod.up.railway.app/webhook"
EOF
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
     - `BOT_TOKEN`: 在平台的 Secret/环境变量中填写新 Token，禁止写入仓库

#### 步骤3: 设置Webhook
部署完成后，获取你的服务URL（如 `https://groupinfo-bot.onrender.com`）：

```bash
curl --config - <<EOF
url = "https://api.telegram.org/bot${BOT_TOKEN}/setWebhook"
request = "POST"
data-urlencode = "url=https://groupinfo-bot.onrender.com/webhook"
EOF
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
curl --config - <<EOF
url = "https://api.telegram.org/bot${BOT_TOKEN}/setWebhook"
request = "POST"
data-urlencode = "url=https://xxxx-xxxx-xxxx.ngrok.io/webhook"
EOF
```

## 验证Webhook设置

查看当前webhook配置：
```bash
curl --config - <<EOF
url = "https://api.telegram.org/bot${BOT_TOKEN}/getWebhookInfo"
EOF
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
1. Webhook是否正确设置：使用上文“验证Webhook设置”的命令检查。
2. 服务是否在线且运行
3. 检查服务日志是否有错误

### Q: 如何更新bot代码？
A:
- Railway/Render: 推送到GitHub，自动重新部署
- 本地修改 `groupInfo.py` 后重新推送

### Q: 如何移除webhook并改用轮询？
```bash
curl --config - <<EOF
url = "https://api.telegram.org/bot${BOT_TOKEN}/deleteWebhook"
request = "POST"
EOF
```

## 监控和维护

### 查看服务状态
```bash
curl https://your-domain.com/health
```

### 查看最近的webhook更新
```bash
curl --config - <<EOF
url = "https://api.telegram.org/bot${BOT_TOKEN}/getUpdates"
EOF
```

## 安全建议

1. 不要在代码中硬编码BOT_TOKEN，使用环境变量
2. 定期检查webhook日志
3. 使用HTTPS（所有云服务都支持）
4. 定期备份代码
