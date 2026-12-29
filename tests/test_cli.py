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


def test_cli_ask_with_youtube_posts_brief(tmp_path: Path, monkeypatch) -> None:
    from the_council.youtube import YouTubeVideo

    cfg = _write_cfg(tmp_path)
    mock_client = MagicMock()
    monkeypatch.setattr("the_council.cli.OpenMausBotClient", lambda *a, **kw: mock_client)
    fake_video = YouTubeVideo(
        video_id="dQw4w9WgXcQ",
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        title="Expert Talk",
        author="Jane Expert",
        transcript="[00:00] Key claim here.",
        raw_tokens=10,
        compressed_tokens=6,
        truncated=False,
    )
    monkeypatch.setattr("the_council.cli.fetch_youtube_video", lambda *a, **kw: fake_video)

    code = main(
        [
            "ask",
            "Evaluate this talk",
            "--config",
            str(cfg),
            "--youtube",
            "https://youtu.be/dQw4w9WgXcQ",
        ]
    )
    assert code == 0
    sent_channel, sent_text = mock_client.send_channel_message.call_args[0]
    assert sent_channel == "chan-1"
    assert "Evaluate this talk" in sent_text
    assert "Expert Talk" in sent_text
    assert "[00:00] Key claim here." in sent_text


def test_cli_youtube_prints_summary_without_client(tmp_path: Path, capsys, monkeypatch) -> None:
    from the_council.youtube import YouTubeVideo

    fake_video = YouTubeVideo(
        video_id="dQw4w9WgXcQ",
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        title="Expert Talk",
        author="Jane Expert",
        transcript="[00:00] Key claim here.",
        raw_tokens=100,
        compressed_tokens=25,
        truncated=True,
    )
    monkeypatch.setattr("the_council.cli.fetch_youtube_video", lambda *a, **kw: fake_video)
    monkeypatch.setattr(
        "the_council.cli.OpenMausBotClient",
        lambda *a, **kw: (_ for _ in ()).throw(AssertionError("should not connect")),
    )

    code = main(["youtube", "https://youtu.be/dQw4w9WgXcQ"])
    assert code == 0
    out = capsys.readouterr().out
    assert "Expert Talk" in out
    assert "100" in out
    assert "25" in out
    assert "[00:00] Key claim here." in out


def test_cli_youtube_handles_error(capsys, monkeypatch) -> None:
    from the_council.youtube import YouTubeError

    def boom(*a, **kw):
        raise YouTubeError("Captions disabled")

    monkeypatch.setattr("the_council.cli.fetch_youtube_video", boom)
    code = main(["youtube", "https://youtu.be/dQw4w9WgXcQ"])
    assert code == 1
    assert "Captions disabled" in capsys.readouterr().err


def test_cli_ask_expands_group_mention(tmp_path: Path, monkeypatch) -> None:
    cfg = tmp_path / "council.yaml"
    cfg.write_text(
        """
channel_id: "chan-1"
name: "The Council"
default_responder: "everyone"
members:
  - id: "b1"
    name: "G"
  - id: "b2"
    name: "O"
  - id: "b3"
    name: "Claude"
groups:
  council:
    - "G"
    - "O"
    - "Claude"
bulletin: "Research Protocol"
""".strip()
    )
    mock_client = MagicMock()
    monkeypatch.setattr("the_council.cli.OpenMausBotClient", lambda *a, **kw: mock_client)

    code = main(["ask", "Council, best local cache?", "--config", str(cfg)])
    assert code == 0
    mock_client.send_channel_message.assert_called_once_with(
        "chan-1",
        "@G @O @Claude, best local cache?",
    )


def test_cli_watch_once_invokes_watcher(tmp_path: Path, monkeypatch) -> None:
    cfg = _write_cfg(tmp_path)
    mock_client = MagicMock()
    mock_client.get_channel_messages.return_value = []
    monkeypatch.setattr("the_council.cli.OpenMausBotClient", lambda *a, **kw: mock_client)

    code = main(["watch", "--config", str(cfg), "--once"])
    assert code == 0
    assert mock_client.get_channel_messages.call_count == 2
