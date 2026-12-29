from pathlib import Path
import pytest

from the_council.config import (
    CouncilConfig,
    CouncilMember,
    ConfigError,
    load_config,
    validate_config,
)


def test_load_and_validate_valid_config(tmp_path: Path) -> None:
    cfg_file = tmp_path / "council.yaml"
    cfg_file.write_text(
        """
channel_id: "chan-123"
name: "The Council"
default_responder: "everyone"
members:
  - id: "bot-1"
    name: "Meta"
  - id: "bot-2"
    name: "G"
  - id: "bot-3"
    name: "O"
bulletin: "Answer independently."
""".strip()
    )
    cfg = load_config(cfg_file)
    assert isinstance(cfg, CouncilConfig)
    assert cfg.channel_id == "chan-123"
    assert cfg.default_responder == "everyone"
    assert len(cfg.members) == 3
    validate_config(cfg)


def test_validate_rejects_duplicate_member_ids() -> None:
    cfg = CouncilConfig(
        channel_id="chan-123",
        name="The Council",
        default_responder="everyone",
        members=[
            CouncilMember(id="bot-1", name="Meta"),
            CouncilMember(id="bot-1", name="G"),
        ],
        bulletin="Protocol",
    )
    with pytest.raises(ConfigError, match="Duplicate member id"):
        validate_config(cfg)


def test_validate_rejects_fewer_than_two_members() -> None:
    cfg = CouncilConfig(
        channel_id="chan-123",
        name="The Council",
        default_responder="everyone",
        members=[CouncilMember(id="bot-1", name="Meta")],
        bulletin="Protocol",
    )
    with pytest.raises(ConfigError, match="at least 2 members"):
        validate_config(cfg)


def test_validate_rejects_invalid_default_responder() -> None:
    cfg = CouncilConfig(
        channel_id="chan-123",
        name="The Council",
        default_responder="random_mode",
        members=[
            CouncilMember(id="bot-1", name="Meta"),
            CouncilMember(id="bot-2", name="G"),
        ],
        bulletin="Protocol",
    )
    with pytest.raises(ConfigError, match="default_responder"):
        validate_config(cfg)


def test_load_and_validate_groups(tmp_path: Path) -> None:
    cfg_file = tmp_path / "council.yaml"
    cfg_file.write_text(
        """
channel_id: "chan-123"
name: "The Council"
default_responder: "everyone"
members:
  - id: "bot-1"
    name: "G"
  - id: "bot-2"
    name: "O"
  - id: "bot-3"
    name: "Claude"
groups:
  Council:
    - "G"
    - "O"
    - "Claude"
bulletin: "Answer independently."
""".strip()
    )
    cfg = load_config(cfg_file)
    assert cfg.groups == {"council": ["G", "O", "Claude"]}
    validate_config(cfg)


def test_validate_rejects_empty_or_duplicate_group_members() -> None:
    cfg_empty = CouncilConfig(
        channel_id="chan-123",
        name="The Council",
        default_responder="everyone",
        members=[
            CouncilMember(id="bot-1", name="G"),
            CouncilMember(id="bot-2", name="O"),
        ],
        bulletin="Protocol",
        groups={"council": []},
    )
    with pytest.raises(ConfigError, match="must be a non-empty list"):
        validate_config(cfg_empty)

    cfg_dup = CouncilConfig(
        channel_id="chan-123",
        name="The Council",
        default_responder="everyone",
        members=[
            CouncilMember(id="bot-1", name="G"),
            CouncilMember(id="bot-2", name="O"),
        ],
        bulletin="Protocol",
        groups={"council": ["G", "G"]},
    )
    with pytest.raises(ConfigError, match="Duplicate member"):
        validate_config(cfg_dup)
