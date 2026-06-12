from __future__ import annotations

import re

from youtube_drive_study.models import StudySection, TranscriptSegment
from youtube_drive_study.notes import summarize_lines


def build_study_sections(
    segments: list[TranscriptSegment],
    min_window_seconds: int = 120,
    max_window_seconds: int = 420,
    min_chars: int = 180,
) -> list[StudySection]:
    if not segments:
        return []

    grouped: list[list[TranscriptSegment]] = []
    current: list[TranscriptSegment] = []

    for segment in segments:
        if not current:
            current = [segment]
            continue

        current_start = current[0].start_seconds
        elapsed = segment.start_seconds - current_start
        text_length = len(" ".join(item.text for item in current))
        if elapsed >= max_window_seconds or (elapsed >= min_window_seconds and text_length >= min_chars):
            grouped.append(current)
            current = [segment]
        else:
            current.append(segment)

    if current:
        grouped.append(current)

    return [_build_section(index + 1, group) for index, group in enumerate(grouped)]


def _build_section(index: int, segments: list[TranscriptSegment]) -> StudySection:
    start_seconds = segments[0].start_seconds
    last = segments[-1]
    end_seconds = last.start_seconds + last.duration_seconds
    if end_seconds <= start_seconds:
        end_seconds = start_seconds + 1

    midpoint = start_seconds + ((end_seconds - start_seconds) / 2)
    representative = min(segments, key=lambda segment: abs(segment.start_seconds - midpoint)).start_seconds
    texts = [segment.text for segment in segments]
    excerpt = summarize_lines(texts, max_length=700)
    summary = summarize_lines(texts, max_length=260)
    key_points = build_key_points(texts)
    title = build_section_title(index, texts)
    return StudySection(
        index=index,
        title=title,
        start_seconds=start_seconds,
        end_seconds=end_seconds,
        representative_seconds=representative,
        summary=summary,
        key_points=key_points,
        transcript_excerpt=excerpt,
    )


def build_key_points(texts: list[str], limit: int = 4) -> list[str]:
    sentences = split_sentences(" ".join(texts))
    points = [sentence for sentence in sentences if len(sentence) > 20][:limit]
    if points:
        return points
    return [summarize_lines(texts, max_length=140)]


def build_section_title(index: int, texts: list[str]) -> str:
    sentences = split_sentences(" ".join(texts))
    source = sentences[0] if sentences else "Study section"
    words = re.findall(r"[A-Za-z0-9_\uac00-\ud7a3-]+", source)
    title = " ".join(words[:7]).strip()
    return title or f"Section {index}"


def split_sentences(text: str) -> list[str]:
    return [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+|\n+", text) if sentence.strip()]
