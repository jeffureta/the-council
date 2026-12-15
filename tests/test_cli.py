from pathlib import Path
from unittest.mock import MagicMock

from the_council.cli import main


def _write_cfg(tmp_path: Path) -> Path:
    cfg = tmp_path / "council.yaml"
    cfg.write_text(
        """
channel_id: "chan-1"
name: "The Council"
default_responder: "everyone"
members:
  - id: "b1"
    name: "Meta"
  - id: "b2"
    name: "G"
  - id: "b3"
    name: "O"
bulletin: "Research Protocol"
""".strip()
    )
    return cfg


def test_cli_validate_succeeds_for_valid_config(tmp_path: Path, capsys) -> None:
    cfg = _write_cfg(tmp_path)
    code = main(["validate", "--config", str(cfg)])
    assert code == 0
    assert "valid" in capsys.readouterr().out.lower()


def test_cli_diff_reports_changes(tmp_path: Path, capsys, monkeypatch) -> None:
    cfg = _write_cfg(tmp_path)
    mock_client = MagicMock()
    mock_client.get_channel.return_value = {
        "id": "chan-1",
        "memberIds": ["b1", "b2"],
        "defaultResponder": {"kind": "member", "botId": "b1"},
        "bulletin": "",
    }
    monkeypatch.setattr("the_council.cli.OpenMausBotClient", lambda *a, **kw: mock_client)
    code = main(["diff", "--config", str(cfg)])
    assert code == 0
    out = capsys.readouterr().out
    assert "b3" in out
    assert "default_responder_changed: True" in out
