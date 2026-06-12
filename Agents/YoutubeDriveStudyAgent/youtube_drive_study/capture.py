from __future__ import annotations

import subprocess
from pathlib import Path

from youtube_drive_study.models import CaptureArtifact, StudySection
from youtube_drive_study.notes import slugify


def build_capture_filename(index: int, slug: str) -> str:
    cleaned = slugify(slug).lower() or "section"
    return f"{index:03d}_{cleaned}.jpg"


def capture_sections(video_path: Path, sections: list[StudySection], captures_dir: Path) -> list[CaptureArtifact]:
    captures_dir.mkdir(parents=True, exist_ok=True)
    captures: list[CaptureArtifact] = []
    for section in sections:
        image_path = captures_dir / build_capture_filename(section.index, section.title)
        try:
            capture_frame(video_path, section.representative_seconds, image_path)
            captures.append(CaptureArtifact(section.index, section.representative_seconds, image_path))
        except Exception as exc:
            captures.append(CaptureArtifact(section.index, section.representative_seconds, None, str(exc)))
    return captures


def capture_frame(video_path: Path, timestamp_seconds: float, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{timestamp_seconds:.3f}",
        "-i",
        str(video_path),
        "-frames:v",
        "1",
        "-q:v",
        "2",
        str(output_path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "ffmpeg frame capture failed")
