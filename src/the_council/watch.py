"""Lightweight polling relay that expands group-call triggers in OpenMausBot UI messages."""

from __future__ import annotations

import time
from typing import Any

from the_council.client import OpenMausBotClient
from the_council.config import CouncilConfig
from the_council.mentions import expand_group_mentions


def _is_bot_message(msg: dict[str, Any], bot_names: set[str]) -> bool:
    if msg.get("isBot") is True:
        return True
    if str(msg.get("senderType", "")).lower() == "bot":
        return True
    if msg.get("botId") or msg.get("botName"):
        return True
    sender = str(msg.get("senderName", "")).strip().lower()
    return sender in bot_names


class ChannelWatcher:
    """Watches an OpenMausBot channel and relays expanded group-call mentions."""

    def __init__(self, client: OpenMausBotClient, config: CouncilConfig) -> None:
        self.client = client
        self.config = config
        self._seen_ids: set[str] = set()
        self._bot_names: set[str] = {m.name.strip().lower() for m in config.members}
        for names in config.groups.values():
            self._bot_names.update(n.strip().lower() for n in names)

    def seed(self) -> int:
        """Record current message IDs so historical messages are not replayed."""
        messages = self.client.get_channel_messages(self.config.channel_id)
        for msg in messages:
            msg_id = str(msg.get("id", "")).strip()
            if msg_id:
                self._seen_ids.add(msg_id)
        return len(self._seen_ids)

    def poll_once(self) -> list[str]:
        """Fetch latest messages, relay any new human group-call triggers, and return sent texts."""
        messages = self.client.get_channel_messages(self.config.channel_id)
        relayed: list[str] = []

        for msg in messages:
            msg_id = str(msg.get("id", "")).strip()
            if msg_id and msg_id in self._seen_ids:
                continue
            if msg_id:
                self._seen_ids.add(msg_id)

            if _is_bot_message(msg, self._bot_names):
                continue

            text = str(msg.get("text", ""))
            expanded_text, was_expanded = expand_group_mentions(text, self.config.groups)
            if was_expanded:
                self.client.send_channel_message(self.config.channel_id, expanded_text)
                relayed.append(expanded_text)

        return relayed

    def run(self, interval: float = 2.0, once: bool = False) -> None:
        """Seed history and poll the channel until interrupted (or once=True)."""
        self.seed()
        if once:
            self.poll_once()
            return
        while True:
            time.sleep(interval)
            self.poll_once()
