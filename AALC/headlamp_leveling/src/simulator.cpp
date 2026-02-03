#include <iostream>
#include <algorithm>
#include <limits>
#include <cmath>
#include <string>
#include <random>
#include <fstream>
#include <sstream>
#include <chrono>
#include <ctime>
#include <iomanip>
#include "pid_controller.h"

/**
 * @brief 헤드램프 레벨링 시스템 시뮬레이터 (Headlamp Leveling System Simulator)
 * 
 * 이 프로그램은 윈도우 콘솔 환경에서 차량의 피치 각도와 속도를 입력받아
 * 헤드램프 액추에이터의 제어 값을 계산하는 과정을 시뮬레이션합니다.
 */
class HeadlampLevelingSimulator {
public:
    HeadlampLevelingSimulator() 
        : distribution(0.0, 0.1), 
          currentKp(0.5), currentKi(0.05), currentKd(0.01), noiseStdDev(0.1),
          pid(currentKp, currentKi, currentKd, 0.05, -5.0, 5.0), currentActuatorLevel(50.0) {
        std::random_device rd;
        generator.seed(rd());

        logFile.open("simulation_log.txt", std::ios::app);
        if (logFile.is_open()) {
            logFile << "\n=== New Simulation Session [" << getCurrentTime() << "] ===\n";
        }
    }

    ~HeadlampLevelingSimulator() {
        if (logFile.is_open()) {
            logFile.close();
        }
    }

    void run() {
        std::cout << "========================================================" << std::endl;
        std::cout << "      Headlamp Leveling System Simulator (Windows)      " << std::endl;
        std::cout << "========================================================" << std::endl;

        while (true) {
            std::cout << "\n[MAIN MENU]" << std::endl;
            std::cout << "1. 수동 입력 테스트 (Manual Step Input)" << std::endl;
            std::cout << "2. 도로 주행 시뮬레이션 (Road Environment)" << std::endl;
            std::cout << "3. 환경 및 제어 설정 (Settings: Noise, PID)" << std::endl;
            std::cout << "Q. 종료 (Quit)" << std::endl;
            std::cout << "선택 >> ";

            char choice;
            std::cin >> choice;

            if (choice == 'q' || choice == 'Q') break;
            else if (choice == '1') runManualMode();
            else if (choice == '2') runRoadSimulationMenu();
            else if (choice == '3') configureSettings();
            else {
                std::cin.clear();
                std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
            }
        }

        std::cout << "\n시뮬레이터를 종료합니다." << std::endl;
    }

private:
    std::mt19937 generator;
    std::normal_distribution<double> distribution;
    
    double currentKp, currentKi, currentKd, noiseStdDev;
    PIDController pid;
    double currentActuatorLevel;
    std::ofstream logFile;

    std::string getCurrentTime() {
        auto now = std::chrono::system_clock::now();
        std::time_t now_time = std::chrono::system_clock::to_time_t(now);
        std::tm* local_tm = std::localtime(&now_time);
        std::stringstream ss;
        if (local_tm) ss << std::put_time(local_tm, "%Y-%m-%d %H:%M:%S");
        return ss.str();
    }

    void log(const std::string& message) {
        std::cout << message;
        if (logFile.is_open()) {
            logFile << message;
        }
    }

    void configureSettings() {
        double val;
        std::cout << "\n=== 환경 및 제어 설정 (Settings) ===" << std::endl;
        std::cout << "현재 설정:" << std::endl;
        std::cout << "  Noise StdDev: " << noiseStdDev << " deg" << std::endl;
        std::cout << "  PID: Kp=" << currentKp << ", Ki=" << currentKi << ", Kd=" << currentKd << std::endl;
        
        std::cout << "\n변경할 항목을 선택하세요:" << std::endl;
        std::cout << "1. 센서 노이즈 레벨 (Noise Level)" << std::endl;
        std::cout << "2. PID 파라미터 (PID Tuning)" << std::endl;
        std::cout << "0. 뒤로 가기" << std::endl;
        std::cout << "선택 >> ";

        char subChoice;
        std::cin >> subChoice;

        if (subChoice == '1') {
            std::cout << "새 노이즈 표준편차 (현재 " << noiseStdDev << "): ";
            if (std::cin >> val) {
                noiseStdDev = val;
                distribution = std::normal_distribution<double>(0.0, noiseStdDev);
                std::cout << "노이즈 설정이 업데이트되었습니다." << std::endl;
            }
        } else if (subChoice == '2') {
            std::cout << "New Kp: "; if (std::cin >> val) currentKp = val;
            std::cout << "New Ki: "; if (std::cin >> val) currentKi = val;
            std::cout << "New Kd: "; if (std::cin >> val) currentKd = val;
            
            pid = PIDController(currentKp, currentKi, currentKd, 0.05, -5.0, 5.0);
            pid.reset();
            std::cout << "PID 파라미터가 업데이트되었습니다." << std::endl;
        }
        
        // 입력 버퍼 비우기
        std::cin.clear();
        std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\n');
    }

    void runManualMode() {
        double pitchAngle = 0.0;
        double vehicleSpeed = 0.0;

        std::cout << "\n[MANUAL] 차량 피치 각도 (deg, -5.0 ~ 5.0): ";
        if (!(std::cin >> pitchAngle)) return;

        std::cout << "[MANUAL] 차량 속도 (km/h): ";
        if (!(std::cin >> vehicleSpeed)) vehicleSpeed = 0.0;

        processLogic(pitchAngle, vehicleSpeed);
    }

