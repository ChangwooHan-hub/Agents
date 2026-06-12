# YoutubeDriveStudyAgent 2.0 Intake Design

> Created: 2026-06-12
> Purpose: Design the version 2.0 connection path for sending a currently watched YouTube video into `YoutubeDriveStudyAgent` when the user explicitly requests study-pack generation.

## 1. Goal

Version 2.0 adds a safe connection layer in front of the existing local study-pack pipeline.

The agent should let the user send the YouTube video they are currently watching into `YoutubeDriveStudyAgent` only when needed. The existing pipeline remains responsible for downloading or reading the video, collecting transcripts, creating captures, writing notes, and generating a PPTX deck.

## 2. Success Criteria

- A user can submit a YouTube URL without manually running the full study-pack command.
- The submitted URL is validated and stored as a local queue job.
- A worker can process queued jobs by calling the existing `build_study_pack(input_url=...)` pipeline.
- Job status is visible through local files: `pending`, `processing`, `done`, and `failed`.
- Browser history, tabs, cookies, or account data are not read by default.
- Google Drive integration is not reintroduced.

## 3. Non-Goals

- Continuous browser surveillance.
- Reading browser history or all open tabs.
- Building a browser extension in the first implementation.
- Uploading output to Google Drive, Google Docs, or Google Slides.
- Replacing the existing `YoutubeDriveStudyAgent` processing pipeline.
- Fully automatic detection of every video watched by the user.

## 4. Recommended Approach

Use an explicit user-triggered intake queue.

```text
User watches YouTube
  -> User explicitly sends the current URL
  -> intake writes a pending queue job
  -> queue worker claims the job
  -> existing build_study_pack(input_url=...) runs
  -> local notes, captures, transcript, and PPTX are generated
```

This keeps the privacy boundary narrow. The system processes only URLs that the user intentionally sends.

## 5. Alternatives Considered

### 5.1 Browser Auto-Detection

The agent could inspect the active browser tab through a browser extension, Chrome remote debugging, Playwright, or a local helper process.

Tradeoff: this is convenient, but it creates a broad privacy surface because the helper must observe browser state. It should be deferred until the explicit-intake design is stable.

### 5.2 Manual CLI Only

The user could keep running:

```powershell
python main.py --url "https://www.youtube.com/watch?v=..."
```

Tradeoff: this is simple, but it does not improve the workflow for a video currently being watched. It also makes background processing and retry tracking harder.

### 5.3 Explicit Intake Queue

The user sends a URL through a small command, bookmarklet, shortcut, or Windows local protocol.

Tradeoff: this still requires an intentional action, but it is safe, testable, and fits the current local-first architecture. This is the recommended 2.0 baseline.

## 6. Architecture

### 6.1 Existing Pipeline Boundary

The current stable boundary is:

```python
build_study_pack(input_url=..., output_dir=...)
```

Version 2.0 should not duplicate download, transcript, sectioning, capture, note, or slide logic. It should only add a reliable way to submit and process jobs.

### 6.2 New Components

```text
YoutubeDriveStudyAgent/
  youtube_drive_study/
    intake.py
    queue_worker.py
    protocol.py
  queue/
    pending/
    processing/
    done/
    failed/
```

#### `intake.py`

Responsibilities:

- accept a raw YouTube URL
- validate that the URL belongs to an allowed YouTube host
- normalize the URL through the existing YouTube parsing helpers
- derive `video_id`
- reject or mark duplicate jobs
- write a job JSON file into `queue/pending/`

#### `queue_worker.py`

Responsibilities:

- scan `queue/pending/`
- atomically move one job into `queue/processing/`
- call `build_study_pack(input_url=job["source_value"])`
- write result metadata into the job record
- move successful jobs to `queue/done/`
- move failed jobs to `queue/failed/` with an error message

#### `protocol.py`

Responsibilities:

- provide Windows integration helpers for a future `ytstudy://add?url=...` local protocol
- generate or document the registry command required to register the local protocol
- parse protocol URLs into normal YouTube URLs

The first implementation can postpone actual registry registration and start with CLI-only intake.

## 7. CLI Design

Add these commands to `main.py`:

```powershell
python main.py --add-url "https://www.youtube.com/watch?v=..."
python main.py --process-queue
python main.py --watch-queue
```

Optional flags:

```powershell
python main.py --add-url "..." --note "review later"
python main.py --process-queue --queue-dir ".\queue"
python main.py --watch-queue --interval-seconds 30
```

The existing commands remain valid:

```powershell
python main.py --url "https://www.youtube.com/watch?v=..."
python main.py --file "C:\path\to\video.mp4"
```

## 8. Queue Job Format

Each pending job is a JSON file.

```json
{
  "schema_version": 1,
  "job_id": "20260612T130000Z_dQw4w9WgXcQ",
  "source_type": "youtube",
  "source_value": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
  "video_id": "dQw4w9WgXcQ",
  "requested_at": "2026-06-12T22:00:00+09:00",
  "trigger": "manual_cli",
  "note": null,
  "status": "pending",
  "attempts": 0,
  "output": null,
  "error": null
}
```

Recommended filename:

```text
queue/pending/20260612T130000Z_dQw4w9WgXcQ.json
```

## 9. State Model

