---
name: telegram-memo-sheets
description: Maintain and extend the repo-local TelegramMemoSheets automation that captures private Telegram bot messages, stores them in a local ledger, and exports the previous KST day to Google Sheets through an Apps Script Web App webhook. Use when Codex is asked to implement, debug, test, schedule, or modify the Telegram memo/link to Google Sheets workflow in this repository.
---

# Telegram Memo Sheets

## Overview

Use this skill when working inside `TelegramMemoSheets`. The workflow is privacy-sensitive and must remain deterministic: Telegram capture, local ledger storage, previous-day KST export, and Google Sheets writes are handled by scripts, not model judgment.

## Required Checks

- Keep Telegram `chat_id` allowlisting fail-closed. Unknown chats must not be persisted.
- Keep the export window as the previous Asia/Seoul calendar day: `00:00:00 <= captured_at < next 00:00:00`.
- Keep secrets under `secrets/` or environment variables. Never print full bot tokens or Apps Script shared secrets.
- Run dry-run and tests before live Google Sheets writes when behavior changes.
- Preserve idempotency by checking stable `record_id` values before append.

## Script Map

- `scripts/telegram_ingest.py`: poll Telegram Bot API, reject non-allowlisted chats, normalize records, write SQLite.
- `scripts/export_previous_day.py`: select previous-day KST records, write preview/manifest, append to Google Sheets.
- `scripts/validate_config.py`: check config, token location, allowlist, ledger initialization, webhook URL, and shared secret file.
- `scripts/install_windows_task.ps1`: register scheduled ingestion and daily noon export.

## Implementation Workflow

1. Read `AGENTS.md` and `config.example.json`.
2. Inspect the relevant script or package module before editing.
3. Make narrowly scoped changes.
4. Run `python -m py_compile` on changed Python files.
5. Run `python -m unittest discover -s tests` for behavior changes.
6. For export changes, run `scripts/export_previous_day.py --dry-run` against test data before a live write.

## Reference

For the full design rationale, read `../blueprint-telegram-memo-sheets.md` from the `Agents` root when needed.
