# Telegram Memo Sheets Codex Automation Blueprint
> Created: 2026-06-09
> Purpose: Codex implementation blueprint

## 0. Goals and Deliverables

### Primary Goal
Create a safe Codex automation design that captures personal links and memos through a Telegram bot, stores them locally as an auditable source ledger, and exports records from previous day 12:00 through current day 12:00 KST to Google Sheets once per day at 13:00 Asia/Seoul time.

### Success Definition
- Every day at 13:00 KST, the workflow exports messages captured from previous day 12:00:00 inclusive to current day 12:00:00 exclusive.
- Google Sheets contains one row per unique Telegram memo/link record with stable duplicate prevention.
- Unknown Telegram users are rejected, credentials are kept outside source control, and failures are logged without exposing full secret values.
- A manual dry-run can show the exact records that would be exported before writing to Google Sheets.

### Out of Scope
- Reading KakaoTalk local databases, caches, encrypted storage, or private chat history.
- Automatically exporting KakaoTalk "나와의 채팅" without user interaction.
- Downloading and storing attached media files unless later added as a separate scope.
- Building a mobile app or browser extension for message capture.

## 1. Working Context

### Background
The user currently stores useful search links and short notes in KakaoTalk "나와의 채팅". Fully automatic, official extraction from KakaoTalk is not available for this purpose, and UI automation would be brittle. The safer design is to change the input path: send links and memos directly to a private Telegram bot, then export structured daily records to Google Sheets.

### Objective
Design a single Codex-managed automation that:
- Receives Telegram bot messages from an allowlisted user.
- Extracts links and memo text into normalized local records.
- Runs once daily at 13:00 KST.
- Selects records from previous day 12:00 inclusive to current day 12:00 exclusive.
- Appends new rows to Google Sheets through a Google Apps Script Web App webhook.

### Scope
- Included: Telegram bot ingestion, local durable storage, previous-day selection, URL extraction, Google Sheets append, duplicate prevention, dry-run validation, Windows scheduling.
- Excluded: KakaoTalk extraction, Telegram group moderation, public bot operation, OAuth login flow for personal Google accounts, content summarization by default.

### Inputs
| Item | Format | Source | Notes |
|---|---|---|---|
| Telegram bot updates | Telegram Bot API JSON | Telegram private chat | Text messages, forwarded text, link messages, and captions are accepted. |
| Authorized chat allowlist | JSON or environment variable | User-managed config | Only the user's Telegram chat ID is accepted. |
| Bot token | Secret string | Environment variable or `secrets/telegram-bot-token.txt` | Never committed. Redacted in logs. |
| Apps Script Web App URL | HTTPS URL | `config.json` | Deployed from the target Google Sheet, ending in `/exec`. |
| Apps Script shared secret | Secret string | `secrets/apps-script-secret.txt` | Must match `SHARED_SECRET` in `apps_script/Code.gs`. |
| Export schedule | OS scheduler config | Windows Task Scheduler | Daily at 13:00 Asia/Seoul. |
| Local ledger | SQLite or JSONL | `data/telegram_memos.sqlite3` or `data/telegram_memos.jsonl` | Source of truth for export and retry. |

### Outputs
| Item | Format | Destination | Notes |
|---|---|---|---|
| Daily Google Sheets rows | Spreadsheet rows | Target Google Sheet tab | One row per unique memo/link record. |
| Export manifest | JSON | `output/step04_export_manifest.json` | Counts, date window, inserted IDs, skipped IDs. |
| Dry-run preview | CSV or JSON | `output/step03_daily_preview.csv` | Used before live export and for debugging. |
| Run log | Text or JSONL | `logs/telegram_memo_sheets.log` | Must not include full tokens or shared secrets. |

### Constraints
- Telegram is the new input source; KakaoTalk extraction is deliberately excluded for safety and stability.
- Date windows use Asia/Seoul time. A 2026-06-10 13:00 run exports 2026-06-09 12:00:00 <= timestamp < 2026-06-10 12:00:00.
- The bot must reject all non-allowlisted `chat_id` values.
- Google Sheets writes use an Apps Script Web App deployed from the target spreadsheet.
- Apps Script shared secret, bot token, local database, and raw message logs are ignored by git.
- The workflow must be idempotent: rerunning the same date must not duplicate rows.
- Telegram message delivery and scheduled export are separate processes; export must not depend on Telegram being reachable at noon.