    void runRoadSimulationMenu() {
        std::cout << "\n[ROAD SIMULATION] 도로 환경 선택:" << std::endl;
        std::cout << "1. 포장 도로 (Paved Road) - 완만한 변화, 적은 노이즈" << std::endl;
        std::cout << "2. 비포장 도로 (Unpaved Road) - 불규칙한 변화, 중간 노이즈" << std::endl;
        std::cout << "3. 산악 도로 (Mountain Road) - 급격한 경사 변화" << std::endl;
        std::cout << "선택 >> ";
        
        char c;
        std::cin >> c;
        if (c == '1') simulateRoad(1);
        else if (c == '2') simulateRoad(2);
        else if (c == '3') simulateRoad(3);
    }

    void simulateRoad(int type) {
        std::cout << "\n>>> 시뮬레이션 시작 (10초간 주행) <<<" << std::endl;
        log("\n[SIM] Road Simulation Started (Type: " + std::to_string(type) + ")\n");
        
        double t = 0.0;
        double dt = 0.05; // 50ms
        
        for (int step = 0; step <= 200; ++step) { // 10 seconds
            t = step * dt;
            double truePitch = 0.0;

            // 도로 환경별 피치 생성 로직
            if (type == 1) { // Paved: 완만한 사인파
                truePitch = 1.0 * std::sin(0.5 * t); 
            } else if (type == 2) { // Unpaved: 빠른 진동 + 불규칙성
                truePitch = 0.5 * std::sin(2.0 * t) + 0.2 * std::sin(10.0 * t);
            } else if (type == 3) { // Mountain: 큰 진폭의 사인파
                truePitch = 4.0 * std::sin(0.2 * t);
            }

            // 센서 노이즈 적용
            double noise = distribution(generator);
            double sensorPitch = truePitch + noise;

            // 제어 로직 수행 (단일 스텝)
            double targetActuatorLevel = std::clamp(50.0 - (sensorPitch * 10.0), 0.0, 100.0);
            double control = pid.update(targetActuatorLevel, currentActuatorLevel);
            currentActuatorLevel = std::clamp(currentActuatorLevel + control, 0.0, 100.0);

            // 로그 출력 (0.5초마다 요약 출력)
            if (step % 10 == 0) {
                std::stringstream ss;
                ss << "[t=" << std::fixed << std::setprecision(2) << t << "s] "
                   << "Pitch: " << truePitch << " -> Sens: " << sensorPitch 
                   << " | Actuator: " << currentActuatorLevel << "%" << std::endl;
                log(ss.str());
            }
        }
        std::cout << ">>> 시뮬레이션 종료 <<<\n" << std::endl;
    }

    void processLogic(double pitch, double speed) {
        // 센서 노이즈 시뮬레이션 (평균 0, 표준편차 0.1도)
        double noise = distribution(generator);
        double sensorPitch = pitch + noise;

        // [로직 명세]
        // 1. 피치 각도 양수(+) -> 차량 앞이 들림 -> 헤드램프를 낮춰야 함 (Actuator Level 감소)
        // 2. 피치 각도 음수(-) -> 차량 앞이 숙여짐 -> 헤드램프를 높여야 함 (Actuator Level 증가)
        // 3. 범위: +/- 5도는 액추에이터 0~100% 범위에 매핑 (0도 = 50%)
        
        // 계산: 1도당 10% 보정
        // 예: +5도 -> 50 - 50 = 0% (최대 하향)
        // 예: -5도 -> 50 - (-50) = 100% (최대 상향)
        double targetActuatorLevel = 50.0 - (sensorPitch * 10.0);
        
        // 목표값 범위 제한
        targetActuatorLevel = std::clamp(targetActuatorLevel, 0.0, 100.0);

        std::stringstream ss;
        ss << "--------------------------------------------------------" << std::endl;
        ss << " [TIME]  " << getCurrentTime() << std::endl;
        ss << " [STATE] True Pitch: " << pitch << " deg | Speed: " << speed << " km/h" << std::endl;
        ss << " [SENS]  Sensor Pitch: " << sensorPitch << " deg (Noise: " << noise << ")" << std::endl;
        ss << " [CALC]  Target Level: " << targetActuatorLevel << "%" << std::endl;
        ss << " [CTRL]  PID 제어 시작 (현재: " << currentActuatorLevel << "%)" << std::endl;
        log(ss.str());

        // PID 제어 루프 시뮬레이션 (최대 50 step, 0.05s 주기 = 2.5초)
        for (int i = 0; i < 50; ++i) {
            double control = pid.update(targetActuatorLevel, currentActuatorLevel);
            currentActuatorLevel += control;
            currentActuatorLevel = std::clamp(currentActuatorLevel, 0.0, 100.0);

            if (i % 5 == 0 || std::abs(targetActuatorLevel - currentActuatorLevel) < 0.1) {
                std::stringstream loopSs;
                loopSs << "   [t=" << (i * 0.05) << "s] Level: " << currentActuatorLevel 
                       << "% (Cmd: " << control << ")" << std::endl;
                log(loopSs.str());
            }

            if (std::abs(targetActuatorLevel - currentActuatorLevel) < 0.1) {
                std::stringstream doneSs;
                doneSs << "   [DONE] 목표 도달 완료." << std::endl;
                log(doneSs.str());
                break;
            }
        }
        log("--------------------------------------------------------\n");
    }
};

int main() {
    HeadlampLevelingSimulator sim;
    sim.run();
    return 0;
}