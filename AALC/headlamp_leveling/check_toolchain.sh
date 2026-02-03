#!/usr/bin/env bash
set -euo pipefail
echo "Checking required build tools..."

missing=0
if ! command -v g++ >/dev/null 2>&1; then
  echo "- g++ not found"
  missing=1
else
  echo "- g++: $(g++ --version | head -n1)"
fi

if ! command -v cmake >/dev/null 2>&1; then
  echo "- cmake not found"
  missing=1
else
  echo "- cmake: $(cmake --version | head -n1)"
fi

if [ "$missing" -ne 0 ]; then
  echo
  echo "One or more required tools are missing. Install instructions (examples):"
  echo
  echo "WSL / Ubuntu:" 
  echo "  sudo apt update && sudo apt install -y build-essential cmake g++"
  echo
  echo "MSYS2 / MinGW (Windows):"
  echo "  pacman -Syu"
  echo "  pacman -S mingw-w64-ucrt-x86_64-toolchain mingw-w64-ucrt-x86_64-cmake"
  echo
  echo "Visual Studio (Windows - MSVC):"
  echo "  Install 'Desktop development with C++' workload and use Developer Command Prompt"
  exit 2
fi

echo "All required tools found. You can build using CMake or the provided scripts."
echo "CMake build example: cmake -S headlamp_leveling -B headlamp_leveling/build && cmake --build headlamp_leveling/build --config Release"
