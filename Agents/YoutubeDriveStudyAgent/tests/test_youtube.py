from __future__ import annotations

import unittest

from youtube_drive_study.youtube import extract_video_id


class YouTubeTests(unittest.TestCase):
    def test_extract_video_id_from_watch_url(self):
        self.assertEqual(extract_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ"), "dQw4w9WgXcQ")

    def test_extract_video_id_from_short_url(self):
        self.assertEqual(extract_video_id("https://youtu.be/dQw4w9WgXcQ"), "dQw4w9WgXcQ")

    def test_extract_video_id_from_shorts_url(self):
        self.assertEqual(extract_video_id("https://www.youtube.com/shorts/dQw4w9WgXcQ"), "dQw4w9WgXcQ")

    def test_rejects_invalid_url(self):
        with self.assertRaises(ValueError):
            extract_video_id("https://example.com/watch?v=bad")


if __name__ == "__main__":
    unittest.main()
