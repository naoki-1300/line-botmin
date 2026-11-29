import os
import re
import random
import math
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError, LineBotApiError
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
    # 全角スペースを半角に変換して前後の空白を削除
    raw_text = event.message.text.replace("　", " ").strip()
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

    # 1. ルーレット機能
    if user_text.startswith("ルーレット"):
        parts = user_text.split()
        # 「ルーレット 田中 佐藤 鈴木」のように名前が指定された場合
        if len(parts) >= 2:
            candidates = parts[1:]
            winner = random.choice(candidates)
            reply_text = (
                f"🎯 【ルーレット結果】\n"
                f"候補：{', '.join(candidates)}\n\n"
                f"選ばれたのは…\n"
                f"👉「{winner}」さんです！"
            )
        # 「ルーレット」だけ送られた場合（グループメンバーの自動取得を試みる）
        else:
            if source_type == "group":
                try:
                    group_id = event.source.group_id
                    member_ids = line_bot_api.get_group_member_ids(group_id)
                    chosen_id = random.choice(member_ids)
                    profile = line_bot_api.get_group_member_profile(group_id, chosen_id)
                    reply_text = (
                        f"🎯 【グループ内ルーレット】\n"
                        f"選ばれたのは…\n"
                        f"👉「{profile.display_name}」さんです！"
                    )
                except LineBotApiError:
                    reply_text = (
                        "メンバーの自動取得が制限されているため、名前を指定して送ってください！\n"
                        "例：@ボットミン ルーレット 田中 佐藤 鈴木"
                    )
            else:
                reply_text = (
                    "グループ内で使うか、候補の名前をスペースで区切って送ってください！\n"
                    "例：ルーレット 田中 佐藤 鈴木"
                )

    # 2. 割り勘計算（「割り勘 12000 4」のようにスペース区切りで送信）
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

    # 3. 「おみくじ」に反応
    elif user_text == "おみくじ":
        results = ["大吉", "中吉", "小吉", "吉", "末吉", "凶"]
        items = ["スマホ", "コーヒー", "青いペン", "イヤホン", "おにぎり", "ハンカチ"]
        fortune = random.choice(results)
        item = random.choice(items)
        reply_text = f"【おみくじ結果】\n運勢：{fortune}\nラッキーアイテム：{item}"

    # 4. 「サイコロ」に反応
    elif user_text == "サイコロ":
        num = random.randint(1, 6)
        reply_text = f"🎲 サイコロの目は「{num}」です！"

    # 5. 「じゃんけん」に反応
    elif user_text == "じゃんけん":
        hand = random.choice(["✊ グー", "✌️ チョキ", "✋ パー"])
        reply_text = f"じゃんけん…ポン！\nBotminは「{hand}」を出しました！"

    # 6. 「ヘルプ」や「使い方」や「メニュー」に反応
    elif user_text in ["ヘルプ", "使い方", "メニュー"]:
        reply_text = (
            "【使えるキーワード一覧】\n"
            "・ルーレット（例：ルーレット Aさん Bさん）\n"
            "・割り勘計算（例：割り勘 12000 4）\n"
            "・おみくじ\n"
            "・サイコロ\n"
            "・じゃんけん\n"
            "その他の言葉はオウム返しします！"
        )

    # 7. それ以外の言葉
    else:
        reply_text = f"{user_text}"

    line_bot_api.reply_message(
        event.reply_token,
        TextSendMessage(text=reply_text)
    )

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
