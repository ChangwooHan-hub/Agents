# UWB 사용자 메뉴얼

이 문서는 UWB 서비스를 사용자(운영자/개발자) 관점에서 사용하는 방법을 설명합니다.

## 1. 서비스 개요

UWB는 GitHub 이슈를 받아서 작업 항목(work item)으로 전환하고, 승인 게이트를 거쳐 코딩/리뷰/머지결정 에이전트를 실행하는 파이프라인입니다.

핵심 서비스:
- `webhook-api` (`:3000`): GitHub 웹훅 수신
- `orchestrator` (`:3001`): 상태 전이/승인/자동 트리거
- `runner-service` (`:3002`): 코딩/리뷰/머지결정 실행
- `llm-gateway` (`:3003`): LLM 구조화 응답 경계

## 2. 사전 준비

필수:
- Node.js + npm
- Docker (PostgreSQL/Redis 실행용)
- GitHub 저장소(웹훅 연결 대상)

### 2.1 환경 변수

`.env.example`를 복사해 `.env`를 준비합니다.

```powershell
Copy-Item .env.example .env
```

주요 항목:
- `DATABASE_URL`
- `REDIS_URL`
- `WEBHOOK_SECRET`
- `GITHUB_REPOSITORY_ALLOWLIST`
- `LLM_PROVIDER` (`mock` 또는 `openai-compatible`)
- `LLM_API_KEY` (`openai-compatible` 사용 시 필수)

주의:
- 기본 정책에서 `LLM_PROVIDER=mock`은 실제 코딩 실행을 차단합니다.
- 실제 코딩 실행은 `LLM_PROVIDER=openai-compatible`로 설정하세요.

### 2.2 로컬 LLM(Ollama) 연결

Windows 기준 예시:

```powershell
winget install -e --id Ollama.Ollama --accept-package-agreements --accept-source-agreements
& 'C:\Users\User\AppData\Local\Programs\Ollama\ollama.exe' pull llama3.2:3b
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

`.env` 권장값:

```dotenv
LLM_PROVIDER=openai-compatible
LLM_API_BASE_URL=http://127.0.0.1:11434/v1
LLM_API_KEY=ollama-local
AGENT_DEFAULT_MODEL=llama3.2:3b
```

검증:

```powershell
$body = @{
  model = "llama3.2:3b"
  systemPrompt = "You must return valid JSON only."
  userPrompt = "Issue triage for local connectivity check"
  schemaName = "triage_output"
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri http://127.0.0.1:3003/llm/structured-completions -ContentType "application/json" -Body $body
```

## 3. 인프라 실행

PostgreSQL/Redis를 Docker로 실행합니다.

```powershell
docker compose -f docker-compose.infra.yml up -d
```

중지:

```powershell
docker compose -f docker-compose.infra.yml down
```

마이그레이션:

```powershell
cmd /c npm.cmd install
cmd /c npm.cmd run db:migrate
```

## 4. 서비스 실행

각 서비스를 별도 터미널에서 실행합니다.

```powershell
cmd /c npm.cmd run start:webhook-api
cmd /c npm.cmd run start:orchestrator
cmd /c npm.cmd run start:runner-service
cmd /c npm.cmd run start:llm-gateway
```

헬스체크:

```powershell
Invoke-RestMethod http://127.0.0.1:3000/health
Invoke-RestMethod http://127.0.0.1:3001/health
Invoke-RestMethod http://127.0.0.1:3002/health
Invoke-RestMethod http://127.0.0.1:3003/health
```

## 5. GitHub 연동

1. GitHub 저장소 Webhook을 `http(s)://<UWB>/github/webhooks`로 설정합니다.
2. `X-Hub-Signature-256` 검증을 위해 `WEBHOOK_SECRET`를 동일하게 맞춥니다.
3. 허용 저장소를 `GITHUB_REPOSITORY_ALLOWLIST`에 설정합니다.

웹훅 수신이 정상이라면 이슈 생성 시 `work-item`이 자동 생성됩니다.

## 6. 사용자 작업 흐름

이슈 기준 표준 흐름:
1. GitHub 이슈 생성
2. `OPEN -> TRIAGED` 자동 처리
3. 운영자가 `PLANNED`로 전이
4. `plan` 승인 이벤트 생성
5. `APPROVED_FOR_DEV` 전이 (코딩 에이전트 자동 트리거)
6. `REVIEWING` 전이 (리뷰 에이전트 자동 트리거)
7. `REVIEW_PASSED` 전이 (머지결정 에이전트 자동 트리거)
8. `merge` 승인 이벤트 생성 후 `MERGE_READY`

## 7. 운영 API 사용 예시

### 7.1 work-item 목록 확인

```powershell
Invoke-RestMethod http://127.0.0.1:3001/work-items
```

### 7.2 상태 전이

```powershell
$id = "<work_item_id>"
$body = @{
  state = "PLANNED"
  actorType = "user"
  actorId = "ops-user"
  reason = "planning completed"
} | ConvertTo-Json
Invoke-RestMethod -Method Patch -Uri "http://127.0.0.1:3001/work-items/$id/state" -ContentType "application/json" -Body $body
```

### 7.3 승인 이벤트 추가

```powershell
$body = @{
  workItemId = "<work_item_id>"
  subjectType = "plan"
  subjectId = "issue-12-plan"
  action = "approved"
  actorType = "user"
  actorId = "approver"
  reason = "approved"
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:3001/approvals" -ContentType "application/json" -Body $body
```

### 7.4 승인 이력 조회

```powershell
Invoke-RestMethod http://127.0.0.1:3001/approvals/<work_item_id>
```

## 8. 운영 체크리스트

- `webhook-api`가 `202 accepted`를 반환하는지 확인
- `orchestrator` 큐 워커가 동작 중인지 확인
- `work-item` 상태가 기대 전이 순서를 따르는지 확인
- `agent_runs`(dev/review/merge_readiness) 완료 여부 확인
- PR 생성 여부 확인

## 9. 자주 발생하는 문제

### 문제: 이슈가 생성됐는데 작업이 진행되지 않음
- `orchestrator`가 내려가 있거나 큐 소비 중단일 수 있습니다.
- `REDIS_URL`과 큐 상태를 확인하고 서비스 재기동하세요.

### 문제: `APPROVED_FOR_DEV`에서 코딩 에이전트 실패
- `LLM_PROVIDER=mock`이면 실제 실행이 차단됩니다.
- `openai-compatible` + `LLM_API_KEY` 설정 또는 정책 재검토가 필요합니다.

### 문제: 승인했는데 `MERGE_READY` 전이가 안 됨
- `subjectType=merge`의 최신 이벤트가 `approved`인지 확인하세요.

## 10. 참고 문서

- [아키텍처 개요](/C:/Users/User/git/uwb/design/arch/overview.md)
- [API 명세](/C:/Users/User/git/uwb/design/arch/api-spec.md)
- [DB 스키마](/C:/Users/User/git/uwb/design/arch/db-schema.md)
