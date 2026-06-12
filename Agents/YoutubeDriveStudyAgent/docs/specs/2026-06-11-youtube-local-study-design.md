# YouTube Local Study Pack Design

## Objective

Build a local study-pack generator that accepts either a YouTube URL or a local video file, extracts or generates a transcript, groups the content into study sections, captures representative frames for each section, and saves synchronized study materials as local files:

- captured images
- Markdown study notes
- PowerPoint slides (`.pptx`) with speaker notes

## Why This Change

The current `YoutubeDriveStudyAgent` only supports:

- YouTube URL input
- transcript retrieval from YouTube captions
- Markdown note generation
- Google Docs upload through a service account

That is not aligned with the new requirements. The new workflow must:

- stop depending on Google Drive and Google Docs
- support both YouTube and local video files
- keep notes synchronized with representative image captures
- generate slide decks locally
- preserve detailed explanations inside slide speaker notes

## Scope

### In Scope

- Input from either:
  - YouTube URL
  - local video file (`.mp4`, `.mkv`, `.mov`, `.webm`)
- YouTube metadata retrieval
- YouTube video download for URL inputs
- transcript retrieval in this order:
  1. YouTube transcript API
  2. local Whisper transcription
- sectioning transcript content into study units
- frame capture per section using representative timestamps
- Markdown note generation per run
- slide generation as `.pptx` via `PptxGenJS`
- slide speaker notes containing expanded section explanations
- local output packaging under a run-specific folder

### Out of Scope

- Google Drive upload
- Google Docs generation
- Google Slides generation
- browser UI
- live streaming support
- human review workflow
- OCR-based slide extraction

## Constraints

- The primary runtime stays Python.
- Slide generation is delegated to Node.js using `PptxGenJS`.
- The system runs locally on Windows.
- The summary language should follow the source language.
- The capture strategy is one representative frame per transcript-derived study section.
- The fallback transcription path should default to a Whisper `medium`-class model.

## Current Codebase Assessment

The existing package already provides useful building blocks:

- `youtube.py`
  - YouTube ID parsing
  - metadata lookup
  - transcript retrieval
- `notes.py`
  - Markdown generation
- `models.py`
  - transcript and note data classes
- `main.py`
  - CLI entry point

The current code also has two issues that should be corrected before feature expansion:

1. `notes.py` contains corrupted non-ASCII text and broken regex ranges.
2. Google Drive specific modules and config are now the wrong output boundary for this product.

## Proposed Architecture

The system will become a hybrid pipeline:

- Python handles ingest, transcript retrieval, section generation, image capture, Markdown generation, and manifest generation.
- Node.js handles `.pptx` assembly through `PptxGenJS`.

### Pipeline Overview

1. Normalize input into a shared `VideoSource` model.
2. Resolve local video asset:
   - downloaded for YouTube
   - referenced directly for local files
3. Build transcript:
   - use YouTube captions if available
   - otherwise extract audio and run local Whisper transcription
4. Convert transcript segments into `StudySection` records.
5. Capture one image per section at a representative timestamp.
6. Generate:
   - transcript JSON
   - Markdown study note
   - slide manifest JSON
7. Run Node slide builder to produce `.pptx`.
8. Persist a local artifact index.

## Module Layout

The existing package should be extended, not replaced.

### Python modules

- `youtube_drive_study/config.py`
  - replace Google-only config with local pipeline config
- `youtube_drive_study/models.py`
  - add normalized source, section, capture, and artifact models
- `youtube_drive_study/youtube.py`
  - keep URL parsing and metadata logic
- `youtube_drive_study/sources.py`
  - normalize URL/file input
  - download YouTube video via `yt-dlp`
- `youtube_drive_study/transcribe.py`
  - transcript acquisition and Whisper fallback
- `youtube_drive_study/segmenter.py`
  - convert transcript segments into section-level study units
- `youtube_drive_study/capture.py`
  - frame extraction using `ffmpeg`
- `youtube_drive_study/notes.py`
  - rebuild Markdown generation with clean ASCII-safe logic
- `youtube_drive_study/slides_manifest.py`
  - produce a JSON payload for the Node slide builder
- `youtube_drive_study/pipeline.py`
  - coordinate end-to-end execution

### Node assets

- `YoutubeDriveStudyAgent/slide_builder/package.json`
  - Node dependencies and scripts
- `YoutubeDriveStudyAgent/slide_builder/build_slides.js`
  - create the PowerPoint deck from the manifest

## Data Model

### `VideoSource`

Normalized input object:

- `source_type`: `youtube` or `local_file`
- `source_value`: raw URL or file path
- `video_id`: optional for YouTube
- `video_path`: local resolved video path
- `title`
- `author`
- `duration_seconds`

