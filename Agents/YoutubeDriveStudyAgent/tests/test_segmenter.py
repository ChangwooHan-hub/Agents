from __future__ import annotations

import unittest

from youtube_drive_study.capture import build_capture_filename
from youtube_drive_study.models import TranscriptSegment
from youtube_drive_study.segmenter import build_study_sections


class SegmenterTests(unittest.TestCase):
    def test_groups_transcript_into_sections(self):
        sections = build_study_sections(
            [
                TranscriptSegment(0, 10, "Intro explanation for the first topic."),
                TranscriptSegment(45, 10, "More context and supporting detail."),
                TranscriptSegment(320, 10, "Next topic starts here with a different point."),
            ],
            min_window_seconds=60,
            max_window_seconds=240,
        )

        self.assertGreaterEqual(len(sections), 2)
        self.assertEqual(sections[0].index, 1)
        self.assertGreaterEqual(sections[0].representative_seconds, sections[0].start_seconds)

    def test_builds_ordered_capture_filename(self):
        self.assertEqual(build_capture_filename(1, "intro"), "001_intro.jpg")


if __name__ == "__main__":
    unittest.main()