### Terms
| Term | Definition |
|---|---|
| Capture bot | Telegram bot that receives the user's links and memos. |
| Local ledger | Durable local record store containing normalized Telegram messages before export. |
| Export window | Previous day 12:00 inclusive to current day 12:00 exclusive in KST. |
| Stable record ID | Deterministic hash generated from Telegram chat ID, message ID, timestamp, and normalized text. |
| Authorized chat | Telegram `chat_id` explicitly allowed in config. |
| Apps Script Web App | Google Sheet-bound endpoint that receives POST payloads and appends rows with `SpreadsheetApp`. |
| Shared secret | Long random value checked by Apps Script before accepting an export payload. |

## 2. Workflow Definition

### End-to-End Flow

```mermaid
flowchart TD
    A["User sends link or memo to Telegram bot"] --> B["Step 01: Ingest Telegram Update"]
    B --> C{"Authorized chat"}
    C -->|"No"| D["Step 02A: Reject and Log"]
    C -->|"Yes"| E["Step 02B: Normalize and Store"]
    E --> F["Step 03: Build Noon Window Export"]
    F --> G{"Rows found"}
    G -->|"No"| H["Step 04A: Write Empty Manifest"]
    G -->|"Yes"| I["Step 04B: Append to Google Sheets"]
    I --> J["Step 05: Validate and Report"]
    H --> J
    D --> J
```

### LLM vs Code Boundary
| LLM handles | Code handles |
|---|---|
| Design review, risk assessment, optional future classification rules, and deciding whether ambiguous new content types need user review. | Telegram API polling or webhook handling, allowlist checks, URL extraction, timestamp conversion, local storage, date filtering, duplicate detection, Apps Script webhook calls, schedule execution, manifest generation. |

#### Step 01: Ingest Telegram Update
1) Step Goal:
Receive Telegram bot updates and convert each relevant update into a raw ingestion event.

2) Input / Output:
- Input: Telegram Bot API update JSON.
- Output: `output/step01_raw_update.json` for debug samples and an in-memory ingestion event for normal operation.

3) LLM Decision Area:
None for routine execution. LLM may later help review new Telegram update types if the bot starts receiving unsupported formats.

4) Code Processing Area:
Call Telegram Bot API by polling or webhook, parse update IDs, extract `chat_id`, `message_id`, timestamp, text, caption, entities, and forward metadata when present.

5) Success Criteria:
Each supported Telegram update is parsed into a raw event with a timestamp, source identifiers, and message text or caption.

6) Validation Method:
Schema validation checks required fields and rejects malformed updates before storage.

7) Failure Handling:
Retry transient Telegram API failures with bounded backoff. Abort startup if the bot token is missing. Log unsupported update types without treating them as fatal.

8) Skills / Scripts:
- Skill: none
- Script: `scripts/telegram_ingest.py`

9) Intermediate Artifact Rule:
`output/step01_raw_update.json`

#### Step 02A: Reject Unauthorized Chat
1) Step Goal:
Prevent any non-allowlisted Telegram user or chat from being stored or exported.

2) Input / Output:
- Input: Raw ingestion event with `chat_id`.
- Output: Redacted rejection log entry.

3) LLM Decision Area:
None. Authorization must be deterministic.

4) Code Processing Area:
Compare `chat_id` to configured allowlist and discard messages from unknown chats.

5) Success Criteria:
Unknown chats never enter the local ledger and never reach Google Sheets.

6) Validation Method:
Unit test with allowed and disallowed chat IDs; inspect logs to confirm raw message content is not persisted for rejected users.

7) Failure Handling:
If allowlist config is missing, fail closed and reject all updates until configuration is fixed.

8) Skills / Scripts:
- Skill: none
- Script: `scripts/telegram_ingest.py`

9) Intermediate Artifact Rule:
`output/step02A_rejected_update.json`

#### Step 02B: Normalize and Store
1) Step Goal:
Convert authorized Telegram messages into normalized records and persist them in the local ledger.

2) Input / Output:
- Input: Authorized raw ingestion event.
- Output: Durable ledger row with stable record ID, timestamp, text, extracted URLs, and source metadata.

3) LLM Decision Area:
None by default. Optional future enhancement may use an LLM to classify memo categories, but the base design avoids model calls for privacy and reliability.

4) Code Processing Area:
Normalize whitespace, extract URLs using deterministic parsing, compute stable record ID, and upsert into SQLite or append JSONL with duplicate guard.

5) Success Criteria:
Each authorized message is stored exactly once and can be queried by KST date window.

6) Validation Method:
Run parser tests for plain memo, single URL, multiple URLs, forwarded message text, and multiline captions.

