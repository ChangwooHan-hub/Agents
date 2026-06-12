# YouTube Drive Study Agent

## Objective

Build a local study-pack generator for YouTube URLs and local video files.

The current agent no longer uploads to Google Drive by default. It writes local artifacts that can be reviewed, copied, or archived manually.

## Workflow

1. Accept one or more `--url` or `--file` inputs from the CLI.
2. Normalize each input into a common source model.
3. Resolve the local video asset:
   - YouTube input uses `yt-dlp`.
   - Local file input uses the file directly.
4. Build transcript segments:
   - YouTube captions first.
   - Whisper fallback when captions are unavailable.
5. Group transcript segments into study sections.
6. Capture one representative frame per section.
7. Generate Markdown notes synchronized with the captures.
8. Generate a slide manifest.
9. Build a `.pptx` deck with `PptxGenJS`.
10. Store expanded explanations in slide speaker notes.

## Output

Each run writes:

- `source/metadata.json`
- `source/transcript.json`
- `captures/*.jpg`
- `notes/study_note.md`
- `slides/slide_manifest.json`
- `slides/study_slides.pptx`
- `artifacts.json`

## External tools

- `youtube-transcript-api` for captions
- `yt-dlp` for YouTube download
- `faster-whisper` for local transcription fallback
- `ffmpeg` for frame capture
- `PptxGenJS` for PowerPoint generation

## Verification

- Unit tests cover source normalization, transcript fallback routing, sectioning, capture filenames, manifest generation, note generation, and pipeline fixture output.
- Manual smoke tests should cover one YouTube URL and one local video file.
