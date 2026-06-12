from __future__ import annotations

import unittest

from youtube_drive_study.youtube import clean_transcript_text


class TranscriptCleaningTests(unittest.TestCase):
    def test_removes_music_notes_and_bracket_tags(self):
        self.assertEqual(clean_transcript_text("[Music] ♪ Hello world ♪"), "Hello world")

    def test_drops_non_text_segments(self):
        self.assertEqual(clean_transcript_text("♪♪♪"), "")


if __name__ == "__main__":
    unittest.main()
