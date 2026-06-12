from __future__ import annotations

import json
import subprocess
from pathlib import Path

from youtube_drive_study.models import CaptureArtifact, StudySection, VideoMaterial
from youtube_drive_study.notes import format_timestamp


def build_slide_manifest(title: str, source: dict, slides: list[dict], output_path: str) -> dict:
    return {
        "title": title,
        "source": source,
        "slides": slides,
        "output_path": output_path,
    }


def build_slide_manifest_from_sections(
    material: VideoMaterial,
    sections: list[StudySection],
    captures: list[CaptureArtifact],
    output_path: Path,
) -> dict:
    captures_by_section = {capture.section_index: capture for capture in captures}
    slides: list[dict] = []
    for section in sections:
        capture = captures_by_section.get(section.index)
        notes = "\n".join(
            [
                f"Time: {format_timestamp(section.start_seconds)} - {format_timestamp(section.end_seconds)}",
                "",
                section.summary,
                "",
                "Transcript excerpt:",
                section.transcript_excerpt,
            ]
        )
        slides.append(
            {
                "title": section.title,
                "time_range": f"{format_timestamp(section.start_seconds)} - {format_timestamp(section.end_seconds)}",
                "summary": section.summary,
                "key_points": section.key_points,
                "image_path": str(capture.image_path.resolve()) if capture and capture.image_path else None,
                "notes": notes,
            }
        )
    return build_slide_manifest(
        title=material.title,
        source={"url": material.url, "author": material.author},
        slides=slides,
        output_path=str(output_path.resolve()),
    )


def write_slide_manifest(manifest: dict, manifest_path: Path) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def run_slide_builder(manifest_path: Path, builder_path: Path | None = None) -> None:
    builder = builder_path or Path(__file__).resolve().parents[1] / "slide_builder" / "build_slides.js"
    completed = subprocess.run(["node", str(builder), str(manifest_path)], capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or "Node slide builder failed")
