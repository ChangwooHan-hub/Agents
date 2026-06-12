from __future__ import annotations

import json
import subprocess
from pathlib import Path

from youtube_drive_study.models import VideoSource
from youtube_drive_study.notes import slugify
from youtube_drive_study.youtube import extract_video_id, fetch_video_metadata, normalize_video_url


def normalize_source(url: str | None = None, file_path: str | None = None) -> VideoSource:
    if url:
        video_id = extract_video_id(url)
        normalized_url = normalize_video_url(video_id)
        return VideoSource(source_type="youtube", source_value=normalized_url, video_id=video_id)
    if file_path:
        return VideoSource(source_type="local_file", source_value=file_path, video_path=Path(file_path))
    raise ValueError("Either url or file_path is required.")


def resolve_video_source(source: VideoSource, source_dir: Path, keep_video: bool = True) -> VideoSource:
    source_dir.mkdir(parents=True, exist_ok=True)
    if source.source_type == "local_file":
        if source.video_path is None:
            raise ValueError("Local file source is missing video_path.")
        if not source.video_path.exists():
            raise FileNotFoundError(f"Local video file not found: {source.video_path}")
        return VideoSource(
            source_type=source.source_type,
            source_value=source.source_value,
            video_path=source.video_path,
            title=source.video_path.stem,
            author="Local file",
        )

    if source.source_type != "youtube" or not source.video_id:
        raise ValueError(f"Unsupported source type: {source.source_type}")

    title, author = fetch_video_metadata(source.source_value)
    video_path = download_youtube_video(source.source_value, source_dir, title)
    return VideoSource(
        source_type="youtube",
        source_value=source.source_value,
        video_id=source.video_id,
        video_path=video_path,
        title=title,
        author=author,
    )


def download_youtube_video(url: str, output_dir: Path, title: str) -> Path:
    output_template = output_dir / f"{slugify(title)}.%(ext)s"
    command = [
        "yt-dlp",
        "-f",
        "bv*+ba/b",
        "--merge-output-format",
        "mp4",
        "-o",
        str(output_template),
        url,
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        raise RuntimeError(f"yt-dlp failed: {completed.stderr.strip()}")

    candidates = sorted(output_dir.glob(f"{slugify(title)}.*"))
    if not candidates:
        raise RuntimeError("yt-dlp completed but no video file was found.")
    return candidates[0]


def write_source_metadata(source: VideoSource, metadata_path: Path) -> None:
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source_type": source.source_type,
        "source_value": source.source_value,
        "video_id": source.video_id,
        "video_path": str(source.video_path) if source.video_path else None,
        "title": source.title,
        "author": source.author,
        "duration_seconds": source.duration_seconds,
    }
    metadata_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
