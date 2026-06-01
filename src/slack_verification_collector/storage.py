from __future__ import annotations

import json
from pathlib import Path
from threading import Lock

from .models import VerificationRequest


class JsonlStorage:
    """Append-only JSONL storage for collected Slack verification requests."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._lock = Lock()

    def append(self, request: VerificationRequest) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(request.model_dump(mode="json"), ensure_ascii=False)
        with self._lock, self.path.open("a", encoding="utf-8") as output:
            output.write(line + "\n")
