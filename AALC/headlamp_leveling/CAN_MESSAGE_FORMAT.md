# CAN 메시지 포맷 설계

공통 규칙
- 엔디언: 리틀엔디언(LSB first)
- 수치 표현: 정수형에 스케일 적용(예: deg * 100 → int16)
- 단위: 각도는 degree (deg)
- 안전: 범위를 벗어나면 무시/진단 플래그 설정

1) VEHICLE_ATTITUDE
- CAN ID: 0x300 (예시)
- 주기: 50 ms
- Payload (8 bytes):
  - Byte0-1: pitch (int16, deg*100, signed)
  - Byte2-3: roll  (int16, deg*100, signed)
  - Byte4-7: reserved / timestamp (optional)

예: pitch = 2.35 deg → raw = int16(2.35 * 100) = 235 → bytes: EB 00 (리틀엔디언)

2) LEVELING_COMMAND
- CAN ID: 0x310
- 주기: 이벤트(변경 시) 또는 50 ms
- Payload (8 bytes):
  - Byte0-1: target_angle (int16, deg*100, signed)
  - Byte2: mode (uint8) 0=auto,1=manual,2=calibration
  - Byte3: status/flags (bitmask)
  - Byte4-7: reserved / checksum

3) LEVELING_STATUS / DIAGNOSTIC
- CAN ID: 0x3F0
- Payload (8 bytes):
  - Byte0: status_code (0=OK,1=ERR_SENSOR,2=ERR_ACTUATOR,...)
  - Byte1: error_flags (bitmask)
  - Byte2-3: current_angle (int16, deg*100)
  - Byte4-7: uptime or reserved

메시지 검증
- 수신 측은 스케일/범위 체크를 수행하고 이상 값(예: |pitch|>30 deg)을 무시하며 진단 플래그를 세운다.
- 변경 로그가 필요하면 timestamp 필드 또는 CAN-SW으로 따로 전송.

확장성
- ID와 페이로드는 차량 네트워크 정책에 맞춰 조정. 실제 배치 시 CAN ID 충돌을 방지하고, 안전 관련 필드는 별도 설계.
