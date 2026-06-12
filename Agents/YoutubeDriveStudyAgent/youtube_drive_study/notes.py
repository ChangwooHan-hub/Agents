from __future__ import annotations

import re
from collections import Counter

from youtube_drive_study.models import CaptureArtifact, StudyNote, StudySection, TranscriptSegment, VideoMaterial


STOPWORDS = {
    "the",
    "and",
    "that",
    "this",
    "with",
    "from",
    "have",
    "will",
    "your",
    "about",
    "into",
    "there",
    "they",
    "them",
    "what",
    "when",
    "where",
    "which",
    "then",
    "than",
    "also",
    "video",
    "you",
    "for",
    "are",
    "but",
    "not",
    "how",
    "was",
    "were",
    "has",
    "had",
    "can",
    "our",
    "their",
}


def build_study_note(
    material: VideoMaterial,
    sections: list[StudySection] | None = None,
    captures: list[CaptureArtifact] | None = None,
) -> StudyNote:
    slug = slugify(material.title)
    if sections is None:
        return build_legacy_study_note(material, slug)

    captures_by_section = {capture.section_index: capture for capture in captures or []}
    lines = [
        f"# {material.title}",
        "",
        f"- Source: {material.url}",
        f"- Channel: {material.author}",
        f"- Sections: {len(sections)}",
        "",
        "## Study Sections",
    ]

    for section in sections:
        capture = captures_by_section.get(section.index)
        lines.extend(
            [
                "",
                f"### {section.index:03d}. {section.title}",
                f"- Time: {format_timestamp(section.start_seconds)} - {format_timestamp(section.end_seconds)}",
            ]
        )
        if capture and capture.image_path:
            lines.append(f"- Capture: ../captures/{capture.image_path.name}")
        elif capture and capture.error:
            lines.append(f"- Capture: unavailable ({capture.error})")
        lines.extend(["", section.summary, "", "Key points:"])
        lines.extend(f"- {point}" for point in section.key_points)
        lines.extend(["", "Transcript excerpt:", "", f"> {section.transcript_excerpt}"])

    lines.extend(["", "## Transcript Appendix"])
    lines.extend(f"- {format_timestamp(segment.start_seconds)} {segment.text}" for segment in material.segments)
    lines.append("")
    return StudyNote(title=material.title, safe_slug=slug, markdown="\n".join(lines))


def build_legacy_study_note(material: VideoMaterial, slug: str) -> StudyNote:
    overview = build_overview(material)
    key_ideas = extract_key_ideas(material)
    timeline = build_timeline(material.segments)
    questions = build_study_questions(material, key_ideas)
    actions = build_action_items(material, key_ideas)
    transcript = build_transcript_appendix(material.segments)

    lines = [
        f"# {material.title}",
        "",
        f"- Source: {material.url}",
        f"- Channel: {material.author}",
        "",
        "## Overview",
        overview,
        "",
        "## Key Ideas",
    ]
    lines.extend(f"- {idea}" for idea in key_ideas)
    lines.extend(["", "## Timeline Notes", timeline, "", "## Study Questions"])
    lines.extend(f"- {question}" for question in questions)
    lines.extend(["", "## Action Items"])
    lines.extend(f"- {action}" for action in actions)
    lines.extend(["", "## Transcript Appendix", transcript, ""])
    return StudyNote(title=material.title, safe_slug=slug, markdown="\n".join(lines))


def build_overview(material: VideoMaterial) -> str:
    sentences = split_sentences(material.transcript_text)
    selected = sentences[:3]
    if not selected:
        return "Transcript was available, but no clear overview sentences were extracted."
    return " ".join(selected)


def extract_key_ideas(material: VideoMaterial, limit: int = 5) -> list[str]:
    keywords = extract_keywords(material.transcript_text, limit=limit)
    if not keywords:
        return ["Review the transcript appendix and rewrite the main ideas manually."]
    return [f"Pay attention to `{keyword}` and how it is explained in the video." for keyword in keywords]


def build_timeline(segments: list[TranscriptSegment], window_seconds: int = 300) -> str:
    if not segments:
        return "- No timeline segments were generated."

    groups: list[tuple[float, list[str]]] = []
    current_start = segments[0].start_seconds
    current_lines: list[str] = []
    current_end = current_start + window_seconds

    for segment in segments:
        if segment.start_seconds >= current_end and current_lines:
            groups.append((current_start, current_lines))
            current_start = segment.start_seconds
            current_end = current_start + window_seconds
            current_lines = []
        current_lines.append(segment.text)

    if current_lines:
        groups.append((current_start, current_lines))

    lines: list[str] = []
    for start_seconds, texts in groups:
        lines.append(f"- {format_timestamp(start_seconds)}: {summarize_lines(texts)}")
    return "\n".join(lines)


def build_study_questions(material: VideoMaterial, key_ideas: list[str]) -> list[str]:
    keywords = extract_keywords(material.transcript_text, limit=3)
    if not keywords:
        return ["What is the single most important concept from this video?"]
    return [f"Can I explain `{keyword}` in my own words without looking at the transcript?" for keyword in keywords]


def build_action_items(material: VideoMaterial, key_ideas: list[str]) -> list[str]:
    keywords = extract_keywords(material.transcript_text, limit=3)
    if not keywords:
        return ["Rewatch the video and annotate the transcript appendix."]
    return [f"Find one external reference or example related to `{keyword}`." for keyword in keywords]


def build_transcript_appendix(segments: list[TranscriptSegment]) -> str:
    return "\n".join(f"- {format_timestamp(segment.start_seconds)} {segment.text}" for segment in segments)


def split_sentences(text: str) -> list[str]:
    return [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+|\n+", text) if sentence.strip()]


def extract_keywords(text: str, limit: int = 5) -> list[str]:
    counter: Counter[str] = Counter()
    for token in re.findall(r"[A-Za-z0-9_\uac00-\ud7a3][A-Za-z0-9_\uac00-\ud7a3-]{1,30}", text.casefold()):
        if token in STOPWORDS or token.isdigit():
            continue
        counter[token] += 1
    return [keyword for keyword, _count in counter.most_common(limit)]


def summarize_lines(lines: list[str], max_length: int = 220) -> str:
    text = " ".join(lines)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_length:
        return text
    return text[: max_length - 3].rstrip() + "..."


def slugify(title: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_\uac00-\ud7a3-]+", "-", title.strip())
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    return slug or "youtube-study-note"


def format_timestamp(total_seconds: float) -> str:
    seconds = int(total_seconds)
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"
