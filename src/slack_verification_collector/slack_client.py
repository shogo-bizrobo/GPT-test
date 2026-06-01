from __future__ import annotations

import urllib.request
from pathlib import Path

from .models import SlackFile


class SlackFileDownloader:
    """Download Slack private files with a bot token."""

    def __init__(self, token: str) -> None:
        self.token = token

    def download(self, file: SlackFile, output_dir: str | Path) -> Path:
        if not file.url_private:
            raise ValueError("file.url_private is required")

        output_path = Path(output_dir) / (file.name or file.id or "slack-file")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        request = urllib.request.Request(file.url_private, headers={"Authorization": f"Bearer {self.token}"})
        with urllib.request.urlopen(request) as response, output_path.open("wb") as output:
            output.write(response.read())
        return output_path

    def download_metadata(self, files: list[SlackFile]) -> list[dict[str, str | None]]:
        return [file.model_dump() for file in files]
