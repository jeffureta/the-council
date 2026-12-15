import json
from unittest.mock import MagicMock
import pytest

from the_council.client import OpenMausBotClient, OpenMausBotError


def test_get_channel_returns_matching_channel() -> None:
    transport = MagicMock(
        return_value={
            "channels": [
                {"id": "other", "name": "Other"},
                {"id": "chan-1", "name": "The Council", "memberIds": ["b1", "b2"]},
            ]
        }
    )
    client = OpenMausBotClient(base_url="http://127.0.0.1:8799", token="tok", transport=transport)
    ch = client.get_channel("chan-1")
    assert ch["name"] == "The Council"
    assert ch["memberIds"] == ["b1", "b2"]


def test_get_channel_raises_when_missing() -> None:
    transport = MagicMock(return_value={"channels": []})
    client = OpenMausBotClient(base_url="http://127.0.0.1:8799", token="tok", transport=transport)
    with pytest.raises(OpenMausBotError, match="not found"):
        client.get_channel("missing-chan")


def test_update_channel_sends_expected_payload() -> None:
    transport = MagicMock(return_value={"ok": True})
    client = OpenMausBotClient(base_url="http://127.0.0.1:8799", token="tok", transport=transport)
    client.update_channel(
        channel_id="chan-1",
        member_ids=["b1", "b2", "b3"],
        default_responder={"kind": "everyone"},
        bulletin="Protocol",
    )
    transport.assert_called_once()
    call_args = transport.call_args
    assert call_args[0][0] == "POST"
    assert "/channels/chan-1" in call_args[0][1]
    assert call_args[1]["payload"] == {
        "memberIds": ["b1", "b2", "b3"],
        "defaultResponder": {"kind": "everyone"},
        "bulletin": "Protocol",
    }
