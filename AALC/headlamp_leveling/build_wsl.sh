#!/usr/bin/env bash
set -euo pipefail
mkdir -p headlamp_leveling/bin
g++ -std=c++17 -O2 headlamp_leveling/src/pid_controller.cpp headlamp_leveling/src/main.cpp -Iheadlamp_leveling/src -o headlamp_leveling/bin/leveling_sim
g++ -std=c++17 -O2 headlamp_leveling/src/pid_controller.cpp headlamp_leveling/tests/test_leveling.cpp -Iheadlamp_leveling/src -o headlamp_leveling/bin/test_leveling
echo "Build complete. Run ./headlamp_leveling/bin/leveling_sim and ./headlamp_leveling/bin/test_leveling"
