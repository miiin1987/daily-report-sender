import os
import sys
import datetime
import requests
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

load_dotenv()

SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly",
    "https://www.googleapis.com/auth/documents",
    "https://www.googleapis.com/auth/drive.file",
]

AI_KEYWORDS = ["AI", "API", "Python", "Claude", "ChatGPT", "学習"]
VIDEO_KEYWORDS = ["動画", "Premiere", "編集", "DaVinci", "Canva"]
EXERCISE_KEYWORDS = ["運動", "散歩", "筋トレ", "ウォーキング"]


def get_google_credentials():
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.json", "w") as token:
            token.write(creds.to_json())
    return creds


def classify_event(title):
    for kw in AI_KEYWORDS:
        if kw in title:
            return "AI学習"
    for kw in VIDEO_KEYWORDS:
        if kw in title:
            return "動画編集"
    for kw in EXERCISE_KEYWORDS:
        if kw in title:
            return "運動"
    return None


def get_today_events(creds):
    service = build("calendar", "v3", credentials=creds)
    today = datetime.date.today()
    time_min = datetime.datetime.combine(today, datetime.time.min).isoformat() + "Z"
    time_max = datetime.datetime.combine(today, datetime.time.max).isoformat() + "Z"

    result = service.events().list(
        calendarId="primary",
        timeMin=time_min,
        timeMax=time_max,
        singleEvents=True,
        orderBy="startTime",
    ).execute()

    return result.get("items", [])


def aggregate_time(events):
    totals = {"AI学習": 0.0, "動画編集": 0.0, "運動": 0.0}

    for event in events:
        title = event.get("summary", "")
        category = classify_event(title)
        if category is None:
            continue

        start = event.get("start", {})
        end = event.get("end", {})

        # 終日イベントは1時間として計算
        if "dateTime" in start and "dateTime" in end:
            start_dt = datetime.datetime.fromisoformat(start["dateTime"])
            end_dt = datetime.datetime.fromisoformat(end["dateTime"])
            hours = (end_dt - start_dt).total_seconds() / 3600
        else:
            hours = 1.0

        totals[category] += hours

    return totals


def format_hours(hours):
    if hours == int(hours):
        return f"{int(hours)}時間"
    h = int(hours)
    m = int(round((hours - h) * 60))
    if h == 0:
        return f"{m}分"
    return f"{h}時間{m}分"


def build_report(totals, comment):
    today = datetime.date.today()
    date_str = today.strftime("%Y/%m/%d")

    ai_str = format_hours(totals["AI学習"])
    video_str = format_hours(totals["動画編集"])
    exercise_str = format_hours(totals["運動"])
    total_hours = sum(totals.values())
    total_str = format_hours(total_hours)

    report = f"""【日報】{date_str}

■ 本日の達成
AI学習：{ai_str}
動画編集：{video_str}
運動：{exercise_str}
合計：{total_str}

■ コメント
{comment}"""
    return report


def save_to_google_docs(creds, report_text):
    today = datetime.date.today()
    title = f"日報_{today.strftime('%Y%m%d')}"

    docs_service = build("docs", "v1", credentials=creds)
    drive_service = build("drive", "v3", credentials=creds)

    doc = docs_service.documents().create(body={"title": title}).execute()
    doc_id = doc["documentId"]

    requests_body = [
        {
            "insertText": {
                "location": {"index": 1},
                "text": report_text,
            }
        }
    ]
    docs_service.documents().batchUpdate(
        documentId=doc_id, body={"requests": requests_body}
    ).execute()

    doc_url = f"https://docs.google.com/document/d/{doc_id}/edit"
    return doc_url


def send_to_line(doc_url):
    token = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
    user_id = os.getenv("LINE_USER_ID")

    if not token or not user_id:
        raise ValueError(".envにLINE_CHANNEL_ACCESS_TOKENとLINE_USER_IDを設定してください")

    message_text = f"本日の日報を提出いたします。\n{doc_url}"

    url = "https://api.line.me/v2/bot/message/push"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }
    payload = {
        "to": user_id,
        "messages": [{"type": "text", "text": message_text}],
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code != 200:
        raise RuntimeError(
            f"LINE送信失敗: ステータス {response.status_code}, レスポンス: {response.text}"
        )
    print("LINEグループへの送信が完了しました。")


def main():
    print("=== 日報自動作成システム ===\n")

    # コメント入力
    print("本日のコメントを入力してください（入力後Enterを2回押す、または空欄でOK）:")
    lines = []
    while True:
        line = input()
        if line == "":
            break
        lines.append(line)
    comment = "\n".join(lines) if lines else "（コメントなし）"

    # Google認証
    print("\nGoogle認証を確認中...")
    try:
        creds = get_google_credentials()
    except Exception as e:
        print(f"Google認証エラー: {e}")
        sys.exit(1)

    # カレンダー取得
    print("Googleカレンダーから予定を取得中...")
    try:
        events = get_today_events(creds)
    except Exception as e:
        print(f"カレンダー取得エラー: {e}")
        sys.exit(1)

    print(f"取得した予定数: {len(events)}件")

    # 集計
    totals = aggregate_time(events)
    print(f"AI学習: {format_hours(totals['AI学習'])}")
    print(f"動画編集: {format_hours(totals['動画編集'])}")
    print(f"運動: {format_hours(totals['運動'])}")

    # 日報作成
    report = build_report(totals, comment)
    print("\n--- 作成した日報 ---")
    print(report)
    print("-------------------\n")

    # Googleドキュメント保存
    print("Googleドキュメントに保存中...")
    try:
        doc_url = save_to_google_docs(creds, report)
        print(f"ドキュメントURL: {doc_url}")
    except Exception as e:
        print(f"Googleドキュメント保存エラー: {e}")
        sys.exit(1)

    # LINE送信
    print("\nLINEグループへ送信中...")
    try:
        send_to_line(doc_url)
    except Exception as e:
        print(f"LINE送信エラー: {e}")
        sys.exit(1)

    print("\n=== 完了 ===")


if __name__ == "__main__":
    main()
