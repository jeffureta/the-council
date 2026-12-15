from unittest.mock import MagicMock

from the_council.config import CouncilConfig, CouncilMember
from the_council.sync import compute_channel_diff, sync_channel


def _sample_config() -> CouncilConfig:
    return CouncilConfig(
        channel_id="chan-1",
        name="The Council",
        default_responder="everyone",
        members=[
            CouncilMember(id="b1", name="Meta"),
            CouncilMember(id="b2", name="G"),
            CouncilMember(id="b3", name="O"),
        ],
        bulletin="Research Protocol",
    )


def test_compute_channel_diff_detects_added_member_and_responder() -> None:
    cfg = _sample_config()
    actual = {
        "id": "chan-1",
        "memberIds": ["b1", "b2"],
        "defaultResponder": {"kind": "member", "botId": "b1"},
        "bulletin": "",
    }
    diff = compute_channel_diff(cfg, actual)
    assert diff.added_members == ["b3"]
    assert diff.removed_members == []
    assert diff.default_responder_changed is True
    assert diff.bulletin_changed is True
    assert diff.has_changes is True


def test_compute_channel_diff_no_changes_when_in_sync() -> None:
    cfg = _sample_config()
    actual = {
        "id": "chan-1",
        "memberIds": ["b1", "b2", "b3"],
        "defaultResponder": {"kind": "everyone"},
        "bulletin": "Research Protocol",
    }
    diff = compute_channel_diff(cfg, actual)
    assert diff.has_changes is False


def test_sync_channel_skips_update_on_dry_run() -> None:
    cfg = _sample_config()
    client = MagicMock()
    client.get_channel.return_value = {
        "id": "chan-1",
        "memberIds": ["b1", "b2"],
        "defaultResponder": {"kind": "member", "botId": "b1"},
        "bulletin": "",
    }
    diff = sync_channel(client, cfg, dry_run=True)
    assert diff.has_changes is True
    client.update_channel.assert_not_called()


def test_sync_channel_applies_update_when_changed() -> None:
    cfg = _sample_config()
    client = MagicMock()
    client.get_channel.return_value = {
        "id": "chan-1",
        "memberIds": ["b1", "b2"],
        "defaultResponder": {"kind": "member", "botId": "b1"},
        "bulletin": "",
    }
    diff = sync_channel(client, cfg, dry_run=False)
    assert diff.has_changes is True
    client.update_channel.assert_called_once_with(
        channel_id="chan-1",
        member_ids=["b1", "b2", "b3"],
        default_responder={"kind": "everyone"},
        bulletin="Research Protocol",
    )
