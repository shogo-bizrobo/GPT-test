from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from typing import Any


@dataclass(slots=True)
class SlackFile:
    """A Slack file attached to a verification request."""

    id: str | None = None
    name: str | None = None
    title: str | None = None
    mimetype: str | None = None
    url_private: str | None = None

    def model_dump(self, mode: str = "python") -> dict[str, Any]:
        return _serialize(asdict(self)) if mode == "json" else asdict(self)


@dataclass(slots=True)
class VerificationRequest:
    """Structured information extracted from a Slack verification request post."""

    channel_id: str
    message_ts: str
    raw_text: str
    raw_event: dict[str, Any]
    channel_name: str | None = None
    thread_ts: str | None = None
    posted_user_id: str | None = None
    posted_at: datetime | None = None
    request_owner: str | None = None
    assignee: str | None = None
    project_or_customer: str | None = None
    business_risk: str | None = None
    summary: str | None = None
    desired_response_date: date | None = None
    needs_material_creation: str | None = None
    notes: str | None = None
    requested_fields: list[str] = field(default_factory=list)
    files: list[SlackFile] = field(default_factory=list)

    def model_dump(self, mode: str = "python") -> dict[str, Any]:
        data = asdict(self)
        return _serialize(data) if mode == "json" else data


def _serialize(value: Any) -> Any:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, list):
        return [_serialize(item) for item in value]
    if isinstance(value, dict):
        return {key: _serialize(item) for key, item in value.items()}
    return value