7) Failure Handling:
If storage write fails, log the failure and keep polling stopped or degraded rather than acknowledging silent data loss. On duplicate message ID, keep the original record.

8) Skills / Scripts:
- Skill: none
- Script: `scripts/telegram_ingest.py`

9) Intermediate Artifact Rule:
`output/step02B_normalized_record.json`

#### Step 03: Build Noon Window Export
1) Step Goal:
At daily 13:00 KST execution, select records from previous day 12:00 through current day 12:00 and prepare spreadsheet rows.

2) Input / Output:
- Input: Local ledger records and scheduler execution timestamp.
- Output: CSV or JSON preview of rows selected for export.

3) LLM Decision Area:
None. Date selection must be deterministic.

4) Code Processing Area:
Compute the previous-noon-to-current-noon KST window, query `start <= captured_at_kst < end`, map records to sheet columns, and compare against exported IDs if local export state exists.

5) Success Criteria:
A run at 2026-06-10 13:00 KST selects records captured from 2026-06-09 12:00:00 through before 2026-06-10 12:00:00 KST only.

6) Validation Method:
Boundary tests for 11:59:59, 12:00:00, daylight-independent KST conversion, empty window, and rerun of the same window.

7) Failure Handling:
If the ledger is unavailable or corrupted, abort export and write a failure manifest without touching Google Sheets.

8) Skills / Scripts:
- Skill: none
- Script: `scripts/export_previous_day.py`

9) Intermediate Artifact Rule:
`output/step03_daily_preview.csv`

#### Step 04A: Write Empty Manifest
1) Step Goal:
Record a successful no-op when the scheduled noon-to-noon window has no messages to export.

2) Input / Output:
- Input: Empty row set from Step 03.
- Output: Manifest showing zero selected rows and zero inserted rows.

3) LLM Decision Area:
None.

4) Code Processing Area:
Write a JSON manifest containing export date, selected count, inserted count, skipped count, and status `no_rows`.

5) Success Criteria:
The scheduled run exits successfully and leaves an auditable no-op record.

6) Validation Method:
Check manifest schema and verify Google Sheets append was not called.

7) Failure Handling:
If manifest write fails, log the error and return a nonzero exit code for scheduler visibility.

8) Skills / Scripts:
- Skill: none
- Script: `scripts/export_previous_day.py`

9) Intermediate Artifact Rule:
`output/step04A_empty_manifest.json`

#### Step 04B: Append to Google Sheets
1) Step Goal:
Append prepared rows to the target Google Sheet through an Apps Script Web App webhook.

2) Input / Output:
- Input: Step 03 prepared rows and Apps Script webhook config.
- Output: Inserted spreadsheet rows and export manifest.

3) LLM Decision Area:
None. External API writes must be scripted and repeatable.

4) Code Processing Area:
Load the shared secret, POST rows to Apps Script, let Apps Script ensure sheet headers and duplicate `record_id` checks, then record inserted or skipped IDs from the response.

5) Success Criteria:
All non-duplicate previous-day records appear in Google Sheets with the expected columns and no duplicate stable IDs.

6) Validation Method:
Compare prepared row IDs to inserted or skipped IDs returned by Apps Script, then verify counts in the manifest.

7) Failure Handling:
Retry transient webhook errors with bounded backoff. Abort on missing webhook URL, shared secret mismatch, Apps Script authorization errors, or malformed responses.

8) Skills / Scripts:
- Skill: none
- Script: `scripts/export_previous_day.py`

9) Intermediate Artifact Rule:
`output/step04B_export_manifest.json`

#### Step 05: Validate and Report
1) Step Goal:
Validate the run result and produce a concise status report for local inspection.

2) Input / Output:
- Input: Export manifest, log entries, and optional Google Sheets read-back result.
- Output: Final run status in logs and optional `output/step05_run_report.md`.

3) LLM Decision Area:
LLM may summarize repeated failure logs during manual troubleshooting, but routine validation is deterministic.

4) Code Processing Area:
Check counts, verify manifest fields, write success or failure status, and return an exit code suitable for Windows Task Scheduler.

5) Success Criteria:
The run has one terminal status: `DONE` for successful export or no-op, `FAILED` for unrecoverable error, or `NEEDS_USER_INPUT` when webhook/config are missing.

6) Validation Method:
Manifest schema validation and process exit code checks.

7) Failure Handling:
Escalate missing webhook URL, missing shared secret, invalid Apps Script deployment, invalid chat allowlist, and corrupted ledger as user-action-required failures.

