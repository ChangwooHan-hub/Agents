#pragma once
#include <iostream>

class CANInterface {
public:
    // 시뮬레이션용: 레벨링 명령을 로깅
    void sendLevelCommand(double angle) {
        std::cout << "[CAN] sendLevelCommand: " << angle << " deg\n";
    }
};
