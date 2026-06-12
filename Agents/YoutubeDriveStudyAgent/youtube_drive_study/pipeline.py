from __future__ import annotations

import json
from pathlib import Path

from youtube_drive_study.capture import capture_sections
from youtube_drive_study.config import LocalStudyConfig
from youtube_drive_study.models import CaptureArtifact, TranscriptSegment, VideoMaterial
from youtube_drive_study.notes import build_study_note, slugify
from youtube_drive_study.segmenter import build_study_sections
from youtube_drive_study.slides_manifest import build_slide_manifest_from_sections, run_slide_builder, write_slide_manifest
from youtube_drive_study.sources import normalize_source, resolve_video_source, write_source_metadata
from youtube_drive_study.transcribe import load_transcript_segments


def build_study_pack(
    input_url: str | None = None,
    input_file: str | None = None,
    output_dir: str | Path = "output",
    languages: tuple[str, ...] = ("ko", "en"),
    whisper_model: str = "medium",
    transcript_segments: list[TranscriptSegment] | None = None,
    skip_captures: bool = False,
    skip_slides: bool = False,
    keep_video: bool = True,
) -> dict[str, str | None]:
    config = LocalStudyConfig.from_sources(
        output_dir=output_dir,
        transcript_languages=languages,
        whisper_model=whisper_model,
        keep_video=keep_video,
        skip_captures=skip_captures,
        skip_slides=skip_slides,
    )

    source = normalize_source(url=input_url, file_path=input_file)
    preliminary_slug = slugify(source.video_id or Path(source.source_value).stem)
    run_dir = config.output_dir / preliminary_slug
    source_dir = run_dir / "source"
    captures_dir = run_dir / "captures"
    notes_dir = run_dir / "notes"
    slides_dir = run_dir / "slides"

    resolved_source = resolve_video_source(source, source_dir, keep_video=config.keep_video)
    title = resolved_source.title or source.video_id or Path(source.source_value).stem
    author = resolved_source.author or ""

    if transcript_segments is None:
        transcript_segments = load_transcript_segments(
            source_type=resolved_source.source_type,
            video_id=resolved_source.video_id,
            video_path=resolved_source.video_path,
            languages=config.transcript_languages,
            whisper_model=config.whisper_model,
        )
    if not transcript_segments:
        raise RuntimeError("No transcript segments were available.")

    material = VideoMaterial(
        video_id=resolved_source.video_id or "",
        url=resolved_source.source_value,
        title=title,
        author=author,
        segments=transcript_segments,
        video_path=resolved_source.video_path,
        duration_seconds=resolved_source.duration_seconds,
    )
    sections = build_study_sections(transcript_segments)
    captures: list[CaptureArtifact] = []
    if not config.skip_captures and resolved_source.video_path:
        captures = capture_sections(resolved_source.video_path, sections, captures_dir)

    notes_dir.mkdir(parents=True, exist_ok=True)
    note = build_study_note(material, sections, captures)
    notes_path = notes_dir / "study_note.md"
    notes_path.write_text(note.markdown, encoding="utf-8")

    source_dir.mkdir(parents=True, exist_ok=True)
    transcript_path = source_dir / "transcript.json"
    transcript_path.write_text(
        json.dumps([segment.__dict__ for segment in transcript_segments], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    write_source_metadata(resolved_source, source_dir / "metadata.json")

    slides_path: Path | None = None
    manifest_path: Path | None = None
    slide_error: str | None = None
    if not config.skip_slides:
        slides_path = slides_dir / "study_slides.pptx"
        manifest = build_slide_manifest_from_sections(material, sections, captures, slides_path)
        manifest_path = slides_dir / "slide_manifest.json"
        write_slide_manifest(manifest, manifest_path)
        try:
            run_slide_builder(manifest_path)
        except Exception as exc:
            slide_error = str(exc)
    else:
        slides_dir.mkdir(parents=True, exist_ok=True)

    cleanup_downloaded_video(resolved_source.source_type, resolved_source.video_path, source_dir, config.keep_video)

    artifacts_path = run_dir / "artifacts.json"
    artifacts = {
        "title": material.title,
        "source": material.url,
        "notes_path": str(notes_path),
        "transcript_path": str(transcript_path),
        "captures_dir": str(captures_dir) if captures else None,
        "manifest_path": str(manifest_path) if manifest_path else None,
        "slides_path": str(slides_path) if slides_path else None,
        "slide_error": slide_error,
    }
    artifacts_path.write_text(json.dumps(artifacts, ensure_ascii=False, indent=2), encoding="utf-8")
    artifacts["artifacts_path"] = str(artifacts_path)
    return artifacts


def cleanup_downloaded_video(source_type: str, video_path: Path | None, source_dir: Path, keep_video: bool) -> None:
    if keep_video or source_type != "youtube" or not video_path:
        return
    try:
        resolved_video = video_path.resolve()
        resolved_source_dir = source_dir.resolve()
    except FileNotFoundError:
        return
    if resolved_video.exists() and str(resolved_video).startswith(str(resolved_source_dir)):
        resolved_video.unlink()
