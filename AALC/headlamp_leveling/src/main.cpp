#include <iostream>
#include <thread>
#include <chrono>
#include <atomic>
#include "pid_controller.h"
#include "can_interface.h"

struct SensorData {
    double pitch; // degrees
    double roll;
};

class SensorReader {
public:
    SensorData read() {
        SensorData d{simulated_pitch, 0.0};
        return d;
    }
    void setSimulatedPitch(double p) { simulated_pitch = p; }
private:
    double simulated_pitch = 0.0;
};

class ActuatorDriver {
public:
    void commandAngle(double angle) {
        last_command = angle;
        std::cout << "Actuator command: " << angle << " deg\n";
    }
    double last() const { return last_command; }
private:
    double last_command = 0.0;
};

int main() {
    SensorReader sensor;
    ActuatorDriver actuator;
    PIDController pid(0.8, 0.02, 0.01, 0.1, -10.0, 10.0);
    CANInterface can;

    double target_pitch = 0.0; // 목표 레벨
    sensor.setSimulatedPitch(3.0); // 초기 기울기

    for (int i=0; i<50; ++i) {
        SensorData s = sensor.read();
        double control = pid.update(target_pitch, s.pitch);
        // control 출력은 보정량(각도 보정)으로 사용
        double commanded_angle = s.pitch + control;
        if (commanded_angle > 10.0) commanded_angle = 10.0;
        if (commanded_angle < -10.0) commanded_angle = -10.0;
        actuator.commandAngle(commanded_angle);
        can.sendLevelCommand(commanded_angle);

        std::cout << "Loop "<< i <<": pitch="<< s.pitch <<" control="<< control <<" commanded="<< commanded_angle <<"\n";
        std::this_thread::sleep_for(std::chrono::milliseconds(100));
        // 시뮬레이션: actuator가 천천히 보정한다고 가정
        double p = s.pitch + (commanded_angle - s.pitch) * 0.25;
        sensor.setSimulatedPitch(p);
    }

    std::cout << "Simulation finished. Last actuator: "<< actuator.last() <<" deg\n";
    return 0;
}
