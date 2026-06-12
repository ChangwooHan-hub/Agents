from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class TranscriptSegment:
    start_seconds: float
    duration_seconds: float
    text: str


@dataclass(frozen=True)
class VideoMaterial:
    video_id: str
    url: str
    title: str
    author: str
    segments: list[TranscriptSegment]
    video_path: Path | None = None
    duration_seconds: float | None = None

    @property
    def transcript_text(self) -> str:
        return " ".join(segment.text for segment in self.segments).strip()


@dataclass(frozen=True)
class StudyNote:
    title: str
    safe_slug: str
    markdown: str


@dataclass(frozen=True)
class VideoSource:
    source_type: str
    source_value: str
    video_id: str | None = None
    video_path: Path | None = None
    title: str | None = None
    author: str | None = None
    duration_seconds: float | None = None


@dataclass(frozen=True)
class StudySection:
    index: int
    title: str
    start_seconds: float
    end_seconds: float
    representative_seconds: float
    summary: str
    key_points: list[str]
    transcript_excerpt: str


@dataclass(frozen=True)
class CaptureArtifact:
    section_index: int
    timestamp_seconds: float
    image_path: Path | None
    error: str | None = None


@dataclass(frozen=True)
class GoogleDocUpload:
    document_id: str
    web_view_link: str
