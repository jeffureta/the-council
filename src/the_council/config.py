"""Declarative configuration loader and validator for The Council."""

from dataclasses import dataclass, field
from pathlib import Path
import yaml


class ConfigError(ValueError):
    """Raised when council.yaml is missing or invalid."""


@dataclass(frozen=True)
class CouncilMember:
    """A bot member in The Council channel."""

    id: str
    name: str
    provider: str = ""
    cli: str = ""


@dataclass(frozen=True)
class CouncilConfig:
    """Declarative configuration for The Council channel."""

    channel_id: str
    name: str
    default_responder: str
    members: list[CouncilMember] = field(default_factory=list)
    bulletin: str = ""
    groups: dict[str, list[str]] = field(default_factory=dict)


def load_config(path: Path | str) -> CouncilConfig:
    """Load council.yaml from disk into a CouncilConfig instance."""
    cfg_path = Path(path)
    if not cfg_path.exists():
        raise ConfigError(f"Config file not found: {cfg_path}")

    raw = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ConfigError("Config root must be a YAML mapping.")

    members_raw = raw.get("members") or []
    members = [
        CouncilMember(
            id=str(m.get("id", "")).strip(),
            name=str(m.get("name", "")).strip(),
            provider=str(m.get("provider", "")).strip(),
            cli=str(m.get("cli", "")).strip(),
        )
        for m in members_raw
        if isinstance(m, dict)
    ]

    groups_raw = raw.get("groups") or {}
    groups: dict[str, list[str]] = {}
    if isinstance(groups_raw, dict):
        for alias, names in groups_raw.items():
            key = str(alias).strip().lower()
            if isinstance(names, list):
                groups[key] = [str(n).strip() for n in names if str(n).strip()]
            else:
                groups[key] = []

    return CouncilConfig(
        channel_id=str(raw.get("channel_id", "")).strip(),
        name=str(raw.get("name", "")).strip(),
        default_responder=str(raw.get("default_responder", "")).strip(),
        members=members,
        bulletin=str(raw.get("bulletin", "")).strip(),
        groups=groups,
    )


def validate_config(config: CouncilConfig) -> None:
    """Validate CouncilConfig invariants, raising ConfigError on failure."""
    if not config.channel_id:
        raise ConfigError("channel_id must be non-empty.")
    if not config.name:
        raise ConfigError("name must be non-empty.")
    if not config.bulletin:
        raise ConfigError("bulletin must be non-empty.")

    valid_responders = {"everyone", "mentions"}
    if config.default_responder not in valid_responders and not config.default_responder.startswith("member:"):
        raise ConfigError(
            f"Invalid default_responder '{config.default_responder}'. "
            "Must be 'everyone', 'mentions', or 'member:<bot_id>'."
        )

    if len(config.members) < 2:
        raise ConfigError("The Council requires at least 2 members.")

    seen_ids: set[str] = set()
    for member in config.members:
        if not member.id or not member.name:
            raise ConfigError("Every member must have a non-empty id and name.")
        if member.id in seen_ids:
            raise ConfigError(f"Duplicate member id: {member.id}")
        seen_ids.add(member.id)

    for alias, names in config.groups.items():
        if not alias.strip():
            raise ConfigError("Group alias must be non-empty.")
        if not names:
            raise ConfigError(f"Group '{alias}' must be a non-empty list of member names.")
        seen_names: set[str] = set()
        for name in names:
            if not name.strip():
                raise ConfigError(f"Group '{alias}' contains an empty member name.")
            lowered = name.lower()
            if lowered in seen_names:
                raise ConfigError(f"Duplicate member '{name}' in group '{alias}'.")
            seen_names.add(lowered)
