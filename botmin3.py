import os
import re
import random
import math
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from linebot.models import MessageEvent, TextMessage, StickerMessage, TextSendMessage, ImageSendMessage

LINE_CHANNEL_ACCESS_TOKEN = os.environ.get('LINE_CHANNEL_ACCESS_TOKEN')
LINE_CHANNEL_SECRET = os.environ.get('LINE_CHANNEL_SECRET')

app = Flask(__name__)

line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)

# 送信したい写真のURLリスト（末尾に ?raw=true をつけて追加していけます）
IMAGE_URLS = [
    "https://githubusercontent.com/naoki-1300/line-botmin/blob/main/sakaban.png?raw=true",
    "https://githubusercontent.com/naoki-1300/line-botmin/blob/main/sakaban%20inversion.png?raw=true",
    "https://githubusercontent.com/naoki-1300/line-botmin/blob/main/sakaban%20rainbow.png?raw=true",
]

@app.route("/webhook", methods=['POST'])
def webhook():
    signature = request.headers['X-Line-Signature']
    body = request.get_data(as_text=True)

    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)

    return 'OK'

# スタンプが送られてきたときの処理
@handler.add(MessageEvent, message=StickerMessage)
def handle_sticker(event):
    if event.source.type == "user":
        selected_image = random.choice(IMAGE_URLS)
        line_bot_api.reply_message(
            event.reply_token,
            ImageSendMessage(
                original_content_url=selected_image,
                preview_image_url=selected_image
            )
        )

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    # 全角スペースを半角に変換して前後の空白を削除
    raw_text = event.message.text.replace(" ", " ").strip()
    source_type = event.source.type  # "user"（個人）, "group"（グループ）, "room"（複数人）

    # グループ・複数人トークの場合はメンションがある時だけ反応する
    if source_type in ["group", "room"]:
        # 全角＠と全角カッコを半角に統一
        normalized = raw_text.replace("＠", "@").replace("（", "(").replace("）", ")")
        
        # 「@ボットミン」「@botmin」および後ろの「(Beta)」「(Bata)」（スペースあり・なし両方）に対応
        mention_pattern = r"@(ボットミン|botmin)(\s*\((Beta|Bata)\))?"
        if not re.search(mention_pattern, normalized, flags=re.IGNORECASE):
            return  # 含まれていなければ何もせず終了

        # コマンド判定しやすいようにメンション部分を取り除く
        user_text = re.sub(mention_pattern, "", normalized, flags=re.IGNORECASE).strip()
    else:
        user_text = raw_text

    # 1.「自己紹介」から始まる文章に反応
    if user_text.startswith("自己紹介"):
        reply_text = (
            "こんにちは！中條直樹によって作られたBotmin（ボットミン）です！\n"
            "ルーレットや割り勘計算、おみくじなどでトークを盛り上げます！\n"
            "使える機能は「ヘルプ」と送って確認してね！"
        )

    # 2. ルーレット機能（「ルーレット ラーメン カレー 寿司」のようにスペース区切りで送信）
    elif user_text.startswith("ルーレット"):
        parts = user_text.split()
        if len(parts) >= 3:
            candidates = parts[1:]
            winner = random.choice(candidates)
            reply_text = (
                f"🎯 【ルーレット結果】\n"
                f"「{winner}」"
            )
        else:
            reply_text = (
                "ルーレットを回すには、選択肢を2つ以上スペースで区切って入力してください！\n"
                "例：ルーレット ラーメン カレー 寿司"
            )

    # 3. 割り勘計算（「割り勘 1200 4」のようにスペース区切りで送信）
    elif user_text.startswith("割り勘"):
        parts = user_text.split()
        if len(parts) == 3 and parts[1].isdigit() and parts[2].isdigit():
            total = int(parts[1])
            people = int(parts[2])
            if people <= 0:
                reply_text = "人数は1人以上で入力してください！"
            else:
                per_person = math.ceil(total / people)
                per_person_100 = math.ceil(total / people / 100) * 100
                remainder = (per_person_100 * people) - total
                reply_text = (
                    f"【割り勘計算結果】\n"
                    f"合計：{total:,}円 ／ {people}人\n\n"
                    f"・1人あたり：{per_person:,}円\n"
                    f"・100円単位なら：{per_person_100:,}円\n"
                    f"（お釣り・余り：{remainder:,}円）"
                )
        else:
            reply_text = (
                "割り勘の使い方は「割り勘 合計金額 人数」で送信してください！\n"
                "例：割り勘 12000 4"
            )

    # 4. 計算機機能（「計算 100 + 50」のように送信）
    elif user_text.startswith("計算"):
        parts = user_text.split(maxsplit=1)
        if len(parts) >= 2:
            expression = parts[1]
            # 安全のため、数字と四則演算記号（+ - * /）、小数点、カッコ、スペースのみ許可
            if re.match(r'^[\d\+\-\*\/\(\)\.\s]+$', expression):
                try:
                    result = eval(expression)
                    reply_text = f"【計算結果】\n{expression} = {result}"
                except Exception:
                    reply_text = "計算式が正しくありません！（例：計算 100 * 5）"
            else:
                reply_text = "使用できるのは数字と四則演算記号（+ - * /）のみです。"
        else:
            reply_text = (
                "計算機の使い方は「計算 [計算式]」で送信してください！\n"
                "例：計算 100 + 50 * 2"
            )

    # 5. 「おみくじ」に反応
    elif user_text == "おみくじ":
        results = ["大吉", "中吉", "小吉", "吉", "末吉", "凶"]
        items = ["スマホ", "コーヒー", "青いペン", "イヤホン", "おにぎり", "ハンカチ"]
        fortune = random.choice(results)
        item = random.choice(items)
        reply_text = f"【おみくじ結果】\n運勢：{fortune}\nラッキーアイテム：{item}"

    # 6. 「サイコロ」に反応
    elif user_text == "サイコロ":
        num = random.randint(1, 6)
        reply_text = f"🎲 サイコロの目は「{num}」です！"

    # 7. 「じゃんけん」に反応
    elif user_text == "じゃんけん":
        hand = random.choice(["✊ グー", "✌️ チョキ", "✋ パー"])
        reply_text = f"じゃんけん…ポン！\nBotminは்க「{hand}」を出しました！"

    # 8. 「サカバンバスピス」または「さかばんばすぴす」とだけ送られた場合に反応して写真を送信
    elif user_text in ["サカバンバスピス", "さかばんばすぴす"]:
        selected_image = random.choice(IMAGE_URLS)
        line_bot_api.reply_message(
            event.reply_token,
            ImageSendMessage(
                original_content_url=selected_image,
                preview_image_url=selected_image
            )
        )
        return  # 写真を送ったらここで処理を終了する

    # 9. 「Pythonコード」と送られた場合にPython風の解説＋GitHubリンクを送信（スペースや全角スペースに対応）
    elif user_text.lower().replace(" ", "").replace(" ", "").startswith("pythonコード"):
        reply_text = (
            "# Botmin System Info\n"
            "bot_info = {\n"
            '    "name": "Botmin",\n'
            '    "language": "Python 3",\n'
            '    "framework": "Flask",\n'
            '    "library": "line-bot-sdk",\n'
            '    "server": "Render"\n'
            "}\n\n"
            "# ソースコード全文はこちら (GitHub)\n"
            'source_url = "https://github.com/naoki-1300/line-botmin/blob/main/botmin3.py"\n'
            "print(source_url)"
        )

    # 10. 「ヘルプ」や「使い方」や「メニュー」に反応
    elif user_text in ["ヘルプ", "使い方", "メニュー"]:
        reply_text = (
            "【使えるキーワード一覧】\n"
            "・自己紹介\n"
            "・ルーレット\n（例：ルーレット A B C）\n"
            "・割り勘計算\n（例：割り勘 1200 4）\n"
            "・計算\n（例：計算 100 + 50）\n"
            "・おみくじ\n"
            "・サイコロ\n"
            "・じゃんけん\n"
            "・サカバンバスピス（写真がランダムで出ます）\n"
            "その他の言葉はオウム返しします！\n\n"
            "【注意】\n"
            "botの起動に30秒から1分かかるため、最初の1通目のメッセージに応答できない可能性があります"
        )

    # 11. それ以外の言葉
    else:
        reply_text = f"{user_text}"

    line_bot_api.reply_message(
        event.reply_token,
        TextSendMessage(text=reply_text)
    )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
