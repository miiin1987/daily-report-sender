# 日報自動作成システム

Google CalendarとGoogle Docsの活動記録をもとに、前日の日報を自動生成してLINEへ送信するシステムです。

---

## システム概要

```
[Google Calendar] + [Google Docs]
              ↓
        活動内容を取得
              ↓
        日報テキスト生成
              ↓
         [LINE] へ送信
```

---

## 必要なAPI・サービス

| サービス | 用途 |
|---|---|
| Google Calendar API | カレンダー予定の取得 |
| Google Docs API | ドキュメントの読み書き |
| LINE Messaging API | 日報の送信 |

---

## セットアップ手順

### 1. Python仮想環境を作成する

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Google Cloud Console でAPIを有効化する

1. [Google Cloud Console](https://console.cloud.google.com/) を開く
2. 「APIとサービス」→「ライブラリ」から以下を有効化：
   - **Google Calendar API**
   - **Google Docs API**
3. 「認証情報」→「OAuth 2.0 クライアント ID」を作成（種類：デスクトップアプリ）
4. ダウンロードした認証情報を `credentials.json` として配置

### 3. `.env` ファイルを作成する

```env
LINE_CHANNEL_ACCESS_TOKEN=your_token
LINE_USER_ID=your_user_id
```

---

## 実行方法

```powershell
python daily_report_sender.py
```

前日分の活動をまとめてLINEへ送信します。

---

## ファイル構成

```
システム②日報の自動化/
├── daily_report_sender.py  # メインスクリプト
├── requirements.txt        # 依存ライブラリ
├── .env                    # 環境変数（Gitに含めない）
├── credentials.json        # Google認証情報（Gitに含めない）
└── token.json              # 認証トークン（自動生成・Gitに含めない）
```
