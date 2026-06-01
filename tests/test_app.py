import json

from slack_verification_collector.collector import process_slack_payload
from slack_verification_collector.storage import JsonlStorage


def test_slack_url_verification(tmp_path):
    storage = JsonlStorage(tmp_path / "requests.jsonl")

    response = process_slack_payload({"type": "url_verification", "challenge": "abc"}, storage)

    assert response == {"challenge": "abc"}


def test_message_event_is_saved(tmp_path):
    output_path = tmp_path / "requests.jsonl"
    storage = JsonlStorage(output_path)

    response = process_slack_payload(
        {
            "type": "event_callback",
            "event": {
                "type": "message",
                "channel": "C123",
                "user": "UPOSTER",
                "ts": "1716817320.000000",
                "text": """依頼主
<@U333|Kim Jina>
案件名／顧客名
試験検査成績書/株式会社ニッスイ
商談リスク
なし
検証内容の概要
抽出項目は以下でお願いいたします。
試験品/表記事項
希望対応日
2026-06-01
資料作成の要否
はい
備考
予算確保済み""",
            },
        },
        storage,
        target_channel_id="C123",
    )

    assert response["ok"] is True
    saved = json.loads(output_path.read_text(encoding="utf-8").strip())
    assert saved["project_or_customer"] == "試験検査成績書/株式会社ニッスイ"
    assert saved["requested_fields"] == ["試験品", "表記事項"]
