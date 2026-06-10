param(
    [string]$ProjectDir = (Resolve-Path "$PSScriptRoot\..").Path,
    [string]$PythonExe = "",
    [string]$ExportTime = "13:00",
    [int]$IngestIntervalMinutes = 60
)

$ErrorActionPreference = "Stop"

$ProjectDir = (Resolve-Path $ProjectDir).Path
$configPath = Join-Path $ProjectDir "config.json"
if (-not (Test-Path $configPath)) {
    throw "config.json not found at $configPath"
}

function Resolve-PythonExe {
    param([string]$RequestedPython)

    if ($RequestedPython) {
        $resolved = (Get-Command $RequestedPython -ErrorAction Stop).Source
        return $resolved
    }

    $candidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python311\python.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\Python\Python312\python.exe")
    )
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            return $candidate
        }
    }

    return (Get-Command python -ErrorAction Stop).Source
}

$PythonExe = Resolve-PythonExe -RequestedPython $PythonExe
$ingestScript = Join-Path $ProjectDir "scripts\telegram_ingest.py"
$exportScript = Join-Path $ProjectDir "scripts\export_previous_day.py"
$ingestArgs = ('"{0}" --config "{1}" --once' -f $ingestScript, $configPath)
$exportArgs = ('"{0}" --config "{1}"' -f $exportScript, $configPath)

$ingestAction = New-ScheduledTaskAction `
    -Execute $PythonExe `
    -Argument $ingestArgs `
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
    -Argument $exportArgs `
    -WorkingDirectory $ProjectDir

$exportTrigger = New-ScheduledTaskTrigger -Daily -At $ExportTime

Register-ScheduledTask `
    -TaskName "TelegramMemoSheets-ExportPreviousDay" `
    -Action $exportAction `
    -Trigger $exportTrigger `
    -Description "Export previous noon to current noon KST Telegram memos to Google Sheets." `
    -Force | Out-Null

Write-Host "Registered TelegramMemoSheets-Ingest every $IngestIntervalMinutes minutes."
Write-Host "Registered TelegramMemoSheets-ExportPreviousDay daily at $ExportTime."
Write-Host "Python: $PythonExe"
