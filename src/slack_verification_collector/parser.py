from __future__ import annotations

import re
from datetime import date
from typing import Any

from .models import SlackFile, VerificationRequest

_FIELD_ALIASES: dict[str, str] = {
    "依頼主": "request_owner",
    "案件名／顧客名": "project_or_customer",
    "案件名/顧客名": "project_or_customer",
    "商談リスク": "business_risk",
    "検証内容の概要": "summary",
    "希望対応日": "desired_response_date",
    "資料作成の要否": "needs_material_creation",
    "備考": "notes",
}
_FIELD_LABEL_PATTERN = re.compile(
    r"^(依頼主|案件名[／/]顧客名|商談リスク|検証内容の概要|希望対応日|資料作成の要否|備考)\s*$"
)
_REQUESTED_FIELDS_PREFIX = "抽出項目は以下でお願いいたします。"
_MENTION_PATTERN = re.compile(r"<@([A-Z0-9]+)(?:\|[^>]+)?>")
_BULLET_PATTERN = re.compile(r"^[・\-•]\s*")


def parse_verification_request(event: dict[str, Any]) -> VerificationRequest | None:
    """Parse a Slack message event into a verification request if it matches the template."""

    text = event.get("text") or ""
    if not _looks_like_verification_request(text):
        return None

    fields = _extract_labeled_fields(text)
    requested_fields = _extract_requested_fields(text)
    mentioned_user_ids = _MENTION_PATTERN.findall(text)
    files = [
        SlackFile(
            id=file.get("id"),
            name=file.get("name"),
            title=file.get("title"),
            mimetype=file.get("mimetype"),
            url_private=file.get("url_private"),
        )
        for file in event.get("files", [])
    ]

    desired_date = _parse_date(fields.get("desired_response_date"))
    posted_at = _parse_slack_ts(event.get("ts"))

    return VerificationRequest(
        channel_id=event.get("channel", ""),
        channel_name=event.get("channel_name"),
        message_ts=event.get("ts", ""),
        thread_ts=event.get("thread_ts"),
        posted_user_id=event.get("user") or event.get("bot_id"),
        posted_at=posted_at,
        assignee=", ".join(mentioned_user_ids) or None,
        desired_response_date=desired_date,
        requested_fields=requested_fields,
        files=files,
        raw_text=text,
        raw_event=event,
        **{key: value for key, value in fields.items() if key != "desired_response_date"},
    )


def _looks_like_verification_request(text: str) -> bool:
    required_labels = ("依頼主", "案件名", "検証内容の概要", "希望対応日")
    return all(label in text for label in required_labels)


def _extract_labeled_fields(text: str) -> dict[str, str]:
    lines = [line.strip() for line in text.splitlines()]
    fields: dict[str, list[str]] = {}
    current_key: str | None = None
    skip_requested_field_value = False

    for line in lines:
        normalized = _normalize_slack_markup(line)
        if not normalized:
            continue

        label_match = _FIELD_LABEL_PATTERN.match(normalized)
        if label_match:
            current_key = _FIELD_ALIASES[label_match.group(1)]
            fields.setdefault(current_key, [])
            continue

        if current_key is not None:
            if skip_requested_field_value:
                skip_requested_field_value = False
                continue
            if normalized.startswith(_REQUESTED_FIELDS_PREFIX):
                remainder = normalized.removeprefix(_REQUESTED_FIELDS_PREFIX).strip()
                skip_requested_field_value = not bool(remainder)
                continue
            fields[current_key].append(normalized)

    return {key: "\n".join(value).strip() for key, value in fields.items() if value}


def _extract_requested_fields(text: str) -> list[str]:
    lines = [line.strip() for line in text.splitlines()]
    for index, line in enumerate(lines):
        normalized = _normalize_slack_markup(line)
        if normalized.startswith(_REQUESTED_FIELDS_PREFIX):
            requested = normalized.removeprefix(_REQUESTED_FIELDS_PREFIX).strip()
            if requested:
                return _split_requested_fields(requested)
            for next_line in lines[index + 1 :]:
                next_normalized = _normalize_slack_markup(next_line)
                if not next_normalized:
                    continue
                if _FIELD_LABEL_PATTERN.match(next_normalized):
                    break
                return _split_requested_fields(next_normalized)
    return []


def _split_requested_fields(value: str) -> list[str]:
    return [part.strip() for part in re.split(r"[/／,、]", value) if part.strip()]


def _normalize_slack_markup(value: str) -> str:
    value = _BULLET_PATTERN.sub("", value).strip()
    value = re.sub(r"<@([A-Z0-9]+)(?:\|([^>]+))?>", lambda match: f"@{match.group(2) or match.group(1)}", value)
    return value


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    match = re.search(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", value)
    if not match:
        return None
    year, month, day = (int(part) for part in match.groups())
    return date(year, month, day)


def _parse_slack_ts(value: str | None):
    if not value:
        return None
    try:
        from datetime import datetime

        return datetime.fromtimestamp(float(value))
    except (TypeError, ValueError):
        return None
