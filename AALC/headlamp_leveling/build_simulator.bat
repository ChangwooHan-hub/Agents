@echo off
echo Headlamp Leveling Simulator 빌드를 시작합니다...

if not exist src mkdir src

g++ -std=c++17 src/simulator.cpp src/pid_controller.cpp -o simulator.exe

if %errorlevel% neq 0 (
    echo [ERROR] 빌드 실패! g++ 컴파일러가 설치되어 있는지 확인해주세요.
    pause
    exit /b %errorlevel%
)

echo [SUCCESS] 빌드 성공! simulator.exe 파일이 생성되었습니다.
echo 실행하려면 simulator.exe를 입력하세요.
pause
