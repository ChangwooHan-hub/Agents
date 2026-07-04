param(
  [string]$SmeeUrl = "https://smee.io/6QOmUnsUb5AIRPM",
  [string]$WebhookSecret = "local-webhook-secret-uwb"
)

$ErrorActionPreference = "Stop"

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$logDir = Join-Path $PSScriptRoot "logs"
$runtimeDir = Join-Path $PSScriptRoot "runtime"
New-Item -ItemType Directory -Force -Path $logDir, $runtimeDir | Out-Null

$token = [Environment]::GetEnvironmentVariable("GITHUB_TOKEN", "User")
if ([string]::IsNullOrWhiteSpace($token)) {
  $token = [Environment]::GetEnvironmentVariable("GH_TOKEN", "User")
}
if ([string]::IsNullOrWhiteSpace($token)) {
  throw "Missing user-level GITHUB_TOKEN or GH_TOKEN"
}

function Stop-PortProcess {
  param([int]$Port)
  $listeners = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
  foreach ($listener in $listeners) {
    try {
      Stop-Process -Id $listener.OwningProcess -Force -ErrorAction SilentlyContinue
    } catch {}
  }
}

function Stop-SmeeForwarders {
  param([string]$ChannelUrl)
  $procs = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      $_.Name -match "node|cmd" -and
      $_.CommandLine -like "*smee-client*" -and
      $_.CommandLine -like "*$ChannelUrl*"
    }
  foreach ($proc in $procs) {
    try {
      Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
    } catch {}
  }
}

function Start-BackgroundProcess {
  param(
    [string]$Name,
    [string]$Command
  )
  $stdout = Join-Path $logDir "$Name.out.log"
  $stderr = Join-Path $logDir "$Name.err.log"
  Remove-Item -ErrorAction SilentlyContinue $stdout, $stderr

  return Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", $Command `
    -WorkingDirectory $projectRoot `
    -WindowStyle Hidden `
    -PassThru `
    -RedirectStandardOutput $stdout `
    -RedirectStandardError $stderr
}

Stop-PortProcess -Port 3000
Stop-PortProcess -Port 3001
Stop-SmeeForwarders -ChannelUrl $SmeeUrl

Start-Sleep -Seconds 1

$webhookCmd = "set PORT=3000&&set DATABASE_URL=postgresql://uwb:uwb@127.0.0.1:55432/uwb&&set REDIS_URL=redis://127.0.0.1:6380&&set WEBHOOK_SECRET=$WebhookSecret&&set WEBHOOK_QUEUE_ENABLED=true&&set GITHUB_TOKEN=$token&&set GITHUB_REPOSITORY_ALLOWLIST=ChangwooHan-hub/Seat&&npm.cmd run start:webhook-api"
$orchestratorCmd = "set PORT=3001&&set DATABASE_URL=postgresql://uwb:uwb@127.0.0.1:55432/uwb&&set REDIS_URL=redis://127.0.0.1:6380&&set ORCHESTRATOR_QUEUE_ENABLED=true&&set GITHUB_TOKEN=$token&&npm.cmd run start:orchestrator"
$smeeCmd = "npx --yes smee-client --url $SmeeUrl --target http://127.0.0.1:3000/github/webhooks"

$webhookProc = Start-BackgroundProcess -Name "webhook.live" -Command $webhookCmd
$orchestratorProc = Start-BackgroundProcess -Name "orchestrator.live" -Command $orchestratorCmd
$smeeProc = Start-BackgroundProcess -Name "smee.live" -Command $smeeCmd

Start-Sleep -Seconds 3

function Test-HealthWithRetry {
  param(
    [int]$Port,
    [int]$Attempts = 8,
    [int]$DelaySeconds = 2
  )

  for ($attempt = 1; $attempt -le $Attempts; $attempt++) {
    try {
      $resp = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 3
      if ($resp.StatusCode -eq 200) {
        return @{
          ok = $true
          statusCode = $resp.StatusCode
          body = $resp.Content
          attempts = $attempt
        }
      }
    } catch {
      if ($attempt -lt $Attempts) {
        Start-Sleep -Seconds $DelaySeconds
        continue
      }
      return @{
        ok = $false
        error = $_.Exception.Message
        attempts = $attempt
      }
    }
  }
}

$health = [ordered]@{}
foreach ($port in 3000, 3001) {
  $health["$port"] = Test-HealthWithRetry -Port $port
}

$result = [ordered]@{
  startedAt = (Get-Date).ToString("o")
  smeeUrl = $SmeeUrl
  processes = [ordered]@{
    webhook = @{ pid = $webhookProc.Id; log = "demo/logs/webhook.live.out.log" }
    orchestrator = @{ pid = $orchestratorProc.Id; log = "demo/logs/orchestrator.live.out.log" }
    smee = @{ pid = $smeeProc.Id; log = "demo/logs/smee.live.out.log" }
  }
  health = $health
}

$resultPath = Join-Path $runtimeDir "seat-live-status.json"
$result | ConvertTo-Json -Depth 10 | Set-Content -Path $resultPath -Encoding utf8
$result | ConvertTo-Json -Depth 10
