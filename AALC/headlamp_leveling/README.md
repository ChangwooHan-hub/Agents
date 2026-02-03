헤드램프 레벨링 개발 모듈

이 디렉터리는 헤드램프 레벨링 개발을 위한 스펙, 설계, 구현 스켈레톤과 테스트 계획을 포함합니다.

주요 파일:
- DEVELOPMENT_PLAN.md: 개발 절차 및 작업 항목
- SPEC.md: 기능/비기능 요구사항
- ARCHITECTURE.md: 아키텍처 개요
- src/: 예제 구현 스켈레톤

다음 단계:
1. 사용자가 이전에 수행한 절차 문서(있다면)를 제공해주세요.
2. 제공 문서를 바탕으로 스펙을 조정하고 구현을 진행합니다.

빌드 전 확인 및 설치
- 프로젝트는 `g++`와 `cmake`(선택)를 사용해 빌드할 수 있습니다.
- 먼저 툴체인이 설치되어 있는지 확인하려면 아래 스크립트를 실행하세요.

Windows (명령 프롬프트):
	headlamp_leveling\check_toolchain.bat

WSL / Linux / macOS:
	bash headlamp_leveling/check_toolchain.sh

빌드 예시 (WSL / Linux / macOS):
```
cmake -S headlamp_leveling -B headlamp_leveling/build
cmake --build headlamp_leveling/build --config Release
./headlamp_leveling/bin/leveling_sim
```

Windows (MinGW/MSYS2):
```
build_windows.bat
```

간단 빌드(대안):
```
bash build_wsl.sh
```

