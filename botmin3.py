import os
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage

# Renderの環境変数からキーを安全に読み込む
LINE_CHANNEL_ACCESS_TOKEN = os.environ.get('S7api9kdrC5Md/K28Y8BiAf6rtnYQ98B7F/vEB6r1TOx7UEwAOJBNVGapCrZDow0cvESOSVaxujynT5qoAcbsXOYVMfRyAkCcfl6eY8MTqIlQ9Y1N3FLtFMVZs8b8e2NceG+GcwqLkqR5nRIlwmSrAdB04t89/1O/w1cDnyilFU=')
LINE_CHANNEL_SECRET = os.environ.get('af5be3e58c8cb68e0318e58902d8999c')

app = Flask(__name__)

line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)

@app.route("/webhook", methods=['POST'])
def webhook():
    signature = request.headers['X-Line-Signature']
    body = request.get_data(as_text=True)

    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)

    return 'OK'

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    user_text = event.message.text
    reply_text = f"Botminからの返信：『{user_text}』ですね！"
    line_bot_api.reply_message(
        event.reply_token,
        TextSendMessage(text=reply_text)
    )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
