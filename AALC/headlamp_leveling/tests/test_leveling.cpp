#include <iostream>
#include <cmath>
#include "../src/pid_controller.h"

int main() {
    PIDController pid(0.8, 0.01, 0.005, 0.1, -10.0, 10.0);
    double target = 0.0;
    double pitch = 5.0; // initial
    for (int i=0;i<100;i++) {
        double control = pid.update(target, pitch);
        double commanded = pitch + control;
        // simple plant: actuator moves 30% towards commanded each step
        pitch = pitch + (commanded - pitch) * 0.3;
    }
    std::cout << "Final pitch: "<< pitch <<" deg\n";
    if (std::abs(pitch - target) < 0.2) {
        std::cout << "PASS\n";
        return 0;
    } else {
        std::cout << "FAIL\n";
        return 2;
    }
}
