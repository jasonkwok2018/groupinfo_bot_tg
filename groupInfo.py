import os
import logging
from flask import Flask, request
import requests

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 初始化Flask应用
app = Flask(__name__)

# Bot配置
BOT_TOKEN = os.environ.get('BOT_TOKEN', '').strip()
if not BOT_TOKEN:
    raise RuntimeError('BOT_TOKEN must be set in the environment')
BOT_API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

# Webhook路径
WEBHOOK_PATH = "/webhook"


def send_message(chat_id, text):
    """发送消息到Telegram"""
    url = f"{BOT_API_URL}/sendMessage"
    data = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }
    try:
        response = requests.post(url, json=data, timeout=10)
        response.raise_for_status()
        return True
    except Exception as e:
        # Telegram request errors can contain the token-bearing URL.
        logger.error("发送消息失败 (%s)", type(e).__name__)
        return False


def handle_my_chat_member(update):
    """处理bot被添加到群组或被移除的事件"""
    my_chat_member = update.get('my_chat_member', {})
    chat = my_chat_member.get('chat', {})
    new_chat_member = my_chat_member.get('new_chat_member', {})

    chat_id = chat.get('id')
    chat_title = chat.get('title', 'Unknown')
    status = new_chat_member.get('status')

    # 如果bot被添加到群组
    if status == 'member':
        message = f"<b>群ID获取成功!</b>\n\n群名称: {chat_title}\n群ID: <code>{chat_id}</code>"
        send_message(chat_id, message)
        logger.info(f"Bot被添加到群组: {chat_title} (ID: {chat_id})")


def handle_message(update):
    """处理普通消息"""
    message = update.get('message', {})
    chat_id = message.get('chat', {}).get('id')
    text = message.get('text', '')

    if text == '/start':
        send_message(chat_id, "👋 欢迎使用群ID查询Bot！\n\n请将我添加到任何群组，我会自动显示该群的ID。")
    elif text == '/groupid':
        chat = message.get('chat', {})
        chat_title = chat.get('title', '私聊')
        message_text = f"当前群/私聊信息:\n群名称: {chat_title}\nID: <code>{chat.get('id')}</code>"
        send_message(chat_id, message_text)


@app.route(WEBHOOK_PATH, methods=['POST'])
def webhook():
    """Webhook端点"""
    try:
        update = request.get_json()

        if not update:
            return {'ok': True}

        logger.info(f"收到更新: {update}")

        # 处理bot被添加到群组的事件
        if 'my_chat_member' in update:
            handle_my_chat_member(update)

        # 处理普通消息
        elif 'message' in update:
            handle_message(update)

        return {'ok': True}

    except Exception as e:
        logger.error(f"处理更新时出错: {e}")
        return {'ok': False, 'error': str(e)}, 500


@app.route('/health', methods=['GET'])
def health():
    """健康检查端点"""
    return {'status': 'ok'}, 200


@app.route('/', methods=['GET'])
def index():
    """主页"""
    return {'message': 'GroupInfo Bot is running'}, 200


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
