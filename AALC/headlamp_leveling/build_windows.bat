@echo off
rem Build script for Windows (MinGW or MSYS2)
if not exist bin mkdir bin

g++ -std=c++17 -O2 headlamp_leveling\src\pid_controller.cpp headlamp_leveling\src\main.cpp -Iheadlamp_leveling\src -o headlamp_leveling\bin\leveling_sim.exe
if %errorlevel% neq 0 (
    echo Build leveling_sim failed
    exit /b %errorlevel%
)

g++ -std=c++17 -O2 headlamp_leveling\src\pid_controller.cpp headlamp_leveling\tests\test_leveling.cpp -Iheadlamp_leveling\src -o headlamp_leveling\bin\test_leveling.exe
if %errorlevel% neq 0 (
    echo Build test_leveling failed
    exit /b %errorlevel%
)

echo Build complete. Run bin\leveling_sim.exe and bin\test_leveling.exe
