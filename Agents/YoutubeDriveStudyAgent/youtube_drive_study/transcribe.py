from __future__ import annotations

from pathlib import Path

from youtube_drive_study.models import TranscriptSegment
from youtube_drive_study.youtube import fetch_transcript


def load_transcript_segments(
    source_type: str,
    video_id: str | None,
    video_path: str | Path | None,
    languages: tuple[str, ...],
    whisper_model: str,
) -> list[TranscriptSegment]:
    if source_type == "youtube" and video_id:
        segments = fetch_youtube_transcript(video_id, languages)
        if segments:
            return segments

    if not video_path:
        raise RuntimeError("A local video path is required for Whisper transcription fallback.")
    return transcribe_with_whisper(Path(video_path), whisper_model)


def fetch_youtube_transcript(video_id: str, languages: tuple[str, ...]) -> list[TranscriptSegment]:
    try:
        return fetch_transcript(video_id, languages)
    except Exception:
        return []


def transcribe_with_whisper(video_path: Path, whisper_model: str) -> list[TranscriptSegment]:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Whisper fallback requires faster-whisper. Install requirements.txt first.") from exc

    model = WhisperModel(whisper_model, device="auto", compute_type="auto")
    segments, _info = model.transcribe(str(video_path), vad_filter=True)
    result: list[TranscriptSegment] = []
    for segment in segments:
        text = " ".join(str(getattr(segment, "text", "")).split())
        if not text:
            continue
        start = float(getattr(segment, "start", 0.0))
        end = float(getattr(segment, "end", start))
        result.append(TranscriptSegment(start_seconds=start, duration_seconds=max(end - start, 0.0), text=text))
    return result
