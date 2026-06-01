from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .collector import process_slack_payload
from .storage import JsonlStorage

SLACK_SIGNING_SECRET = os.getenv("SLACK_SIGNING_SECRET", "")
TARGET_CHANNEL_ID = os.getenv("SLACK_TARGET_CHANNEL_ID")
OUTPUT_JSONL = Path(os.getenv("OUTPUT_JSONL", "data/verification_requests.jsonl"))
SIGNATURE_TOLERANCE_SECONDS = int(os.getenv("SLACK_SIGNATURE_TOLERANCE_SECONDS", "300"))
storage = JsonlStorage(OUTPUT_JSONL)


class SlackEventsHandler(BaseHTTPRequestHandler):
    """HTTP handler for Slack Events API callbacks."""

    server_version = "SlackVerificationCollector/0.1"

    def do_GET(self) -> None:
        if self.path == "/healthz":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})

    def do_POST(self) -> None:
        if self.path != "/slack/events":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
            return

        raw_body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        try:
            verify_slack_signature(
                raw_body,
                self.headers.get("X-Slack-Request-Timestamp"),
                self.headers.get("X-Slack-Signature"),
            )
            payload = json.loads(raw_body.decode("utf-8"))
            response = process_slack_payload(payload, storage, TARGET_CHANNEL_ID)
        except SignatureError as exc:
            self._send_json(HTTPStatus.UNAUTHORIZED, {"error": str(exc)})
            return
        except json.JSONDecodeError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_json"})
            return

        self._send_json(HTTPStatus.OK, response)

    def log_message(self, format: str, *args: Any) -> None:
        if os.getenv("ACCESS_LOG", "0") == "1":
            super().log_message(format, *args)

    def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class SignatureError(ValueError):
    """Raised when Slack request signature verification fails."""


def verify_slack_signature(raw_body: bytes, timestamp: str | None, signature: str | None) -> None:
    if not SLACK_SIGNING_SECRET:
        return
    if not timestamp or not signature:
        raise SignatureError("missing_slack_signature_headers")

    try:
        request_time = int(timestamp)
    except ValueError as exc:
        raise SignatureError("invalid_slack_timestamp") from exc

    if abs(time.time() - request_time) > SIGNATURE_TOLERANCE_SECONDS:
        raise SignatureError("stale_slack_request")

    base = f"v0:{timestamp}:".encode() + raw_body
    expected = "v0=" + hmac.new(SLACK_SIGNING_SECRET.encode(), base, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise SignatureError("invalid_slack_signature")


def run() -> None:
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    server = ThreadingHTTPServer((host, port), SlackEventsHandler)
    print(f"Listening on http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run()
