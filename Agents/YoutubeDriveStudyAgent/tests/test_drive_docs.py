from __future__ import annotations

import unittest

from youtube_drive_study.drive_docs import build_insert_text_requests
from youtube_drive_study.models import StudyNote


class DriveDocsTests(unittest.TestCase):
    def test_build_insert_text_requests(self):
        note = StudyNote(title="Video", safe_slug="video", markdown="# Heading\nBody")
        requests = build_insert_text_requests(note.markdown)
        self.assertEqual(requests[0]["insertText"]["location"]["index"], 1)
        self.assertEqual(requests[0]["insertText"]["text"], "# Heading\nBody")


if __name__ == "__main__":
    unittest.main()
