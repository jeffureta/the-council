from datetime import datetime, timezone
from pathlib import Path

from the_council.report import render_research_markdown, save_report


def test_render_research_markdown_includes_all_members_and_question() -> None:
    md = render_research_markdown(
        question="What is the best local SQLite backup strategy?",
        responses={
            "Meta": "Use `sqlite3 .backup` for online snapshots.",
            "G": "Use `VACUUM INTO` for atomic copies.",
            "O": "Combine `VACUUM INTO` with scheduled cron.",
        },
        channel_id="chan-1",
        timestamp=datetime(2026, 12, 15, 11, 0, 0, tzinfo=timezone.utc),
    )
    assert "# Research: What is the best local SQLite backup strategy?" in md
    assert "## Meta" in md
    assert "## G" in md
    assert "## O" in md
    assert "VACUUM INTO" in md
    assert "2026-12-15T11:00:00Z" in md


def test_save_report_writes_slugged_markdown_file(tmp_path: Path) -> None:
    out = save_report(
        output_dir=tmp_path,
        question="Compare Meta vs G vs O!",
        markdown="# Research\nHello",
        timestamp=datetime(2026, 12, 15, 11, 5, 0, tzinfo=timezone.utc),
    )
    assert out.exists()
    assert out.name == "20261215-110500-compare-meta-vs-g-vs-o.md"
    assert out.read_text(encoding="utf-8") == "# Research\nHello"
