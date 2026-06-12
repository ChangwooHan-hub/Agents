from __future__ import annotations

import unittest
from unittest.mock import patch

from youtube_drive_study.models import TranscriptSegment
from youtube_drive_study.transcribe import load_transcript_segments


class TranscribeTests(unittest.TestCase):
    @patch("youtube_drive_study.transcribe.transcribe_with_whisper")
    @patch("youtube_drive_study.transcribe.fetch_youtube_transcript")
    def test_uses_youtube_transcript_when_available(self, fetch_mock, whisper_mock):
        fetch_mock.return_value = [TranscriptSegment(0.0, 2.0, "caption text")]

        result = load_transcript_segments(
            source_type="youtube",
            video_id="dQw4w9WgXcQ",
            video_path="video.mp4",
            languages=("en",),
            whisper_model="medium",
        )

        self.assertEqual(result[0].text, "caption text")
        whisper_mock.assert_not_called()

    @patch("youtube_drive_study.transcribe.transcribe_with_whisper")
    @patch("youtube_drive_study.transcribe.fetch_youtube_transcript")
    def test_falls_back_to_whisper_when_youtube_transcript_missing(self, fetch_mock, whisper_mock):
        fetch_mock.return_value = []
        whisper_mock.return_value = [TranscriptSegment(0.0, 1.0, "whisper text")]

        result = load_transcript_segments(
            source_type="youtube",
            video_id="dQw4w9WgXcQ",
            video_path="video.mp4",
            languages=("en",),
            whisper_model="medium",
        )

        self.assertEqual(result[0].text, "whisper text")


if __name__ == "__main__":
    unittest.main()