8) Skills / Scripts:
- Skill: none
- Script: `scripts/export_previous_day.py`

9) Intermediate Artifact Rule:
`output/step05_run_report.md`

### State Model
| State | Entry Condition | Exit Condition | Next State |
|---|---|---|---|
| `COLLECTING_REQUIREMENTS` | User is deciding source, export range, and Google auth model. | Telegram bot, previous-day export window, and Apps Script webhook auth are selected. | `PLANNING` |
| `PLANNING` | Folder structure, scripts, secrets, sheet schema, and scheduler rules are being designed. | Implementation checklist is ready. | `RUNNING_SCRIPT` or `VALIDATING` |
| `RUNNING_SCRIPT` | Ingestion or export script is executing. | Script completes, fails, or needs missing configuration. | `VALIDATING` or `FAILED` |
| `VALIDATING` | Output rows, manifest, duplicate rules, and webhook behavior are being checked. | Validation result is known. | `DONE` or `NEEDS_USER_INPUT` or `FAILED` |
| `NEEDS_USER_INPUT` | Human action is required, such as creating a bot, setting secrets, or deploying the Apps Script Web App. | User completes the required action. | `PLANNING` or `DONE` |
| `DONE` | Daily export or validated no-op has completed successfully. | Terminal | none |
| `FAILED` | Recovery is not possible without code or environment correction. | Terminal | none |

## 3. Implementation Spec

### Recommended Folder Structure
```text
/Agents/TelegramMemoSheets
  AGENTS.md
  README.md
  config.example.json
  requirements.txt
  /.codex
    /skills
      /telegram-memo-sheets
        SKILL.md
        /scripts
        /references
    /agents
  /data
    telegram_memos.sqlite3
  /docs
  /logs
  /output
  /scripts
    telegram_ingest.py
    export_previous_day.py
    install_windows_task.ps1
    validate_config.py
  /secrets
    apps-script-secret.txt
    telegram-bot-token.txt
```

### AGENTS.md Responsibilities
- Route implementation work toward a single Codex agent plus deterministic scripts.
- Require all secrets to live under `secrets/` or environment variables and remain ignored by git.
- Require authorization checks for Telegram `chat_id` before storing any message content.
- Require date logic to use Asia/Seoul and previous-day 12:00-to-current-day 12:00 windows for scheduled exports.
- Require dry-run support before any Google Sheets write.
- Keep changes surgical: no KakaoTalk scraping, no UI automation, no unrelated sync destinations.

### Custom Agent Definitions
| Name | Path | Role | Required Fields |
|---|---|---|---|
| none | none | A custom subagent is not justified because the workflow is small, deterministic, and best handled by one Codex agent plus scripts. | none |

### Skill and Script Inventory
| Name | Type | Role | Trigger Condition |
|---|---|---|---|
| telegram-memo-sheets | skill | Repo-local implementation guidance for this workflow, including setup, schema, security checks, and validation commands. | Used when implementing or maintaining this automation. |
| `scripts/telegram_ingest.py` | script | Polls or receives Telegram bot updates, checks allowlist, normalizes messages, and stores records. | Runs continuously or on a short recurring schedule. |
| `scripts/export_previous_day.py` | script | Selects scheduled noon-to-noon records and posts them to Apps Script for Google Sheets append. | Runs daily at 13:00 KST. |
| `scripts/install_windows_task.ps1` | script | Registers Windows Task Scheduler entries for ingestion and export. | Used during setup or schedule changes. |
| `scripts/validate_config.py` | script | Checks required secrets, Apps Script Web App URL, sheet name, and authorized chat IDs. | Used before first live run and after config changes. |

### AGENTS.md 작성 원칙

이 프로젝트의 AGENTS.md는 아래 4가지 원칙을 따라 작성한다. 원칙 나열이 아니라, 이 자동화의 개인정보와 외부 API 쓰기 위험을 줄이는 기준으로 50줄 이내에 정리한다.

| 원칙 | 핵심 | 자기 검증 테스트 |
|------|------|-----------------|
| **구현 전에 생각하라** | 구현 전에 입력 경로, 날짜 범위, 인증 방식, 저장 범위를 명시한다. | "KakaoTalk scraping 제외, Telegram 입력, 전날 KST 범위, 서비스 계정 사용이 문서화됐는가?" |
| **단순함 우선** | Telegram 수집, 로컬 저장, Sheets 내보내기만 구현한다. 분류나 요약은 기본 범위에 넣지 않는다. | "사용자가 요청하지 않은 분류, 요약, 미디어 저장이 추가됐는가?" |
| **수술적 변경** | 필요한 파일과 스크립트만 추가하고 기존 KakaoTokMemo 코드를 임의로 뒤섞지 않는다. | "변경된 모든 파일이 이 자동화의 성공 조건과 직접 연결되는가?" |
| **목표 중심 실행** | 매일 정오에 전날 레코드를 중복 없이 내보내는 검증 루프를 우선한다. | "dry-run, 날짜 경계 테스트, 중복 방지 테스트가 있는가?" |

