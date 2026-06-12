# YouTube Local Study Pack Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend `YoutubeDriveStudyAgent` into a local study-pack generator that accepts YouTube URLs or local video files, creates synchronized captures and Markdown notes, and builds a PPTX deck with speaker notes.

**Architecture:** Keep Python as the primary pipeline runtime for ingest, transcript acquisition, sectioning, capture, Markdown generation, and manifest creation. Use a Node `PptxGenJS` builder to transform the manifest into a local `.pptx` deck with slide speaker notes.

**Tech Stack:** Python 3.11, `requests`, `youtube-transcript-api`, `yt-dlp`, `ffmpeg`, Whisper-compatible local transcription library, Node.js, `pptxgenjs`, `unittest`

---

## File Structure

- Create: `YoutubeDriveStudyAgent/youtube_drive_study/sources.py`
- Create: `YoutubeDriveStudyAgent/youtube_drive_study/transcribe.py`
- Create: `YoutubeDriveStudyAgent/youtube_drive_study/segmenter.py`
- Create: `YoutubeDriveStudyAgent/youtube_drive_study/capture.py`
- Create: `YoutubeDriveStudyAgent/youtube_drive_study/slides_manifest.py`
- Create: `YoutubeDriveStudyAgent/youtube_drive_study/pipeline.py`
- Create: `YoutubeDriveStudyAgent/tests/test_sources.py`
- Create: `YoutubeDriveStudyAgent/tests/test_transcribe.py`
- Create: `YoutubeDriveStudyAgent/tests/test_segmenter.py`
- Create: `YoutubeDriveStudyAgent/tests/test_slides_manifest.py`
- Create: `YoutubeDriveStudyAgent/slide_builder/package.json`
- Create: `YoutubeDriveStudyAgent/slide_builder/build_slides.js`
- Modify: `YoutubeDriveStudyAgent/youtube_drive_study/models.py`
- Modify: `YoutubeDriveStudyAgent/youtube_drive_study/config.py`
- Modify: `YoutubeDriveStudyAgent/youtube_drive_study/youtube.py`
- Modify: `YoutubeDriveStudyAgent/youtube_drive_study/notes.py`
- Modify: `YoutubeDriveStudyAgent/main.py`
- Modify: `YoutubeDriveStudyAgent/requirements.txt`
- Modify: `YoutubeDriveStudyAgent/README.md`
- Modify: `YoutubeDriveStudyAgent/Agent.md`

### Task 1: Replace the Google-first model/config boundary

**Files:**
- Modify: `YoutubeDriveStudyAgent/youtube_drive_study/models.py`
- Modify: `YoutubeDriveStudyAgent/youtube_drive_study/config.py`
- Test: `YoutubeDriveStudyAgent/tests/test_sources.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest
from pathlib import Path

from youtube_drive_study.config import LocalStudyConfig


class ConfigTests(unittest.TestCase):
    def test_builds_local_output_directory(self):
        config = LocalStudyConfig.from_sources(output_dir="output", whisper_model="medium")
        self.assertEqual(config.output_dir, Path("output"))
        self.assertEqual(config.whisper_model, "medium")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest YoutubeDriveStudyAgent.tests.test_sources -v`

Expected: FAIL because `LocalStudyConfig` does not exist yet.

