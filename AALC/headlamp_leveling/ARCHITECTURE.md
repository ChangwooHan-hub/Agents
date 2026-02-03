# 아키텍처 개요

## 주요 컴포넌트
- SensorReader: IMU/포텐셔미터/CAN 센서로부터 현재 차량 자세를 읽음
- CalibrationManager: 초기 오프셋 및 캘리브레이션 데이터 관리
- LevelingController: 제어 알고리즘(예: PID)로 목표 각도 계산
- ActuatorDriver: 모터/서보로 명령을 변환하여 출력
- Diagnostic/Comm: CAN 또는 시리얼을 통한 진단 및 설정

## 데이터 플로우
Sensor -> SensorReader -> LevelingController -> ActuatorDriver -> Actuator

## 제어 루프
- 주기: 설정 가능 (기본 50 ms)
- 루프 내 안전 체크: 센서 유효성, 출력 제한, 통신 상태

## 인터페이스 상세(예시)
- CAN 입력: 차량 자세 정보(예: MSG_ID 0x300, payload: pitch, roll)
- CAN 출력: 레벨링 명령(예: MSG_ID 0x310, payload: target_angle)
