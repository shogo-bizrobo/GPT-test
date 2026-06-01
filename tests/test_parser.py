from slack_verification_collector.parser import parse_verification_request


def test_parse_verification_request_from_template_message():
    event = {
        "type": "message",
        "channel": "C123",
        "channel_name": "aiパンチャー_検証依頼-相談",
        "user": "UPOSTER",
        "ts": "1716817320.000000",
        "text": """<@U111|Shogo Kimura> <@U222|Shimizu Tomomi>
依頼主
<@U333|Kim Jina>
案件名／顧客名
試験検査成績書/株式会社ニッスイ
商談リスク
なし
検証内容の概要
・試験品によって試験項目が都度変更される
・同じ試験品でも試験項目が異なる可能性あり
・抽出項目は以下でお願いいたします。
試験品または検体の名称/表記事項/試験成績結果（表全て）
希望対応日
2026-06-01
資料作成の要否
はい
備考
予算確保済み""",
        "files": [
            {
                "id": "F123",
                "name": "sample.pdf",
                "title": "山東山.pdf",
                "mimetype": "application/pdf",
                "url_private": "https://files.slack.com/files-pri/T/F/sample.pdf",
            }
        ],
    }

    parsed = parse_verification_request(event)

    assert parsed is not None
    assert parsed.channel_id == "C123"
    assert parsed.assignee == "U111, U222, U333"
    assert parsed.request_owner == "@Kim Jina"
    assert parsed.project_or_customer == "試験検査成績書/株式会社ニッスイ"
    assert parsed.business_risk == "なし"
    assert parsed.desired_response_date.isoformat() == "2026-06-01"
    assert parsed.needs_material_creation == "はい"
    assert parsed.notes == "予算確保済み"
    assert parsed.requested_fields == ["試験品または検体の名称", "表記事項", "試験成績結果（表全て）"]
    assert parsed.files[0].title == "山東山.pdf"


def test_ignore_non_template_message():
    parsed = parse_verification_request({"channel": "C123", "ts": "1.0", "text": "雑談です"})

    assert parsed is None
