"""Lightweight HTTP client for the local OpenMausBot server."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable
import urllib.error
import urllib.request


class OpenMausBotError(RuntimeError):
    """Raised when an OpenMausBot API request fails or returns an error."""


def load_token(token_path: Path | None = None) -> str:
    """Load OpenMausBot API token from env or ~/.config/openmausbot/antigravity.token."""
    env_token = os.environ.get("OPENMAUSBOT_TOKEN", "").strip()
    if env_token:
        return env_token
    path = token_path or (Path.home() / ".config" / "openmausbot" / "antigravity.token")
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    return ""


class OpenMausBotClient:
    """HTTP client for OpenMausBot local server (default http://127.0.0.1:8799)."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8799",
        token: str | None = None,
        timeout: float = 10.0,
        transport: Callable[..., dict[str, Any]] | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token if token is not None else load_token()
        self.timeout = timeout
        self._transport = transport or self._default_transport

    def _default_transport(
        self,
        method: str,
        url: str,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        data: bytes | None = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise OpenMausBotError(f"HTTP {exc.code} from {url}: {body}") from exc
        except urllib.error.URLError as exc:
            raise OpenMausBotError(f"Cannot reach OpenMausBot at {url}: {exc.reason}") from exc

    def list_channels(self) -> list[dict[str, Any]]:
        data = self._transport("GET", f"{self.base_url}/api/channels")
        return list(data.get("channels", []))

    def get_channel(self, channel_id: str) -> dict[str, Any]:
        for ch in self.list_channels():
            if ch.get("id") == channel_id:
                return ch
        raise OpenMausBotError(f"Channel '{channel_id}' not found.")

    def update_channel(
        self,
        channel_id: str,
        member_ids: list[str] | None = None,
        default_responder: dict[str, Any] | None = None,
        bulletin: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if member_ids is not None:
            payload["memberIds"] = member_ids
        if default_responder is not None:
            payload["defaultResponder"] = default_responder
        if bulletin is not None:
            payload["bulletin"] = bulletin
        return self._transport("POST", f"{self.base_url}/api/channels/{channel_id}", payload=payload)

    def send_channel_message(self, channel_id: str, text: str) -> dict[str, Any]:
        return self._transport(
            "POST",
            f"{self.base_url}/api/channels/{channel_id}/messages",
            payload={"text": text},
        )

    def get_channel_messages(self, channel_id: str, limit: int = 50) -> list[dict[str, Any]]:
        data = self._transport(
            "GET",
            f"{self.base_url}/api/channels/{channel_id}/messages?limit={limit}",
        )
        return list(data.get("messages", []))