### `TranscriptSegment`

Keep the current structure, but ensure it can also represent Whisper output:

- `start_seconds`
- `duration_seconds`
- `text`

### `StudySection`

Represents one synchronized study unit:

- `index`
- `title`
- `start_seconds`
- `end_seconds`
- `representative_seconds`
- `summary`
- `key_points`
- `transcript_excerpt`

### `CaptureArtifact`

- `section_index`
- `timestamp_seconds`
- `image_path`

### `SlideManifest`

Serialized to JSON for Node:

- deck title
- source metadata
- output path
- ordered slide records with:
  - slide title
  - summary
  - key points
  - image path
  - speaker notes

## Sectioning Strategy

The sectioner should not rely on a hard-coded fixed interval alone. It should use transcript structure first and time only as a boundary guard.

Recommended algorithm:

1. Accumulate transcript segments until both conditions are met:
   - the text length is large enough to form a meaningful section
   - the elapsed time reaches a target minimum window
2. Force a split when a maximum window is exceeded.
3. Choose the representative timestamp as:
   - midpoint of the section, or
   - the start of the segment closest to the midpoint

This keeps captures aligned with the actual study content instead of arbitrary intervals.

## Capture Strategy

- Use `ffmpeg` to extract a single frame for each section.
- Save files as ordered images:
  - `001_<slug>.jpg`
  - `002_<slug>.jpg`
- If frame extraction fails for one section:
  - keep the section
  - record the error
  - generate slide content without an image

## Markdown Output

The Markdown file is the human-readable study note.

It should include:

- title
- source metadata
- processing summary
- section-by-section notes
- timestamps
- representative capture references
- transcript appendix

The note should track the same section ordering used for images and slides.

## Slide Generation

Slides are built in Node using `PptxGenJS`.

Per slide:

- section title
- timestamp range
- representative image
- short summary
- 2 to 4 bullet key points

Speaker notes should contain:

- expanded explanation
- transcript excerpt
- optional review prompts

This preserves a clean visual slide while keeping dense study content attached to the deck.

## Output Layout

Each run writes to a self-contained folder:

```text
output/
  2026-06-11_<video-slug>/
    source/
      metadata.json
      transcript.json
      video.mp4
    captures/
      001_intro.jpg
      002_topic-a.jpg
    notes/
      study_note.md
    slides/
      slide_manifest.json
      study_slides.pptx
    artifacts.json
```

## CLI Shape

The CLI should support:

- `--url <youtube-url>` repeated
- `--file <local-video-path>` repeated
- `--output-dir <path>`
- `--languages ko en`
- `--whisper-model medium`
- `--keep-video`
- `--skip-slides`
- `--skip-captures`
- `--json`

The command should allow multiple inputs, but each input should produce its own output folder.

## Error Handling

### Input errors

- reject missing input
- reject unsupported URL formats
- reject missing local files

### Download errors

- separate metadata failure from video download failure
- record `yt-dlp` stderr for diagnostics

### Transcript errors

- if YouTube transcript fails, attempt Whisper automatically
- if Whisper also fails, stop that item and record a clear reason

### Capture errors

- continue without image for failed sections

### Slide generation errors

- keep Markdown and manifest artifacts even when PPTX generation fails

## Testing Strategy

### Unit tests

- URL and file input normalization
- transcript cleanup
- Whisper fallback branching
- transcript-to-section grouping
- Markdown rendering
- slide manifest rendering

### Integration tests

- pipeline run from fixture transcript JSON
- pipeline run with a mocked local video path and stub capture command
- Node slide build from fixture manifest

### Manual smoke tests

- one YouTube URL with transcript available
- one YouTube URL with transcript unavailable and Whisper fallback
- one local `.mp4` input

## Dependencies

### Python

- `requests`
- `youtube-transcript-api`
- `yt-dlp`
- `faster-whisper` or another local Whisper wrapper

### System

- `ffmpeg`

### Node

- `pptxgenjs`

## Migration Notes

- `drive_docs.py` becomes obsolete for the new workflow.
- `GoogleDriveStudyConfig` should be replaced or deprecated in favor of a local pipeline configuration object.
- Existing tests around Google Docs upload can either be removed or isolated until the repository decides whether Drive support remains as a separate agent.

## Recommendation

Implement this as a staged refactor:

1. stabilize the existing Python note pipeline
2. add normalized local ingest and transcript fallback
3. add sectioning and capture artifacts
4. add manifest-driven slide generation
5. integrate the new local workflow into the CLI

This minimizes risk while preserving the currently working transcript and note logic where possible.
