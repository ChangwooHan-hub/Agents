"""
Headless Simulation Script
==========================
Runs the AHLS simulation without a GUI to generate data for analysis.
"""
from visual_simulator import PIDController, AutoTuner
import math
import random
import csv

def run_sim(steps=200, dt=0.05, initial_pitch=3.0, road_type=1, noise_std=0.1, kp=0.5, ki=0.05, kd=0.01):
    """
    Executes the simulation loop and saves the result to a CSV file.
    Useful for batch testing or regression testing of the control logic.
    """
    pid = PIDController(kp, ki, kd, dt, -5.0, 5.0)
    tuner = AutoTuner(lambda a,b,c: None)

    true_pitch = initial_pitch
    sensor_pitch = 0.0
    actuator_level = 50.0
    target_level = 50.0

    rows = []
    for i in range(steps):
        t = i * dt
        if road_type == 1:
            true_pitch = 1.0 * math.sin(0.5 * t)
        elif road_type == 2:
            true_pitch = 0.5 * math.sin(2.0 * t) + 0.2 * math.sin(10.0 * t)
        elif road_type == 3:
            true_pitch = 4.0 * math.sin(0.2 * t)

        noise = random.gauss(0.0, noise_std)
        sensor_pitch = true_pitch + noise
        target_raw = 50.0 - (sensor_pitch * 10.0)
        target_level = max(0.0, min(100.0, target_raw))

        control = pid.update(target_level, actuator_level)
        actuator_level += control
        actuator_level = max(0.0, min(100.0, actuator_level))

        rows.append((i, t, true_pitch, sensor_pitch, target_level, actuator_level, control))
        print(f"Loop {i}: t={t:.2f} pitch={true_pitch:.3f} sensor={sensor_pitch:.3f} target={target_level:.2f} act={actuator_level:.3f} ctrl={control:.3f}")

    # save CSV
    out = '/tmp/visual_sim_output.csv'
    with open(out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['step','time','true_pitch','sensor_pitch','target_level','actuator_level','control'])
        w.writerows(rows)
    print(f"Saved CSV to {out}")

if __name__ == '__main__':
    run_sim()
