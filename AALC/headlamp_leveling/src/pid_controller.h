#pragma once
class PIDController {
public:
    PIDController(double kp=0.5, double ki=0.0, double kd=0.0, double dt=0.05, double out_min=-10.0, double out_max=10.0);
    double update(double setpoint, double measurement);
    void reset();
private:
    double kp_, ki_, kd_, dt_;
    double integ_, prev_err_;
    double out_min_, out_max_;
};