```text
pending
  -> processing
  -> done

pending
  -> processing
  -> failed
```

### State Rules

- `pending`: job has been accepted but not started.
- `processing`: worker has claimed the job.
- `done`: `build_study_pack()` completed and artifact paths were recorded.
- `failed`: validation or processing failed and the reason was recorded.

Processing should use file moves rather than in-place status updates where possible. This makes recovery easier after interrupted runs.

## 10. Data Flow

### Step 1: Submit URL

Input:

- raw YouTube URL
- optional user note

Output:

- normalized queue job in `queue/pending/`

Validation:

- URL host is one of:
  - `youtube.com`
  - `www.youtube.com`
  - `m.youtube.com`
  - `youtu.be`
- `video_id` can be extracted
- duplicate policy is applied

### Step 2: Claim Job

Input:

- one JSON file from `queue/pending/`

Output:

- same JSON file moved to `queue/processing/`

Validation:

- file exists after move
- JSON schema is readable
- job status becomes `processing`

### Step 3: Run Existing Pipeline

Input:

- `job["source_value"]`

Output:

- local study-pack artifacts under `output/`
- updated job record with artifact paths

Processing:

```python
result = build_study_pack(input_url=job["source_value"])
```

### Step 4: Finalize Job

Success:

- write `status: done`
- attach `notes_path`, `slides_path`, `artifacts_path`, and any warning fields
- move file to `queue/done/`

Failure:

- write `status: failed`
- attach exception type and message
- move file to `queue/failed/`

## 11. Duplicate Handling

Default behavior:

- if a `video_id` already exists in `pending`, `processing`, or `done`, do not create a second job
- return the existing job path to the caller

Future option:

```powershell
python main.py --add-url "..." --force
```

`--force` can create a new job with a distinct timestamp-based `job_id`.

## 12. Safety and Privacy

The 2.0 baseline must follow these rules:

- Do not read browser history.
- Do not inspect all open browser tabs.
- Do not use browser cookies.
- Do not require Google login.
- Do not upload generated artifacts.
- Store only user-submitted URL, timestamp, trigger, optional note, and local result paths.
- Keep queue files local under `YoutubeDriveStudyAgent/queue/`.

If a browser extension or current-tab detector is added later, it must be opt-in and documented separately.

## 13. Error Handling

### Invalid URL

- Reject the job before writing to `pending`.
- Return a clear message that the URL is not a supported YouTube video URL.

### Duplicate URL

- Return the existing job path.
- Do not create a duplicate job unless `--force` is used.

### Worker Crash

- A job left in `processing` can be considered stale after a configurable timeout.
- A future recovery command can move stale jobs back to `pending`.

### Pipeline Failure

- Move the job to `failed`.
- Record the error message and attempt count.
- Keep partial artifacts if the pipeline produced any.

## 14. Windows Integration Path

The first implementation should support CLI intake. After that, add a Windows local protocol:

```text
ytstudy://add?url=https%3A%2F%2Fwww.youtube.com%2Fwatch%3Fv%3D...
```

Expected behavior:

1. User clicks a bookmarklet or local shortcut while watching a video.
2. The browser opens `ytstudy://add?...`.
3. Windows launches the local Python entry point.
4. `protocol.py` extracts the URL.
5. `intake.py` writes the queue job.

This gives a browser-adjacent workflow without granting the agent access to browser state.

## 15. Testing Strategy

### Unit Tests

- valid YouTube URL creates a pending job
- invalid URL is rejected
- duplicate `video_id` is detected
- protocol URL is parsed into a normal YouTube URL
- worker moves a successful job from `pending` to `done`
- worker moves a failed job from `pending` to `failed`

### Integration Tests

- queue worker calls `build_study_pack()` with the expected URL
- CLI `--add-url` creates a job
- CLI `--process-queue` processes one pending job

### Manual Smoke Tests

- submit one YouTube URL through `--add-url`
- run `--process-queue`
- confirm `queue/done/*.json` exists
- confirm `output/<video-slug>/artifacts.json` exists

## 16. Implementation Phases

### Phase 1: CLI Intake

- add `intake.py`
- add queue directories through runtime creation
- add `--add-url`
- add tests for validation and duplicate detection

### Phase 2: Queue Worker

- add `queue_worker.py`
- add `--process-queue`
- call existing `build_study_pack()`
- write done and failed job records

### Phase 3: Watch Mode

- add `--watch-queue`
- process jobs every configurable interval
- keep the loop simple and local

### Phase 4: Windows Protocol

- add `protocol.py`
- document registry setup
- add protocol parsing tests
- provide a bookmarklet or shortcut recipe

## 17. Open Decisions

These can be decided during implementation without changing the architecture:

- exact stale timeout for `processing` jobs
- whether `done` duplicates should always block reprocessing
- whether `--watch-queue` should run forever or stop after idle timeout
- whether Windows protocol registration should be automatic or documented as a manual setup step

## 18. Recommendation

Proceed with Phase 1 and Phase 2 first.

This gives the user a practical 2.0 workflow:

```powershell
python main.py --add-url "https://www.youtube.com/watch?v=..."
python main.py --process-queue
```

After that works reliably, add `--watch-queue` and then the Windows `ytstudy://` protocol connection.
