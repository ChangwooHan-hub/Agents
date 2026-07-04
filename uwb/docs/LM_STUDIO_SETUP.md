# LM Studio + VS Code 연결 가이드

## 🎯 개요
로컬 LM Studio에서 실행하는 **Gemma 4 (e4b)** 모델을 VS Code와 연결하여 개발 환경에서 로컬 LLM 사용 가능

## ✅ 완료된 설정

### 1. `.env` 파일
```
LLM_PROVIDER=openai-compatible
LLM_API_BASE_URL=http://127.0.0.1:8000/v1
LLM_API_KEY=not-needed
AGENT_DEFAULT_MODEL=gemma-4-e4b
```

### 2. Continue 확장 설정
- **파일**: `C:\Users\User\.continue\config.json`
- 로컬 Gemma 4 모델을 기본 모델로 설정
- VS Code에서 AI 기능 사용 가능

### 3. VS Code 설정
- **파일**: `C:\Users\User\AppData\Roaming\Code\User\settings.json`
- Ollama 엔드포인트: `http://localhost:8000`

---

## 🚀 시작 방법

### 1단계: LM Studio 실행
```bash
# LM Studio를 실행하고 Gemma 4 (e4b) 모델 로드
# 포트: 8000
# API 활성화 필수
```

### 2단계: 필요한 VS Code 확장 설치
```
1. "Continue" 확장 설치
2. "Ollama" 확장 (선택사항)
3. "GitHub Copilot" (이미 설치됨)
```

### 3단계: 프로젝트 서비스 시작
```bash
# llm-gateway 서비스 시작 (포트 3003)
npm run start:dev:llm-gateway

# 다른 터미널에서 다른 서비스 시작
npm run start:dev:orchestrator
npm run start:dev:runner-service
npm run start:dev:webhook-api
```

### 4단계: 로컬 모델 사용
VS Code에서:
- **Ctrl+Shift+P** → "Continue: Ask"
- 로컬 Gemma 4 모델이 사용됨
- 질문 입력 후 로컬에서 처리됨

---

## 🔍 LM Studio API 확인

### 모델 목록 조회
```bash
curl -X GET http://localhost:8000/v1/models
```

### Chat Completion 테스트
```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "gemma-4-e4b",
    "messages": [{"role": "user", "content": "Hello"}],
    "temperature": 0.7,
    "max_tokens": 100
  }'
```

---

## 🔗 llm-gateway 통합

### API 엔드포인트

#### 1. 스키마 조회
```bash
GET http://localhost:3003/llm/schemas
```

#### 2. 구조화된 완성 (Structured Completion)
```bash
POST http://localhost:3003/llm/structured-completions
Content-Type: application/json

{
  "model": "gemma-4-e4b",
  "systemPrompt": "You are a code reviewer.",
  "userPrompt": "Review this code...",
  "schemaName": "review_output"
}
```

#### 지원되는 schemaName:
- `triage_output` - 이슈 분류
- `planning_output` - 작업 계획
- `review_output` - 코드 리뷰
- `merge_readiness_output` - 병합 준비 상태
- `coding_patch_output` - 코드 패치 생성

---

## ⚙️ 환경 변수

### 프로젝트 구성 파일
**위치**: `C:\Users\User\git\uwb\.env`

```env
# LM Studio 설정
LLM_PROVIDER=openai-compatible
LLM_GATEWAY_URL=http://127.0.0.1:3003
LLM_API_BASE_URL=http://127.0.0.1:8000/v1
LLM_API_KEY=not-needed
LLM_REQUEST_TIMEOUT_MS=30000
AGENT_DEFAULT_MODEL=gemma-4-e4b
```

### Continue 설정
**위치**: `C:\Users\User\.continue\config.json`

로컬 Gemma 4 모델을 기본 모델로 설정:
```json
{
  "title": "Local Gemma 4 (LM Studio)",
  "provider": "openai",
  "model": "gemma-4-e4b",
  "apiBase": "http://localhost:8000/v1",
  "apiKey": "not-needed"
}
```

---

## 🐛 트러블슈팅

### LM Studio 연결 불가
```
해결:
1. LM Studio가 실행 중인지 확인
2. 포트 8000 확인: netstat -ano | findstr :8000
3. LM Studio API 활성화 확인 (Settings → Server)
```

### 모델 로드 실패
```
해결:
1. LM Studio에서 Gemma 4 (e4b) 모델 다운로드
2. 모델 선택 후 "Load" 클릭
3. /v1/models 엔드포인트로 확인
```

### API 타임아웃
```
해결:
.env에서 LLM_REQUEST_TIMEOUT_MS 증가:
LLM_REQUEST_TIMEOUT_MS=60000
```

---

## 📚 참고 자료

- [LM Studio 공식](https://lmstudio.ai/)
- [Continue.dev](https://continue.dev/)
- [OpenAI API 호환 명세](https://platform.openai.com/docs/api-reference/chat)
- [NestJS llm-gateway 소스](./services/llm-gateway/src/)

---

## 📌 다음 단계

1. **로컬 모델 성능 테스트**
   - 코드 완성 기능 테스트
   - 응답 시간 측정

2. **프롬프트 최적화**
   - Gemma 4 특화 프롬프트 작성
   - 컨텍스트 윈도우 활용

3. **통합 테스트**
   - llm-gateway API 테스트
   - 전체 워크플로우 테스트

4. **성능 최적화**
   - 모델 양자화 설정
   - 캐싱 전략 수립
