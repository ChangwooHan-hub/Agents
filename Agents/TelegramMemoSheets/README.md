# TelegramMemoSheets

Telegram bot messages are stored in a local SQLite ledger. Every day at 13:00, records from the previous day 12:00 through the current day 12:00 Korea Standard Time are exported to Google Sheets through a Google Apps Script Web App.

This version does not require Google Cloud Console, a service account, or Google API client libraries.

## Project Layout

- `scripts/telegram_ingest.py`: poll Telegram Bot API, reject unknown chats, and store authorized messages.
- `scripts/export_previous_day.py`: export the scheduled noon-to-noon KST window to Apps Script.
- `scripts/validate_config.py`: check local config, secrets, and ledger initialization.
- `scripts/install_windows_task.ps1`: register Windows Task Scheduler jobs.
- `apps_script/Code.gs`: paste this into the Google Sheet's Apps Script editor.

## 1. Create A Telegram Bot

1. Open `@BotFather` in Telegram.
2. Run `/newbot` and follow the prompts.
3. Save the token to:

```text
C:\Users\User\git\Agents\TelegramMemoSheets\secrets\telegram-bot-token.txt
```

4. Send any message to your new bot.
5. Get your `chat_id`:

```powershell
cd C:\Users\User\git\Agents\TelegramMemoSheets
$token = Get-Content .\secrets\telegram-bot-token.txt
Invoke-RestMethod "https://api.telegram.org/bot$token/getUpdates"
```

Copy `message.chat.id` into `config.json`:

```json
"allowed_chat_ids": [987654321]
```

## 2. Create The Apps Script Web App

1. Open the target Google Sheet.
2. Go to `Extensions -> Apps Script`.
3. Replace the script contents with `apps_script/Code.local.gs` if it exists. Otherwise use `apps_script/Code.gs` and replace `REPLACE_WITH_LONG_RANDOM_SECRET` manually.
4. Generate a long random secret and put the same value in both places:
   - `SHARED_SECRET` in Apps Script
   - `secrets/apps-script-secret.txt` locally
5. In Apps Script, deploy with `Deploy -> New deployment -> Web app`.
6. Use these deployment options:
   - Execute as: `Me`
   - Who has access: `Anyone`
7. Copy the Web App URL ending in `/exec`.
8. Put it in `config.json` as `apps_script.webhook_url`.

The shared secret is required because the Web App URL can receive external POST requests.

## 3. Local Setup

```powershell
cd C:\Users\User\git\Agents\TelegramMemoSheets
Copy-Item .\config.example.json .\config.json
New-Item -ItemType Directory -Force .\secrets, .\data, .\logs, .\output
```

Edit `config.json`:

- `telegram.allowed_chat_ids`
- `apps_script.webhook_url`
- optionally `apps_script.sheet_name`

Create secrets:

```powershell
Set-Content .\secrets\telegram-bot-token.txt "YOUR_TELEGRAM_BOT_TOKEN"
Set-Content .\secrets\apps-script-secret.txt "THE_SAME_LONG_SECRET_USED_IN_CODE_GS"
```

## 4. Validate Config

```powershell
python .\scripts\validate_config.py --config .\config.json
```

To verify that the deployed Apps Script Web App is reachable:

```powershell
python .\scripts\validate_config.py --config .\config.json --check-webhook
```

If this returns `Apps Script HTTP error 401`, the request did not reach `doPost`. Reopen Apps Script and check:

- Deployment type is `Web app`.
- Execute as is `Me`.
- Who has access is `Anyone`.
- The URL copied into `config.json` is the Web App URL ending in `/exec`.
- After editing `Code.gs`, create a new deployment version or redeploy the Web App.

If Apps Script returns JSON with `unauthorized`, the deployment is reachable but `SHARED_SECRET` does not match `secrets/apps-script-secret.txt`.

## 5. Test Telegram Ingest

Send a link or memo to your bot, then run:

```powershell
python .\scripts\telegram_ingest.py --config .\config.json --once
```

## 6. Dry-Run Export

Dry-run writes local preview and manifest files only. Without `--date`, the export window is previous day 12:00 through current day 12:00 KST.

```powershell
python .\scripts\export_previous_day.py --config .\config.json --dry-run
```

For a specific date:

```powershell
python .\scripts\export_previous_day.py --config .\config.json --date 2026-06-08 --dry-run
```

`--date` keeps the old manual behavior and exports that full KST calendar day.

## 7. Live Export

```powershell
python .\scripts\export_previous_day.py --config .\config.json
```

Apps Script checks the `record_id` column and skips duplicates.

## 8. Windows Scheduler

Defaults:

- Ingest: every 60 minutes
- Export: every day at 13:00, covering previous day 12:00 through current day 12:00 KST

```powershell
powershell.exe -ExecutionPolicy Bypass -File .\scripts\install_windows_task.ps1
```

## Sheet Columns

```text
record_id, captured_date, captured_time, type, title_or_summary, url, memo, raw_message, source, telegram_chat_id, telegram_message_id, imported_at
```

## Safety Notes

- `secrets/`, `data/*.sqlite3`, `logs/`, and `output/` are ignored by git.
- Unknown Telegram chats are rejected before storage.
- The scheduled export window is previous day 12:00 through current day 12:00 KST.
- The Apps Script Web App is externally callable, so keep the shared secret long and private.
