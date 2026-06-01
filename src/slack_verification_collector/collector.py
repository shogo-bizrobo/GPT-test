from __future__ import annotations

from typing import Any

from .parser import parse_verification_request
from .storage import JsonlStorage


def process_slack_payload(
    payload: dict[str, Any],
    storage: JsonlStorage,
    target_channel_id: str | None = None,
) -> dict[str, Any]:
    """Process one Slack Events API payload and persist matching verification requests."""

    if payload.get("type") == "url_verification":
        return {"challenge": payload.get("challenge")}

    if payload.get("type") != "event_callback":
        return {"ok": True, "ignored": "unsupported_payload_type"}

    event = payload.get("event", {})
    if event.get("type") != "message" or event.get("subtype") in {"message_deleted", "message_changed"}:
        return {"ok": True, "ignored": "unsupported_event_type"}

    if target_channel_id and event.get("channel") != target_channel_id:
        return {"ok": True, "ignored": "non_target_channel"}

    verification_request = parse_verification_request(event)
    if verification_request is None:
        return {"ok": True, "ignored": "not_verification_request"}

    storage.append(verification_request)
    return {"ok": True, "saved": verification_request.model_dump(mode="json")}
