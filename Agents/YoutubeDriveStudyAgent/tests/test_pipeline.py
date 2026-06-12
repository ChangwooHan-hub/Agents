from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from youtube_drive_study.models import TranscriptSegment
from youtube_drive_study.pipeline import build_study_pack


class PipelineTests(unittest.TestCase):
    def test_build_study_pack_from_fixture_transcript(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            sample_video = Path(tmp_dir) / "sample.mp4"
            sample_video.write_bytes(b"fixture")
            result = build_study_pack(
                input_file=str(sample_video),
                output_dir=tmp_dir,
                transcript_segments=[
                    TranscriptSegment(0, 10, "Intro explanation for the study pack."),
                    TranscriptSegment(180, 10, "Second section explains the next idea."),
                ],
                skip_captures=True,
                skip_slides=True,
            )

            self.assertTrue(Path(result["notes_path"]).exists())
            self.assertTrue(Path(result["artifacts_path"]).exists())


if __name__ == "__main__":
    unittest.main()
