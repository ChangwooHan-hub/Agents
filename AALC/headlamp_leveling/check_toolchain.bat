@echo off
echo Checking required build tools...
where g++ >nul 2>nul
if %errorlevel% neq 0 (
  echo - g++ not found
  set MISSING=1
) else (
  g++ --version | findstr /R /C:"" >nul
  echo - g++ found
)

where cmake >nul 2>nul
if %errorlevel% neq 0 (
  echo - cmake not found
  set MISSING=1
) else (
  cmake --version | findstr /R /C:"" >nul
  echo - cmake found
)

if defined MISSING (
  echo.
  echo One or more required tools are missing. Example install options:
  echo WSL/Ubuntu: sudo apt update && sudo apt install -y build-essential cmake g++
  echo MSYS2: pacman -S mingw-w64-ucrt-x86_64-toolchain mingw-w64-ucrt-x86_64-cmake
  echo Visual Studio: install 'Desktop development with C++' workload
  exit /b 2
)

echo All required tools found. Use the provided build scripts or CMake.
echo CMake example: cmake -S headlamp_leveling -B headlamp_leveling/build && cmake --build headlamp_leveling/build --config Release
