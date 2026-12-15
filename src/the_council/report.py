"""Side-by-side Markdown report rendering and archiving for The Council."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import re


def _slugify(text: str, max_len: int = 48) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:max_len].strip("-") or "research"


def render_research_markdown(
    question: str,
    responses: dict[str, str],
    channel_id: str,
    timestamp: datetime | None = None,
) -> str:
    """Render a side-by-side Markdown report of member responses ($0 strictly)."""
    ts = (timestamp or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    lines = [
        f"# Research: {question}",
        "",
        f"- **Timestamp:** `{ts}`",
        f"- **Channel ID:** `{channel_id}`",
        f"- **Members:** {', '.join(responses.keys())}",
        "",
        "---",
        "",
    ]
    for member, body in responses.items():
        lines.extend([
            f"## {member}",
            "",
            body.strip() if body.strip() else "_No response recorded._",
            "",
        ])
    return "\n".join(lines).rstrip() + "\n"


def save_report(
    output_dir: Path | str,
    question: str,
    markdown: str,
    timestamp: datetime | None = None,
) -> Path:
    """Save rendered Markdown report to output_dir/YYYYMMDD-HHMMSS-<slug>.md."""
    ts = timestamp or datetime.now(timezone.utc)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{ts.strftime('%Y%m%d-%H%M%S')}-{_slugify(question)}.md"
    target = out_dir / filename
    target.write_text(markdown, encoding="utf-8")
    return target