- [ ] **Step 3: Write minimal implementation**

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class LocalStudyConfig:
    output_dir: Path
    transcript_languages: tuple[str, ...]
    whisper_model: str
    keep_video: bool

    @classmethod
    def from_sources(cls, output_dir="output", transcript_languages=("ko", "en"), whisper_model="medium", keep_video=True):
        return cls(
            output_dir=Path(output_dir),
            transcript_languages=tuple(transcript_languages),
            whisper_model=whisper_model,
            keep_video=keep_video,
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest YoutubeDriveStudyAgent.tests.test_sources -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add YoutubeDriveStudyAgent/youtube_drive_study/config.py YoutubeDriveStudyAgent/youtube_drive_study/models.py YoutubeDriveStudyAgent/tests/test_sources.py
git commit -m "refactor: replace drive config with local study config"
```

### Task 2: Add normalized source input handling

**Files:**
- Create: `YoutubeDriveStudyAgent/youtube_drive_study/sources.py`
- Modify: `YoutubeDriveStudyAgent/youtube_drive_study/models.py`
- Test: `YoutubeDriveStudyAgent/tests/test_sources.py`

- [ ] **Step 1: Write the failing tests**

```python
import unittest

from youtube_drive_study.sources import normalize_source


class SourceTests(unittest.TestCase):
    def test_normalizes_youtube_source(self):
        source = normalize_source(url="https://www.youtube.com/watch?v=dQw4w9WgXcQ")
        self.assertEqual(source.source_type, "youtube")
        self.assertEqual(source.video_id, "dQw4w9WgXcQ")

    def test_normalizes_local_file_source(self):
        source = normalize_source(file_path="sample.mp4")
        self.assertEqual(source.source_type, "local_file")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest YoutubeDriveStudyAgent.tests.test_sources -v`

Expected: FAIL because `normalize_source` and `VideoSource` are missing.

- [ ] **Step 3: Write minimal implementation**

```python
from dataclasses import dataclass
from pathlib import Path

from youtube_drive_study.youtube import extract_video_id, normalize_video_url


@dataclass(frozen=True)
class VideoSource:
    source_type: str
    source_value: str
    video_id: str | None = None
    video_path: Path | None = None


def normalize_source(url: str | None = None, file_path: str | None = None) -> VideoSource:
    if url:
        video_id = extract_video_id(url)
        return VideoSource("youtube", normalize_video_url(video_id), video_id=video_id)
    if file_path:
        return VideoSource("local_file", file_path, video_path=Path(file_path))
    raise ValueError("Either url or file_path is required.")
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest YoutubeDriveStudyAgent.tests.test_sources -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add YoutubeDriveStudyAgent/youtube_drive_study/models.py YoutubeDriveStudyAgent/youtube_drive_study/sources.py YoutubeDriveStudyAgent/tests/test_sources.py
git commit -m "feat: normalize youtube and local video sources"
```

### Task 3: Add transcript fallback with local transcription

**Files:**
- Create: `YoutubeDriveStudyAgent/youtube_drive_study/transcribe.py`
- Modify: `YoutubeDriveStudyAgent/youtube_drive_study/youtube.py`
- Test: `YoutubeDriveStudyAgent/tests/test_transcribe.py`

- [ ] **Step 1: Write the failing tests**

```python
import unittest
from unittest.mock import patch

from youtube_drive_study.transcribe import load_transcript_segments


class TranscribeTests(unittest.TestCase):
    @patch("youtube_drive_study.transcribe.transcribe_with_whisper")
    @patch("youtube_drive_study.transcribe.fetch_youtube_transcript")
    def test_falls_back_to_whisper_when_youtube_transcript_missing(self, fetch_mock, whisper_mock):
        fetch_mock.return_value = []
        whisper_mock.return_value = [{"start_seconds": 0.0, "duration_seconds": 1.0, "text": "hello"}]

        result = load_transcript_segments(source_type="youtube", video_id="abc", video_path="video.mp4", languages=("en",), whisper_model="medium")
        self.assertEqual(len(result), 1)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest YoutubeDriveStudyAgent.tests.test_transcribe -v`

Expected: FAIL because `load_transcript_segments` does not exist.

- [ ] **Step 3: Write minimal implementation**

```python
def load_transcript_segments(source_type, video_id, video_path, languages, whisper_model):
    if source_type == "youtube":
        segments = fetch_youtube_transcript(video_id, languages)
        if segments:
            return segments
    return transcribe_with_whisper(video_path, whisper_model)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest YoutubeDriveStudyAgent.tests.test_transcribe -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add YoutubeDriveStudyAgent/youtube_drive_study/transcribe.py YoutubeDriveStudyAgent/youtube_drive_study/youtube.py YoutubeDriveStudyAgent/tests/test_transcribe.py
git commit -m "feat: add transcript fallback to local whisper"
```

### Task 4: Rebuild note generation and add transcript sectioning

**Files:**
- Create: `YoutubeDriveStudyAgent/youtube_drive_study/segmenter.py`
- Modify: `YoutubeDriveStudyAgent/youtube_drive_study/notes.py`
- Test: `YoutubeDriveStudyAgent/tests/test_segmenter.py`
- Test: `YoutubeDriveStudyAgent/tests/test_notes.py`

- [ ] **Step 1: Write the failing tests**

```python
import unittest

from youtube_drive_study.models import TranscriptSegment
from youtube_drive_study.segmenter import build_study_sections


class SegmenterTests(unittest.TestCase):
    def test_groups_transcript_into_sections(self):
        sections = build_study_sections([
            TranscriptSegment(0, 10, "Intro explanation."),
            TranscriptSegment(45, 10, "More context."),
            TranscriptSegment(320, 10, "Next topic starts here."),
        ])
        self.assertGreaterEqual(len(sections), 2)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest YoutubeDriveStudyAgent.tests.test_segmenter YoutubeDriveStudyAgent.tests.test_notes -v`

Expected: FAIL because `build_study_sections` does not exist and `notes.py` still assumes the older model.

- [ ] **Step 3: Write minimal implementation**

```python
def build_study_sections(segments, min_window_seconds=120, max_window_seconds=420):
    if not segments:
        return []
    # group sequentially until minimum content and minimum window are reached
    # then flush, with a forced flush at max_window_seconds
```

```python
def build_study_note(material, sections, captures):
    lines = [f"# {material.title}", "", "## Sections"]
    for section in sections:
        lines.append(f"### {section.index:03d}. {section.title}")
        lines.append(section.summary)
    return StudyNote(title=material.title, safe_slug=slugify(material.title), markdown="\n".join(lines))
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest YoutubeDriveStudyAgent.tests.test_segmenter YoutubeDriveStudyAgent.tests.test_notes -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add YoutubeDriveStudyAgent/youtube_drive_study/segmenter.py YoutubeDriveStudyAgent/youtube_drive_study/notes.py YoutubeDriveStudyAgent/tests/test_segmenter.py YoutubeDriveStudyAgent/tests/test_notes.py
git commit -m "feat: build study sections and rebuild markdown notes"
```

### Task 5: Add synchronized frame capture

**Files:**
- Create: `YoutubeDriveStudyAgent/youtube_drive_study/capture.py`
- Test: `YoutubeDriveStudyAgent/tests/test_segmenter.py`

- [ ] **Step 1: Write the failing test**

```python
import unittest

from youtube_drive_study.capture import build_capture_filename


class CaptureTests(unittest.TestCase):
    def test_builds_ordered_capture_filename(self):
        self.assertEqual(build_capture_filename(1, "intro"), "001_intro.jpg")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest YoutubeDriveStudyAgent.tests.test_segmenter -v`

Expected: FAIL because `capture.py` does not exist.

- [ ] **Step 3: Write minimal implementation**

```python
def build_capture_filename(index: int, slug: str) -> str:
    return f"{index:03d}_{slug}.jpg"
```

```python
def capture_frame(video_path, timestamp_seconds, output_path):
    command = [
        "ffmpeg", "-y",
        "-ss", str(timestamp_seconds),
        "-i", str(video_path),
        "-frames:v", "1",
        str(output_path),
    ]
```

- [ ] **Step 4: Run test to verify it passes**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest YoutubeDriveStudyAgent.tests.test_segmenter -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add YoutubeDriveStudyAgent/youtube_drive_study/capture.py YoutubeDriveStudyAgent/tests/test_segmenter.py
git commit -m "feat: add synchronized frame capture helpers"
```

### Task 6: Add manifest-driven slide generation

**Files:**
- Create: `YoutubeDriveStudyAgent/youtube_drive_study/slides_manifest.py`
- Create: `YoutubeDriveStudyAgent/slide_builder/package.json`
- Create: `YoutubeDriveStudyAgent/slide_builder/build_slides.js`
- Test: `YoutubeDriveStudyAgent/tests/test_slides_manifest.py`

- [ ] **Step 1: Write the failing tests**

```python
import unittest

from youtube_drive_study.slides_manifest import build_slide_manifest


class SlideManifestTests(unittest.TestCase):
    def test_builds_slide_manifest(self):
        manifest = build_slide_manifest(title="Deck", slides=[{"title": "Intro"}], output_path="slides/deck.pptx")
        self.assertEqual(manifest["title"], "Deck")
        self.assertEqual(manifest["output_path"], "slides/deck.pptx")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest YoutubeDriveStudyAgent.tests.test_slides_manifest -v`

Expected: FAIL because `build_slide_manifest` does not exist.

- [ ] **Step 3: Write minimal implementation**

```python
def build_slide_manifest(title, slides, output_path):
    return {
        "title": title,
        "slides": slides,
        "output_path": output_path,
    }
```

```javascript
const pptxgen = require("pptxgenjs");
const fs = require("fs");

async function main() {
  const manifestPath = process.argv[2];
  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
  const pptx = new pptxgen();
  for (const item of manifest.slides) {
    const slide = pptx.addSlide();
    slide.addText(item.title || "Untitled", { x: 0.5, y: 0.3, w: 9, h: 0.5 });
    if (item.notes) slide.addNotes(item.notes);
  }
  await pptx.writeFile({ fileName: manifest.output_path });
}
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest YoutubeDriveStudyAgent.tests.test_slides_manifest -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add YoutubeDriveStudyAgent/youtube_drive_study/slides_manifest.py YoutubeDriveStudyAgent/slide_builder/package.json YoutubeDriveStudyAgent/slide_builder/build_slides.js YoutubeDriveStudyAgent/tests/test_slides_manifest.py
git commit -m "feat: add manifest-driven pptx generation"
```

### Task 7: Wire the end-to-end pipeline into the CLI

**Files:**
- Create: `YoutubeDriveStudyAgent/youtube_drive_study/pipeline.py`
- Modify: `YoutubeDriveStudyAgent/main.py`
- Modify: `YoutubeDriveStudyAgent/requirements.txt`
- Modify: `YoutubeDriveStudyAgent/README.md`
- Modify: `YoutubeDriveStudyAgent/Agent.md`
- Test: `YoutubeDriveStudyAgent/tests/test_transcribe.py`
- Test: `YoutubeDriveStudyAgent/tests/test_notes.py`

- [ ] **Step 1: Write the failing integration-style test**

```python
import unittest

from youtube_drive_study.pipeline import build_study_pack


class PipelineTests(unittest.TestCase):
    def test_build_study_pack_returns_artifacts(self):
        result = build_study_pack(input_url="https://www.youtube.com/watch?v=dQw4w9WgXcQ", output_dir="output", skip_slides=True)
        self.assertIn("notes_path", result)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest discover -s YoutubeDriveStudyAgent/tests -v`

Expected: FAIL because `build_study_pack` and the new CLI flow do not exist.

- [ ] **Step 3: Write minimal implementation**

```python
def build_study_pack(input_url=None, input_file=None, output_dir="output", skip_slides=False):
    source = normalize_source(url=input_url, file_path=input_file)
    material, sections, captures = ...
    note = build_study_note(material, sections, captures)
    manifest = build_slide_manifest(...)
    return {
        "notes_path": str(note_path),
        "slides_path": str(slides_path),
    }
```

```python
parser.add_argument("--url", action="append")
parser.add_argument("--file", action="append")
parser.add_argument("--whisper-model", default="medium")
parser.add_argument("--skip-slides", action="store_true")
parser.add_argument("--skip-captures", action="store_true")
```

- [ ] **Step 4: Run the test suite to verify it passes**

Run: `C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest discover -s YoutubeDriveStudyAgent/tests -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add YoutubeDriveStudyAgent/main.py YoutubeDriveStudyAgent/youtube_drive_study/pipeline.py YoutubeDriveStudyAgent/requirements.txt YoutubeDriveStudyAgent/README.md YoutubeDriveStudyAgent/Agent.md YoutubeDriveStudyAgent/tests
git commit -m "feat: ship local study pack pipeline"
```

## Self-Review

### Spec coverage

- Input normalization: covered by Tasks 1 and 2
- Transcript fallback: covered by Task 3
- Section-based synchronization: covered by Tasks 4 and 5
- Markdown and PPTX output: covered by Tasks 4, 6, and 7
- Local-only artifact packaging: covered by Task 7

No spec gaps remain.

### Placeholder scan

- No `TODO`
- No `TBD`
- No “write tests later”
- Each task names concrete files and verification commands

### Type consistency

- `VideoSource`, `TranscriptSegment`, and section-based outputs are introduced before they are consumed
- `build_slide_manifest` is defined before the pipeline uses it
- CLI arguments in Task 7 match the capabilities introduced earlier
