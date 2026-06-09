param(
    [string]$ProjectDir = (Resolve-Path "$PSScriptRoot\..").Path,
    [string]$PythonExe = "python",
    [string]$ExportTime = "12:00",
    [int]$IngestIntervalMinutes = 5
)

$ErrorActionPreference = "Stop"

$configPath = Join-Path $ProjectDir "config.json"
if (-not (Test-Path $configPath)) {
    throw "config.json not found at $configPath"
}

$ingestAction = New-ScheduledTaskAction `
    -Execute $PythonExe `
    -Argument ".\scripts\telegram_ingest.py --config .\config.json --once" `
    -WorkingDirectory $ProjectDir

$ingestTrigger = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(1) `
    -RepetitionInterval (New-TimeSpan -Minutes $IngestIntervalMinutes) `
    -RepetitionDuration (New-TimeSpan -Days 3650)

Register-ScheduledTask `
    -TaskName "TelegramMemoSheets-Ingest" `
    -Action $ingestAction `
    -Trigger $ingestTrigger `
    -Description "Poll Telegram bot and store authorized memo messages." `
    -Force | Out-Null

$exportAction = New-ScheduledTaskAction `
    -Execute $PythonExe `
    -Argument ".\scripts\export_previous_day.py --config .\config.json" `
    -WorkingDirectory $ProjectDir

$exportTrigger = New-ScheduledTaskTrigger -Daily -At $ExportTime

Register-ScheduledTask `
    -TaskName "TelegramMemoSheets-ExportPreviousDay" `
    -Action $exportAction `
    -Trigger $exportTrigger `
    -Description "Export previous KST day's Telegram memos to Google Sheets." `
    -Force | Out-Null

Write-Host "Registered TelegramMemoSheets-Ingest every $IngestIntervalMinutes minutes."
Write-Host "Registered TelegramMemoSheets-ExportPreviousDay daily at $ExportTime."
