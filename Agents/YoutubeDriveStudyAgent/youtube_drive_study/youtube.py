from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

import requests

from youtube_drive_study.models import TranscriptSegment, VideoMaterial


OEMBED_URL = "https://www.youtube.com/oembed"
YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")
BRACKETED_TAG_RE = re.compile(r"\[(?:[^\]]+)\]|\((?:[^\)]+)\)")
MUSIC_NOTE_RE = re.compile(r"[\u266a\u266b]+")


def collect_video_study_material(url: str, languages: tuple[str, ...]) -> VideoMaterial:
    video_id = extract_video_id(url)
    title, author = fetch_video_metadata(url)
    segments = fetch_transcript(video_id, languages)
    if not segments:
        raise RuntimeError(f"No transcript segments were found for video {video_id}.")
    return VideoMaterial(video_id=video_id, url=normalize_video_url(video_id), title=title, author=author, segments=segments)


def extract_video_id(url_or_id: str) -> str:
    candidate = url_or_id.strip()
    if YOUTUBE_ID_RE.fullmatch(candidate):
        return candidate

    parsed = urlparse(candidate)
    host = parsed.netloc.casefold()
    if host in {"youtu.be", "www.youtu.be"}:
        video_id = parsed.path.strip("/")
    elif "youtube.com" in host:
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif parsed.path.startswith("/shorts/") or parsed.path.startswith("/embed/"):
            video_id = parsed.path.rstrip("/").split("/")[-1]
        else:
            video_id = ""
    else:
        video_id = ""

    if not YOUTUBE_ID_RE.fullmatch(video_id):
        raise ValueError(f"Unsupported YouTube URL or video ID: {url_or_id}")
    return video_id


def normalize_video_url(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"


def fetch_video_metadata(url: str) -> tuple[str, str]:
    response = requests.get(OEMBED_URL, params={"url": url, "format": "json"}, timeout=15)
    response.raise_for_status()
    payload = response.json()
    return str(payload.get("title") or "Untitled Video"), str(payload.get("author_name") or "")


def fetch_transcript(video_id: str, languages: tuple[str, ...]) -> list[TranscriptSegment]:
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError as exc:
        raise RuntimeError("Transcript retrieval requires youtube-transcript-api. Install requirements.txt first.") from exc

    fetched = YouTubeTranscriptApi().fetch(video_id, languages=list(languages))
    segments: list[TranscriptSegment] = []
    for item in fetched:
        text = clean_transcript_text(getattr(item, "text", ""))
        if not text:
            continue
        segments.append(
            TranscriptSegment(
                start_seconds=float(getattr(item, "start", 0.0)),
                duration_seconds=float(getattr(item, "duration", 0.0)),
                text=text,
            )
        )
    return segments


def clean_transcript_text(text: str) -> str:
    cleaned = text or ""
    cleaned = MUSIC_NOTE_RE.sub(" ", cleaned)
    cleaned = BRACKETED_TAG_RE.sub(" ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(re.findall(r"[A-Za-z0-9_\uac00-\ud7a3]", cleaned)) < 2:
        return ""
    return cleaned
