# UWB Demo

This directory contains operational demo artifacts for the UWB workflow.

## Current Demo Scope

- Work item lifecycle through final gate (`MERGE_READY`)
- Gate checks with approval ledger (`plan`, `merge`)
- Execution report in `final-gate-result.json`

## Run

```powershell
powershell -ExecutionPolicy Bypass -File .\demo\run-final-gate-demo.ps1
```

Optional:

```powershell
powershell -ExecutionPolicy Bypass -File .\demo\run-final-gate-demo.ps1 -WorkItemId <work-item-id>
```

## Step-by-Step Result Export

```powershell
node .\demo\generate-step-report.js
```

Optional target work item:

```powershell
node .\demo\generate-step-report.js <work-item-id>
```

Outputs:

- `demo/step-results.json`
- `demo/step-results.md`

## Keep Seat Connection Live

```powershell
powershell -ExecutionPolicy Bypass -File .\demo\start-seat-live.ps1
```

Runtime status file:

- `demo/runtime/seat-live-status.json`

## Logs

Service verification logs are collected in `demo/logs`.
