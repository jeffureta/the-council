from pathlib import Path

import pytest

from the_council.youtube import (
    TranscriptSegment,
    YouTubeError,
    build_expert_research_prompt,
    clean_transcript,
    compress_to_token_budget,
    estimate_tokens,
    extract_video_id,
    fetch_youtube_video,
)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=42s", "dQw4w9WgXcQ"),
        ("https://youtu.be/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://youtu.be/dQw4w9WgXcQ?si=abc123", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("https://www.youtube.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
        ("dQw4w9WgXcQ", "dQw4w9WgXcQ"),
    ],
)
def test_extract_video_id_valid(raw: str, expected: str) -> None:
    assert extract_video_id(raw) == expected


@pytest.mark.parametrize("raw", ["", "not-a-url", "https://example.com/watch?v=12345678901"])
def test_extract_video_id_invalid(raw: str) -> None:
    with pytest.raises(YouTubeError):
        extract_video_id(raw)


def test_clean_transcript_strips_noise_dedups_and_adds_sparse_anchors() -> None:
    segments = [
        TranscriptSegment(text="[Music] Hello everyone.", start=0.0, duration=3.0),
        TranscriptSegment(text="Hello everyone.", start=3.0, duration=2.0),
        TranscriptSegment(text="(applause) Today we talk about SQLite.", start=5.0, duration=4.0),
        TranscriptSegment(text="Use WAL mode for concurrency.", start=125.0, duration=4.0),
    ]
    cleaned = clean_transcript(segments, anchor_interval_sec=120)
    assert "[Music]" not in cleaned
    assert "(applause)" not in cleaned
    assert cleaned.count("Hello everyone.") == 1
    assert "[00:00]" in cleaned
    assert "[02:05]" in cleaned
    assert "SQLite" in cleaned
    assert "WAL mode" in cleaned


def test_estimate_tokens_positive_and_monotonic() -> None:
    assert estimate_tokens("") == 0
    short = estimate_tokens("hello world")
    longer = estimate_tokens("hello world " * 20)
    assert 0 < short < longer


def test_compress_to_token_budget_leaves_short_text_intact() -> None:
    text = "Short expert insight about distributed systems."
    compressed, truncated = compress_to_token_budget(text, max_tokens=200)
    assert compressed == text
    assert truncated is False


def test_compress_to_token_budget_truncates_with_head_middle_tail() -> None:
    words = [f"w{i}" for i in range(2000)]
    text = " ".join(words)
    compressed, truncated = compress_to_token_budget(text, max_tokens=200)
    assert truncated is True
    assert "w0" in compressed
    assert "w1999" in compressed
    assert "[... omitted" in compressed
    assert estimate_tokens(compressed) <= 240  # allow marker overhead margin


def test_fetch_youtube_video_caches_and_respects_no_cache(tmp_path: Path) -> None:
    calls = {"transcript": 0, "meta": 0}

    def fake_transcript(video_id: str) -> list[TranscriptSegment]:
        calls["transcript"] += 1
        return [TranscriptSegment(text="Key insight from expert.", start=0.0, duration=5.0)]

    def fake_meta(url: str) -> tuple[str, str]:
        calls["meta"] += 1
        return ("SQLite Deep Dive", "Expert Channel")

    v1 = fetch_youtube_video(
        "https://youtu.be/dQw4w9WgXcQ",
        max_tokens=1000,
        cache_dir=tmp_path,
        use_cache=True,
        transcript_fetcher=fake_transcript,
        metadata_fetcher=fake_meta,
    )
    assert v1.from_cache is False
    assert v1.title == "SQLite Deep Dive"
    assert v1.author == "Expert Channel"
    assert calls["transcript"] == 1

    v2 = fetch_youtube_video(
        "https://youtu.be/dQw4w9WgXcQ",
        max_tokens=1000,
        cache_dir=tmp_path,
        use_cache=True,
        transcript_fetcher=fake_transcript,
        metadata_fetcher=fake_meta,
    )
    assert v2.from_cache is True
    assert v2.title == "SQLite Deep Dive"
    assert calls["transcript"] == 1

    v3 = fetch_youtube_video(
        "https://youtu.be/dQw4w9WgXcQ",
        max_tokens=1000,
        cache_dir=tmp_path,
        use_cache=False,
        transcript_fetcher=fake_transcript,
        metadata_fetcher=fake_meta,
    )
    assert v3.from_cache is False
    assert calls["transcript"] == 2


def test_build_expert_research_prompt_structure() -> None:
    video = fetch_youtube_video(
        "https://youtu.be/dQw4w9WgXcQ",
        max_tokens=500,
        cache_dir=None,
        use_cache=False,
        transcript_fetcher=lambda _vid: [
            TranscriptSegment(text="WAL mode beats rollback journal.", start=0.0, duration=4.0)
        ],
        metadata_fetcher=lambda _url: ("SQLite Concurrency", "Dr. DB"),
    )
    prompt = build_expert_research_prompt("Should we adopt WAL mode?", [video])
    assert "Should we adopt WAL mode?" in prompt
    assert "SQLite Concurrency" in prompt
    assert "Dr. DB" in prompt
    assert "WAL mode beats rollback journal." in prompt
    assert "deep-dive" in prompt.lower() or "evaluate" in prompt.lower()
