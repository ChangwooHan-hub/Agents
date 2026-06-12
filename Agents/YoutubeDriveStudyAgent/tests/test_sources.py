from __future__ import annotations

import unittest
from pathlib import Path

from youtube_drive_study.config import LocalStudyConfig
from youtube_drive_study.sources import normalize_source


class ConfigTests(unittest.TestCase):
    def test_builds_local_output_directory(self):
        config = LocalStudyConfig.from_sources(output_dir="output", whisper_model="medium")

        self.assertEqual(config.output_dir, Path("output"))
        self.assertEqual(config.whisper_model, "medium")
        self.assertEqual(config.transcript_languages, ("ko", "en"))


class SourceTests(unittest.TestCase):
    def test_normalizes_youtube_source(self):
        source = normalize_source(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")

        self.assertEqual(source.source_type, "youtube")
        self.assertEqual(source.video_id, "dQw4w9WgXcQ")
        self.assertEqual(source.source_value, "https://www.youtube.com/watch?v=dQw4w9WgXcQ")

    def test_normalizes_local_file_source(self):
        source = normalize_source(file_path="sample.mp4")

        self.assertEqual(source.source_type, "local_file")
        self.assertEqual(source.video_path, Path("sample.mp4"))

    def test_rejects_missing_input(self):
        with self.assertRaises(ValueError):
            normalize_source()


if __name__ == "__main__":
    unittest.main()
