# Slack Verification Request Collector

Slack の `#aiパンチャー_検証依頼-相談` チャンネルに検証依頼の投稿があったとき、投稿本文・希望対応日・添付ファイル情報を構造化して JSONL に保存する Python 標準ライブラリ製の HTTP アプリです。

## 取得できる情報

以下の Slack 投稿テンプレートを検知して、フィールドごとに抽出します。

- 依頼主
- 案件名／顧客名
- 商談リスク
- 検証内容の概要
- 抽出項目
- 希望対応日
- 資料作成の要否
- 備考
- Slack 添付ファイルのメタデータ

## Slack 側の設定

1. Slack App を作成し、Event Subscriptions を有効化します。
2. Request URL にこのアプリの `/slack/events` を指定します。
3. Bot Token Scopes に `channels:history` と `files:read` を付与します。
4. Subscribe to bot events に `message.channels` を追加します。
5. 対象チャンネルに Slack App を招待します。
6. `.env` や実行環境で以下を設定します。

| 環境変数 | 必須 | 説明 |
| --- | --- | --- |
| `SLACK_SIGNING_SECRET` | 本番必須 | Slack リクエスト署名検証に使う Signing Secret。未設定の場合はローカル開発用に検証をスキップします。 |
| `SLACK_TARGET_CHANNEL_ID` | 推奨 | `#aiパンチャー_検証依頼-相談` のチャンネル ID。設定すると他チャンネルの投稿を無視します。 |
| `SLACK_BOT_TOKEN` | 任意 | 添付ファイルのダウンロードや追加の Slack API 呼び出しに使う Bot User OAuth Token。 |
| `OUTPUT_JSONL` | 任意 | 保存先。既定値は `data/verification_requests.jsonl` です。 |

## 起動方法

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
python -m slack_verification_collector.app
```

Slack の Request URL には、公開 HTTPS URL の末尾に `/slack/events` を付けて設定してください。

## 保存形式

1 投稿につき 1 行の JSONL として保存します。例:

```json
{"channel_id":"C123","message_ts":"1716817320.000000","request_owner":"@Kim Jina","project_or_customer":"試験検査成績書/株式会社ニッスイ","desired_response_date":"2026-06-01","requested_fields":["試験品","表記事項"],"files":[]}
```

## テスト

```bash
pip install -e '.[test]'
pytest
```