**트레이드오프**: 이 가이드라인은 안전성과 반복 가능성에 영향을 준다. 단순 작업에는 결정적 스크립트를 사용하고, 외부 API 쓰기 전에 dry-run과 config validation을 먼저 실행한다.

**이 가이드라인이 잘 작동하고 있다면:**
- Telegram 외 사용자의 메시지가 로컬 원장에 저장되지 않는다.
- 전날 12:00부터 당일 12:00까지의 KST 범위가 테스트로 검증된다.
- Google Sheets 재실행 시 중복 행이 생성되지 않는다.

### Skill Creation Rules

> 이 설계에 정의된 모든 스킬은 구현 때 반드시 `skill-creator` 스킬(`/skill-creator`)을 사용하여 생성할 것.
> 직접 SKILL.md를 수동 작성하지 말 것. 이는 frontmatter 누락, description 트리거 실패, 폴더 구조 불일치를 막기 위한 필수 규칙이다.

skill-creator가 보장하는 규격:
1. SKILL.md frontmatter (`name`, `description`) 필수 필드 준수
2. `description`의 트리거 정확도 최적화
3. 스킬 저장 위치 `.codex/skills/<skill-name>/` 규격 준수
4. 폴더 구조 (`SKILL.md` + `scripts/` + `references/`) 규격 준수
5. Progressive disclosure: SKILL.md 본문은 짧게 유지하고 대용량 참조는 `references/`로 분리
6. 테스트 프롬프트 실행 및 결과 검증 완료

### Core Artifacts
| Path | Format | Producer | Purpose |
|---|---|---|---|
| `output/step01_raw_update.json` | JSON | Step 01 | Debug sample of Telegram raw update parsing. |
| `output/step02A_rejected_update.json` | JSON | Step 02A | Redacted unauthorized chat rejection sample. |
| `output/step02B_normalized_record.json` | JSON | Step 02B | Normalized authorized message record sample. |
| `output/step03_daily_preview.csv` | CSV | Step 03 | Dry-run export rows for scheduled noon-to-noon KST window. |
| `output/step04A_empty_manifest.json` | JSON | Step 04A | Successful no-row export manifest. |
| `output/step04B_export_manifest.json` | JSON | Step 04B | Google Sheets append manifest. |
| `output/step05_run_report.md` | Markdown | Step 05 | Human-readable run summary. |

## 4. Validation Checklist

- [ ] Every workflow step has all 9 required fields
- [ ] Intermediate artifacts use the `output/stepNN_<name>.<ext>` rule
- [ ] LLM vs code responsibilities are separated clearly
- [ ] Human review points are explicit where needed
- [ ] Codex skill paths use `.codex/skills/...`
- [ ] Codex custom subagents use `.codex/agents/*.toml`
- [ ] `Custom Agent Definitions` section is present and uses `.codex/agents/*.toml` paths
- [ ] `AGENTS.md 작성 원칙` section is present with 4 principles + self-verification tests + tradeoff + success metrics
- [ ] Skill additions or updates mention `skill-creator`
- [ ] Telegram `chat_id` allowlist behavior is tested
- [ ] Previous-day KST window boundary behavior is tested
- [ ] Google Sheets duplicate prevention is tested

## 5. Maintenance

This document is a pre-implementation plan. When the design changes during implementation:

- Minor changes such as filenames, sheet tab names, or retry counts may be reflected only in implementation code.
- Structural changes such as adding media downloads, webhook hosting, or an LLM categorizer require updating this blueprint.
- Scope changes such as returning to KakaoTalk extraction or adding another destination require re-review before implementation.

Change log format:
| Date | Change | Reason |
|---|---|---|
| 2026-06-09 | Initial Telegram bot and Google Sheets service account design | User selected Telegram as the new input path, previous-day 00:00-24:00 export window, and Google service account authentication. |
| 2026-06-09 | Switched Google write path to Apps Script Web App | User requested Google Sheet writes without Google Cloud Console. |
