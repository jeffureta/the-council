"""Token-efficient YouTube transcript extraction, caching, and research brief formatting."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import re
from typing import Any, Callable
import urllib.error
import urllib.parse
import urllib.request

_VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
_NOISE_TAG_RE = re.compile(r"(\[[^\]]*\]|\([^\)]*\))")
_WHITESPACE_RE = re.compile(r"\s+")
_OMISSION_MARKER = "[... omitted for token efficiency ...]"
_ALLOWED_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}


class YouTubeError(RuntimeError):
    """Raised when a YouTube URL is invalid or its transcript cannot be fetched."""


@dataclass(frozen=True)
class TranscriptSegment:
    """Single caption segment from a YouTube transcript."""

    text: str
    start: float
    duration: float = 0.0


@dataclass(frozen=True)
class YouTubeVideo:
    """Extracted and token-optimized YouTube video ready for LLM research."""

    video_id: str
    url: str
    title: str
    author: str
    transcript: str
    raw_tokens: int
    compressed_tokens: int
    truncated: bool
    from_cache: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def extract_video_id(url_or_id: str) -> str:
    """Extract an 11-character YouTube video ID from a URL or bare ID."""
    raw = (url_or_id or "").strip()
    if not raw:
        raise YouTubeError("Empty YouTube URL or video ID.")
    if _VIDEO_ID_RE.match(raw):
        return raw

    parsed = urllib.parse.urlparse(raw)
    host = (parsed.hostname or "").lower()
    if host not in _ALLOWED_HOSTS:
        raise YouTubeError(f"Unsupported or invalid YouTube URL: {raw}")

    if host == "youtu.be":
        candidate = parsed.path.lstrip("/").split("/")[0]
    elif parsed.path == "/watch":
        candidate = urllib.parse.parse_qs(parsed.query).get("v", [""])[0]
    elif parsed.path.startswith(("/shorts/", "/embed/", "/live/")):
        parts = [p for p in parsed.path.split("/") if p]
        candidate = parts[1] if len(parts) >= 2 else ""
    else:
        candidate = ""

    if not _VIDEO_ID_RE.match(candidate):
        raise YouTubeError(f"Could not extract a valid 11-char video ID from: {raw}")
    return candidate


def estimate_tokens(text: str) -> int:
    """Fast, dependency-free token estimate (~4 chars/token)."""
    cleaned = text.strip()
    if not cleaned:
        return 0
    return max(1, math.ceil(len(cleaned) / 4))


def _format_timestamp(seconds: float) -> str:
    total = max(0, int(seconds))
    mins, secs = divmod(total, 60)
    return f"[{mins:02d}:{secs:02d}]"


def clean_transcript(
    segments: list[TranscriptSegment],
    anchor_interval_sec: int = 120,
) -> str:
    """Strip non-speech tags, deduplicate adjacent repeats, and insert sparse [MM:SS] anchors."""
    chunks: list[str] = []
    last_text = ""
    next_anchor = 0.0

    for seg in segments:
        cleaned = _NOISE_TAG_RE.sub(" ", seg.text)
        cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
        if not cleaned or cleaned.lower() == last_text.lower():
            continue
        last_text = cleaned

        if anchor_interval_sec > 0 and seg.start >= next_anchor:
            chunks.append(f"{_format_timestamp(seg.start)} {cleaned}")
            next_anchor = seg.start + anchor_interval_sec
        else:
            chunks.append(cleaned)

    return " ".join(chunks)


def compress_to_token_budget(text: str, max_tokens: int) -> tuple[str, bool]:
    """Keep text intact if within budget; otherwise sample head, middle, and tail."""
    if max_tokens <= 0:
        return "", bool(text.strip())
    if estimate_tokens(text) <= max_tokens:
        return text, False

    words = text.split()
    marker_budget = estimate_tokens(_OMISSION_MARKER) * 2
    target_chars = max(120, (max_tokens - marker_budget) * 4)
    avg_word_chars = max(1.0, len(text) / max(1, len(words)))
    total_words = max(6, int(target_chars / avg_word_chars))

    head_n = max(2, int(total_words * 0.35))
    mid_n = max(2, int(total_words * 0.35))
    tail_n = max(2, total_words - head_n - mid_n)

    if head_n + mid_n + tail_n >= len(words):
        return text, False

    mid_start = (len(words) - mid_n) // 2
    head = " ".join(words[:head_n])
    middle = " ".join(words[mid_start : mid_start + mid_n])
    tail = " ".join(words[-tail_n:])
    compressed = f"{head} {_OMISSION_MARKER} {middle} {_OMISSION_MARKER} {tail}"
    return compressed, True


def _default_transcript_fetcher(video_id: str) -> list[TranscriptSegment]:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError as exc:
        raise YouTubeError(
            "youtube-transcript-api is not installed. Run: pip install youtube-transcript-api"
        ) from exc

    try:
        api = YouTubeTranscriptApi()
        fetched = api.fetch(video_id)
        return [
            TranscriptSegment(
                text=str(getattr(item, "text", "")),
                start=float(getattr(item, "start", 0.0)),
                duration=float(getattr(item, "duration", 0.0)),
            )
            for item in fetched
        ]
    except Exception as exc:
        raise YouTubeError(
            f"Could not fetch transcript for '{video_id}'. Captions may be disabled or unavailable. ({exc})"
        ) from exc


def _default_metadata_fetcher(url: str) -> tuple[str, str]:
    oembed_url = (
        "https://www.youtube.com/oembed?url="
        f"{urllib.parse.quote(url, safe='')}&format=json"
    )
    req = urllib.request.Request(oembed_url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return str(data.get("title", "")).strip(), str(data.get("author_name", "")).strip()
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return "", ""


def fetch_youtube_video(
    url_or_id: str,
    *,
    max_tokens: int = 3000,
    anchor_interval_sec: int = 120,
    cache_dir: Path | None = Path(".cache/youtube"),
    use_cache: bool = True,
    transcript_fetcher: Callable[[str], list[TranscriptSegment]] | None = None,
    metadata_fetcher: Callable[[str], tuple[str, str]] | None = None,
) -> YouTubeVideo:
    """Fetch, cache, clean, and token-compress a YouTube video transcript."""
    video_id = extract_video_id(url_or_id)
    canonical_url = f"https://www.youtube.com/watch?v={video_id}"
    cache_file = (cache_dir / f"{video_id}.json") if cache_dir is not None else None

    from_cache = False
    if use_cache and cache_file is not None and cache_file.exists():
        cached = json.loads(cache_file.read_text(encoding="utf-8"))
        title = str(cached.get("title", ""))
        author = str(cached.get("author", ""))
        segments = [
            TranscriptSegment(
                text=str(s["text"]),
                start=float(s["start"]),
                duration=float(s.get("duration", 0.0)),
            )
            for s in cached.get("segments", [])
        ]
        from_cache = True
    else:
        t_fetch = transcript_fetcher or _default_transcript_fetcher
        m_fetch = metadata_fetcher or _default_metadata_fetcher
        segments = t_fetch(video_id)
        title, author = m_fetch(canonical_url)
        if cache_file is not None:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(
                json.dumps(
                    {
                        "video_id": video_id,
                        "url": canonical_url,
                        "title": title,
                        "author": author,
                        "segments": [asdict(s) for s in segments],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

    cleaned = clean_transcript(segments, anchor_interval_sec=anchor_interval_sec)
    raw_tokens = estimate_tokens(cleaned)
    compressed, truncated = compress_to_token_budget(cleaned, max_tokens=max_tokens)
    compressed_tokens = estimate_tokens(compressed)

    return YouTubeVideo(
        video_id=video_id,
        url=canonical_url,
        title=title or f"YouTube Video ({video_id})",
        author=author or "Unknown Author",
        transcript=compressed,
        raw_tokens=raw_tokens,
        compressed_tokens=compressed_tokens,
        truncated=truncated,
        from_cache=from_cache,
    )


def build_expert_research_prompt(question: str, videos: list[YouTubeVideo]) -> str:
    """Format a token-efficient Structured Expert-Review Brief for The Council."""
    lines = [
        f"QUESTION: {question.strip()}",
        "",
        "DIRECTIVE: Review the human expert source(s) below independently. "
        "Deep-dive into key claims, explicitly state what you agree with, "
        "challenge, or reject (with reasoning), and cite [MM:SS] timestamps when relevant.",
    ]
    for idx, video in enumerate(videos, start=1):
        trunc_note = " (compressed to budget)" if video.truncated else ""
        lines.extend(
            [
                "",
                f"--- SOURCE {idx}: {video.title} — {video.author} ---",
                f"URL: {video.url} | ~{video.compressed_tokens} tokens{trunc_note}",
                video.transcript,
            ]
        )
    return "\n".join(lines).strip()
