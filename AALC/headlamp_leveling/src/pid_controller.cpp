#include "pid_controller.h"
#include <algorithm>

PIDController::PIDController(double kp, double ki, double kd, double dt, double out_min, double out_max)
    : kp_(kp), ki_(ki), kd_(kd), dt_(dt), integ_(0.0), prev_err_(0.0), out_min_(out_min), out_max_(out_max) {}

double PIDController::update(double setpoint, double measurement) {
    double err = setpoint - measurement;
    integ_ += err * dt_;
    double deriv = (err - prev_err_) / dt_;
    double out = kp_ * err + ki_ * integ_ + kd_ * deriv;
    prev_err_ = err;
    if (out > out_max_) out = out_max_;
    if (out < out_min_) out = out_min_;
    return out;
}

void PIDController::reset() {
    integ_ = 0.0;
    prev_err_ = 0.0;
}
