from __future__ import annotations

import unittest

from youtube_drive_study.slides_manifest import build_slide_manifest


class SlideManifestTests(unittest.TestCase):
    def test_builds_slide_manifest(self):
        manifest = build_slide_manifest(
            title="Deck",
            source={"title": "Video"},
            slides=[{"title": "Intro", "notes": "Detailed note"}],
            output_path="slides/deck.pptx",
        )

        self.assertEqual(manifest["title"], "Deck")
        self.assertEqual(manifest["output_path"], "slides/deck.pptx")
        self.assertEqual(manifest["slides"][0]["notes"], "Detailed note")


if __name__ == "__main__":
    unittest.main()
