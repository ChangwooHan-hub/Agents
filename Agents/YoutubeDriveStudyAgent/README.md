# YouTube Drive Study Agent

This agent builds local study packs from YouTube URLs or local video files.

Despite the historical project name, the current workflow is local-first:

- no Google Drive upload
- no Google Docs generation
- output is saved under a local folder

## What it does

- Accepts one or more YouTube URLs or local video files.
- Retrieves YouTube captions first when a URL is provided.
- Falls back to local Whisper transcription when captions are unavailable.
- Groups transcript content into study sections.
- Captures one representative frame per section with `ffmpeg`.
- Writes synchronized Markdown notes.
- Builds a PowerPoint deck with `PptxGenJS`.
- Adds expanded explanations and transcript excerpts as slide speaker notes.

## Requirements

- Python 3.11+
- Node.js 20+
- `ffmpeg` available on `PATH`
- Python packages from `requirements.txt`
- Node packages from `slide_builder/package.json`

## Install

```powershell
cd C:\Users\User\git\Agents\YoutubeDriveStudyAgent
C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m pip install -r requirements.txt
cd .\slide_builder
npm install
cd ..
```

## Run

YouTube URL:

```powershell
C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe .\main.py `
  --url "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

Local video:

```powershell
C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe .\main.py `
  --file "C:\path\to\video.mp4"
```

Skip heavy parts during testing:

```powershell
C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe .\main.py `
  --file "C:\path\to\video.mp4" `
  --skip-captures `
  --skip-slides `
  --json
```

## Output

Each input creates a self-contained study pack:

```text
output/
  <video-slug>/
    source/
      metadata.json
      transcript.json
      video.mp4
    captures/
      001_intro.jpg
    notes/
      study_note.md
    slides/
      slide_manifest.json
      study_slides.pptx
    artifacts.json
```

## Configuration

Environment variables:

```text
YOUTUBE_TRANSCRIPT_LANGUAGES=ko,en
YOUTUBE_STUDY_OUTPUT_DIR=output
YOUTUBE_STUDY_WHISPER_MODEL=medium
```

## Test

```powershell
C:\Users\User\AppData\Local\Programs\Python\Python311\python.exe -m unittest discover -s tests -v
```
