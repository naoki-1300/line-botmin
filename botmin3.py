import os
import random
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, TextSendMessage

LINE_CHANNEL_ACCESS_TOKEN = os.environ.get('LINE_CHANNEL_ACCESS_TOKEN')
LINE_CHANNEL_SECRET = os.environ.get('LINE_CHANNEL_SECRET')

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
    user_text = event.message.text.strip()

    # 1. 「おみくじ」に反応
    if user_text == "おみくじ":
        results = ["大吉", "中吉", "小吉", "吉", "末吉", "凶"]
        items = ["スマホ", "コーヒー", "青いペン", "イヤホン", "おにぎり", "ハンカチ"]
        fortune = random.choice(results)
        item = random.choice(items)
        reply_text = f"【おみくじ結果】\n運勢：{fortune}\nラッキーアイテム：{item}"

    # 2. 「サイコロ」に反応
    elif user_text == "サイコロ":
        num = random.randint(1, 6)
        reply_text = f"🎲 サイコロの目は「{num}」です！"

    # 3. 「じゃんけん」に反応
    elif user_text == "じゃんけん":
        hand = random.choice(["✊ グー", "✌️ チョキ", "✋ パー"])
        reply_text = f"じゃんけん…ポン！\nBotminは「{hand}」を出しました！"

    # 4. 「ヘルプ」や「使い方」に反応
    elif user_text in ["ヘルプ", "使い方"]:
        reply_text = (
            "【使えるキーワード一覧】\n"
            "・おみくじ\n"
            "・サイコロ\n"
            "・じゃんけん\n"
            "その他の言葉はオウム返しします！"
        )

    # 5. それ以外の言葉
    else:
        reply_text = f"Botminからの返信：『{user_text}』ですね！"

    line_bot_api.reply_message(
        event.reply_token,
        TextSendMessage(text=reply_text)
    )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
