"""Diff and idempotent sync logic for The Council channel."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from the_council.client import OpenMausBotClient
from the_council.config import CouncilConfig


@dataclass(frozen=True)
class ChannelDiff:
    """Represents differences between council.yaml and live OpenMausBot channel."""

    added_members: list[str]
    removed_members: list[str]
    default_responder_changed: bool
    bulletin_changed: bool

    @property
    def has_changes(self) -> bool:
        return bool(
            self.added_members
            or self.removed_members
            or self.default_responder_changed
            or self.bulletin_changed
        )


def _responder_to_api(default_responder: str) -> dict[str, Any]:
    if default_responder.startswith("member:"):
        return {"kind": "member", "botId": default_responder.split(":", 1)[1]}
    return {"kind": default_responder}


def compute_channel_diff(desired: CouncilConfig, actual: dict[str, Any]) -> ChannelDiff:
    """Compute structural diff between desired CouncilConfig and live channel dict."""
    desired_ids = [m.id for m in desired.members]
    actual_ids = list(actual.get("memberIds") or [])

    added = [mid for mid in desired_ids if mid not in actual_ids]
    removed = [mid for mid in actual_ids if mid not in desired_ids]

    desired_resp = _responder_to_api(desired.default_responder)
    actual_resp = actual.get("defaultResponder") or {}
    responder_changed = desired_resp != actual_resp

    actual_bulletin = (actual.get("bulletin") or "").strip()
    bulletin_changed = desired.bulletin.strip() != actual_bulletin

    return ChannelDiff(
        added_members=added,
        removed_members=removed,
        default_responder_changed=responder_changed,
        bulletin_changed=bulletin_changed,
    )


def sync_channel(
    client: OpenMausBotClient,
    config: CouncilConfig,
    dry_run: bool = False,
) -> ChannelDiff:
    """Fetch live channel, compute diff, and apply updates unless dry_run=True."""
    actual = client.get_channel(config.channel_id)
    diff = compute_channel_diff(config, actual)
    if diff.has_changes and not dry_run:
        client.update_channel(
            channel_id=config.channel_id,
            member_ids=[m.id for m in config.members],
            default_responder=_responder_to_api(config.default_responder),
            bulletin=config.bulletin,
        )
    return diff
