from unittest.mock import MagicMock

from the_council.config import CouncilConfig, CouncilMember
from the_council.watch import ChannelWatcher


def _sample_config() -> CouncilConfig:
    return CouncilConfig(
        channel_id="chan-1",
        name="The Council",
        default_responder="everyone",
        members=[
            CouncilMember(id="b1", name="G"),
            CouncilMember(id="b2", name="O"),
            CouncilMember(id="b3", name="Claude"),
        ],
        bulletin="Protocol",
        groups={"council": ["G", "O", "Claude"]},
    )


def test_watcher_seeds_and_relays_only_new_human_group_calls() -> None:
    cfg = _sample_config()
    client = MagicMock()
    client.get_channel_messages.side_effect = [
        # Seed call: existing message should NOT be replayed
        [{"id": "m0", "text": "Council, old question", "senderName": "Jeff"}],
        # Poll call: new bot message (ignored), new non-trigger (ignored), new trigger (relayed)
        [
            {"id": "m0", "text": "Council, old question", "senderName": "Jeff"},
            {"id": "m1", "text": "@Council bot echo", "senderName": "G", "botId": "b1"},
            {"id": "m2", "text": "What did The Council say?", "senderName": "Jeff"},
            {"id": "m3", "text": "Council: compare Redis vs SQLite", "senderName": "Jeff"},
        ],
        # Second poll call: m3 already seen, nothing relayed
        [
            {"id": "m3", "text": "Council: compare Redis vs SQLite", "senderName": "Jeff"},
        ],
    ]

    watcher = ChannelWatcher(client, cfg)
    watcher.seed()

    relayed_first = watcher.poll_once()
    assert relayed_first == ["@G @O @Claude: compare Redis vs SQLite"]
    client.send_channel_message.assert_called_once_with(
        "chan-1",
        "@G @O @Claude: compare Redis vs SQLite",
    )

    relayed_second = watcher.poll_once()
    assert relayed_second == []
    assert client.send_channel_message.call_count == 1
