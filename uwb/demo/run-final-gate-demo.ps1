param(
  [string]$BaseUrl = "http://127.0.0.1:3001",
  [string]$WorkItemId = ""
)

$ErrorActionPreference = "Stop"

function Invoke-JsonRequest {
  param(
    [string]$Method,
    [string]$Url,
    [object]$Body = $null
  )

  $headers = @{
    "Content-Type" = "application/json"
  }

  if ($null -eq $Body) {
    return Invoke-RestMethod -Method $Method -Uri $Url -Headers $headers -TimeoutSec 10
  }

  $payload = $Body | ConvertTo-Json -Depth 10
  return Invoke-RestMethod -Method $Method -Uri $Url -Headers $headers -Body $payload -TimeoutSec 10
}

function Transition-State {
  param(
    [string]$Id,
    [string]$State,
    [string]$Reason
  )

  return Invoke-JsonRequest -Method "PATCH" -Url "$BaseUrl/work-items/$Id/state" -Body @{
    state     = $State
    actorType = "system"
    actorId   = "demo-operator"
    reason    = $Reason
  }
}

$health = Invoke-JsonRequest -Method "GET" -Url "$BaseUrl/health"
if ($health.status -ne "ok") {
  throw "orchestrator is not healthy"
}

if ([string]::IsNullOrWhiteSpace($WorkItemId)) {
  $items = Invoke-JsonRequest -Method "GET" -Url "$BaseUrl/work-items"
  $candidate = $items |
    Where-Object { $_.title -like "DEMO-OPS-UWB-*" } |
    Sort-Object createdAt -Descending |
    Select-Object -First 1

  if ($null -eq $candidate) {
    throw "no demo work item found with title pattern DEMO-OPS-UWB-*"
  }

  $WorkItemId = $candidate.id
}

$current = Invoke-JsonRequest -Method "GET" -Url "$BaseUrl/work-items/$WorkItemId"
$stateOrder = @(
  "OPEN",
  "TRIAGED",
  "PLANNED",
  "APPROVED_FOR_DEV",
  "IN_PROGRESS",
  "DRAFT_PR",
  "VALIDATING",
  "REVIEWING",
  "REVIEW_PASSED",
  "MERGE_READY"
)

$targetFlow = @("IN_PROGRESS", "DRAFT_PR", "VALIDATING", "REVIEWING", "REVIEW_PASSED")
$stateIndex = @{}
for ($i = 0; $i -lt $stateOrder.Count; $i++) {
  $stateIndex[$stateOrder[$i]] = $i
}

foreach ($next in $targetFlow) {
  if ($stateIndex[$current.state] -lt $stateIndex[$next]) {
    $current = Transition-State -Id $WorkItemId -State $next -Reason "demo transition to $next"
  }
}

$approvals = Invoke-JsonRequest -Method "GET" -Url "$BaseUrl/approvals/$WorkItemId"
$latestMergeApproval = $approvals |
  Where-Object { $_.subjectType -eq "merge" } |
  Sort-Object createdAt -Descending |
  Select-Object -First 1

if ($null -eq $latestMergeApproval -or $latestMergeApproval.action -ne "approved") {
  $mergeSubjectId = "merge-" + (Get-Date -Format "yyyyMMddHHmmss")
  Invoke-JsonRequest -Method "POST" -Url "$BaseUrl/approvals" -Body @{
    workItemId = $WorkItemId
    subjectType = "merge"
    subjectId = $mergeSubjectId
    action = "approved"
    actorType = "user"
    actorId = "ops-admin"
    reason = "demo final merge approval"
  } | Out-Null
}

$current = Invoke-JsonRequest -Method "GET" -Url "$BaseUrl/work-items/$WorkItemId"
if ($current.state -ne "MERGE_READY") {
  $current = Transition-State -Id $WorkItemId -State "MERGE_READY" -Reason "demo final gate completed"
}

$finalWorkItem = Invoke-JsonRequest -Method "GET" -Url "$BaseUrl/work-items/$WorkItemId"
$finalTransitions = Invoke-JsonRequest -Method "GET" -Url "$BaseUrl/work-items/$WorkItemId/transitions"
$finalApprovals = Invoke-JsonRequest -Method "GET" -Url "$BaseUrl/approvals/$WorkItemId"

$result = [ordered]@{
  generatedAt = (Get-Date).ToString("o")
  baseUrl = $BaseUrl
  workItemId = $WorkItemId
  title = $finalWorkItem.title
  finalState = $finalWorkItem.state
  transitionCount = @($finalTransitions).Count
  approvalCount = @($finalApprovals).Count
}

$resultPath = Join-Path $PSScriptRoot "final-gate-result.json"
$result | ConvertTo-Json -Depth 10 | Set-Content -Path $resultPath -Encoding utf8
$result | ConvertTo-Json -Depth 10
