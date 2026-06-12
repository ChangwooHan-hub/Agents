from __future__ import annotations

import unittest

from youtube_drive_study.models import TranscriptSegment, VideoMaterial
from youtube_drive_study.notes import build_study_note, format_timestamp, slugify


def sample_material() -> VideoMaterial:
    return VideoMaterial(
        video_id="dQw4w9WgXcQ",
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        title="Sample Study Video",
        author="OpenAI",
        segments=[
            TranscriptSegment(0.0, 10.0, "This video explains battery management systems and safety tradeoffs."),
            TranscriptSegment(65.0, 10.0, "The speaker compares thermal design, charging speed, and reliability."),
            TranscriptSegment(320.0, 10.0, "A practical example shows how to evaluate design assumptions."),
        ],
    )


class NotesTests(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(slugify("Battery Safety / Design"), "Battery-Safety-Design")

    def test_format_timestamp(self):
        self.assertEqual(format_timestamp(65), "01:05")
        self.assertEqual(format_timestamp(3665), "01:01:05")

    def test_build_study_note_contains_sections(self):
        note = build_study_note(sample_material())
        self.assertIn("# Sample Study Video", note.markdown)
        self.assertIn("## Overview", note.markdown)
        self.assertIn("## Timeline Notes", note.markdown)
        self.assertIn("## Study Questions", note.markdown)
        self.assertIn("## Transcript Appendix", note.markdown)


if __name__ == "__main__":
    unittest.main()
