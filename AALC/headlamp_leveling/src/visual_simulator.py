"""
Auto Headlamp Leveling System (AHLS) Visual Simulator
=====================================================

[System Specification]
1. Purpose:
   - Simulate the automatic adjustment of vehicle headlamp angle based on chassis pitch.
   - Visualize the control system response to road disturbances.

2. Components:
   A. PID Controller:
      - Feedback control loop to minimize the difference between target and actual headlamp angle.
      - Features: Anti-windup for integral term to prevent saturation issues.
   
   B. Auto Tuner:
      - Implements Relay Feedback Test (Bang-Bang control) to identify system characteristics.
      - Uses Ziegler-Nichols method to calculate optimal PID gains (Kp, Ki, Kd).
   
   C. Suspension Model:
      - 1-DOF Spring-Damper model.
      - Converts road profile inputs into chassis pitch dynamics.
      - Equation: m*a = k*(road - chassis) - c*velocity

   D. GUI (Tkinter):
      - Real-time visualization of car pitch and headlamp beam.
      - Interactive controls for road type, noise, and PID parameters.
      - Data plotting for analysis.

3. Inputs:
   - Road Profiles: Paved (low freq), Unpaved (mixed), Mountain (high amplitude).
   - Sensor Noise: Gaussian noise added to pitch measurements.
"""
import tkinter as tk
from tkinter import ttk
import math
import random
from collections import deque

# ==========================================
# 1. Algorithm Section
# ==========================================
class PIDController:
    """
    Standard PID Controller with Anti-Windup logic.
    Calculates control output based on error (SetPoint - Measurement).
    """
    def __init__(self, kp=0.5, ki=0.0, kd=0.0, dt=0.05, out_min=-10.0, out_max=10.0):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.dt = dt
        self.out_min = out_min
        self.out_max = out_max
        self.integ = 0.0
        self.prev_err = 0.0

    def update(self, setpoint, measurement):
        err = setpoint - measurement
        deriv = (err - self.prev_err) / self.dt
        
        # Tentative integral calculation
        tentative_integ = self.integ + err * self.dt
        
        # Calculate output with tentative integral
        out = self.kp * err + self.ki * tentative_integ + self.kd * deriv
        self.prev_err = err
        
        if out > self.out_max:
            out = self.out_max
            # Anti-windup: Only update integral if error is negative (helping to desaturate)
            if err < 0: self.integ = tentative_integ
        elif out < self.out_min:
            out = self.out_min
            # Anti-windup: Only update integral if error is positive
            if err > 0: self.integ = tentative_integ
        else:
            self.integ = tentative_integ
            
        return out

    def reset(self):
        self.integ = 0.0
        self.prev_err = 0.0
        
    def set_tunings(self, kp, ki, kd):
        self.kp = kp
        self.ki = ki
        self.kd = kd

class AutoTuner:
    """
    Auto-Tuning Module using Relay Feedback Test (Ziegler-Nichols method).
    
    1. Forces the system into oscillation using a relay (Bang-Bang control).
    2. Measures the Ultimate Period (Tu) and Ultimate Gain (Ku).
    3. Calculates PID parameters based on Z-N heuristic rules.
    """
    def __init__(self, apply_callback):
        self.apply_callback = apply_callback
        self.active = False
        self.relay_amp = 20.0 # Relay amplitude (+/- 20%)
        self.peak_high = -float('inf')
        self.peak_low = float('inf')
        self.last_cross_time = 0
        self.periods = []
        self.last_state = 0
        self.cycle_count = 0

    def start(self, time_now):
        self.active = True
        self.peak_high = -float('inf')
        self.peak_low = float('inf')
        self.last_cross_time = time_now
        self.periods = []
        self.last_state = 0
        self.cycle_count = 0
        print("[AutoTune] Started Relay Tuning...")

    def update(self, error, time_now):
        if not self.active: return 0.0
        
        # Relay Control (Bang-Bang)
        if error >= 0:
            output = self.relay_amp
            state = 1
        else:
            output = -self.relay_amp
            state = -1
            
        # Detect Zero Crossing (Oscillation Period Measurement)
        if self.last_state != 0 and state != self.last_state:
            if self.last_cross_time > 0:
                half_period = time_now - self.last_cross_time
                self.periods.append(half_period * 2.0) # Full period estimate
            
            self.last_cross_time = time_now
            self.cycle_count += 1
            
            # Stop after 4 full cycles (8 crossings) for stability
            if self.cycle_count >= 8:
                self.finish()
                return 0.0
                
        self.last_state = state
        
        # Track Amplitude of Error
        if error > self.peak_high: self.peak_high = error
        if error < self.peak_low: self.peak_low = error
        
        return output

    def finish(self):
        self.active = False
        if not self.periods: return
        
        # Average Period (Tu) - ignore first few transient cycles
        valid_periods = self.periods[2:] if len(self.periods) > 2 else self.periods
        Tu = sum(valid_periods) / len(valid_periods)
        
        # Amplitude (a)
        a = (self.peak_high - self.peak_low) / 2.0
        d = self.relay_amp
        
        if a < 0.001:
            print("[AutoTune] Failed: Amplitude too small.")
            return
            
        # Ultimate Gain Ku = 4d / (pi * a)
        Ku = (4.0 * d) / (math.pi * a)
        
        print(f"[AutoTune] Result: Ku={Ku:.3f}, Tu={Tu:.3f}s (Amp={a:.3f})")
        
        # Ziegler-Nichols Rules (Classic PID)
        # Kp = 0.6 * Ku
        # Ki = 2 * Kp / Tu
        # Kd = Kp * Tu / 8
        Kp = 0.6 * Ku
        Ki = (1.2 * Ku) / Tu
        Kd = 0.075 * Ku * Tu
        
        self.apply_callback(Kp, Ki, Kd)

class SuspensionModel:
    """
    Simple Spring-Damper Suspension Model (1-DOF Pitch).
    Simulates how the chassis pitch responds to road profile inputs.
    
    Physics: m * x'' + c * x' + k * x = F_road
    """
    def __init__(self, k=20.0, c=3.0, m=1.0):
        self.k = k      # Stiffness (Spring Constant)
        self.c = c      # Damping Coefficient
        self.m = m      # Mass (Inertia)
        self.position = 0.0
        self.velocity = 0.0

    def update(self, target_position, dt):
        # Dynamics: m*a = k*(target - pos) - c*vel
        acceleration = (self.k * (target_position - self.position) - self.c * self.velocity) / self.m
        self.velocity += acceleration * dt
        self.position += self.velocity * dt
        return self.position

    def reset(self):
        self.position = 0.0
        self.velocity = 0.0

# ==========================================
# 2. Visual Simulator GUI
# ==========================================
class HeadlampSimulatorGUI:
    """
    Main GUI Application class using Tkinter.
    Handles the simulation loop, user inputs, and rendering.
    """
    def __init__(self, root):
        self.root = root
        self.root.title("Headlamp Leveling Visual Simulator + Auto Tune")
        self.root.geometry("1100x700")
        
        self.dt = 0.05
        self.time_step = 0
        self.running = False
        self.road_type = tk.IntVar(value=1)
        self.noise_stddev = 0.1
        
        self.true_pitch = 0.0
        self.sensor_pitch = 0.0
        self.actuator_level = 50.0
        self.target_level = 50.0
        
        self.pid = PIDController(0.5, 0.05, 0.01, self.dt, -5.0, 5.0)
        self.tuner = AutoTuner(self.apply_tuning_results)
        self.suspension = SuspensionModel(k=20.0, c=3.0, m=1.0)
        
        self.maxlen = 200
        self.history_pitch = deque([0.0]*self.maxlen, maxlen=self.maxlen)
        self.history_actuator = deque([50.0]*self.maxlen, maxlen=self.maxlen)
        self.history_road = deque([0.0]*self.maxlen, maxlen=self.maxlen)
        
        self._create_widgets()
        self._start_simulation()

    def _create_widgets(self):
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        control_frame = ttk.LabelFrame(main_frame, text="Controls & Settings", width=300)
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=5, pady=5)
        
        ttk.Label(control_frame, text="[Input] Road Environment:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=(10, 5))
        ttk.Radiobutton(control_frame, text="1. Paved Road", variable=self.road_type, value=1).pack(anchor=tk.W)
        ttk.Radiobutton(control_frame, text="2. Unpaved Road", variable=self.road_type, value=2).pack(anchor=tk.W)
        ttk.Radiobutton(control_frame, text="3. Mountain Road", variable=self.road_type, value=3).pack(anchor=tk.W)
        
        ttk.Separator(control_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=15)
        
        ttk.Label(control_frame, text="[Noise] Sensor Noise Level:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.noise_scale = ttk.Scale(control_frame, from_=0.0, to=1.0, orient=tk.HORIZONTAL, command=self._update_params)
        self.noise_scale.set(0.1)
        self.noise_scale.pack(fill=tk.X, pady=5)
        self.lbl_noise = ttk.Label(control_frame, text="StdDev: 0.10 deg")
        self.lbl_noise.pack(anchor=tk.E)
        
        ttk.Separator(control_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=15)
        
        ttk.Label(control_frame, text="[Output] PID Parameters:", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        
        ttk.Label(control_frame, text="Kp:").pack(anchor=tk.W)
        self.kp_scale = ttk.Scale(control_frame, from_=0.0, to=5.0, orient=tk.HORIZONTAL, command=self._update_params)
        self.kp_scale.set(0.5)
        self.kp_scale.pack(fill=tk.X)
        self.lbl_kp = ttk.Label(control_frame, text="0.50")
        self.lbl_kp.pack(anchor=tk.E)
        
        ttk.Label(control_frame, text="Ki:").pack(anchor=tk.W)
        self.ki_scale = ttk.Scale(control_frame, from_=0.0, to=2.0, orient=tk.HORIZONTAL, command=self._update_params)
        self.ki_scale.set(0.05)
        self.ki_scale.pack(fill=tk.X)
        self.lbl_ki = ttk.Label(control_frame, text="0.05")
        self.lbl_ki.pack(anchor=tk.E)
        
        ttk.Label(control_frame, text="Kd:").pack(anchor=tk.W)
        self.kd_scale = ttk.Scale(control_frame, from_=0.0, to=1.0, orient=tk.HORIZONTAL, command=self._update_params)
        self.kd_scale.set(0.01)
        self.kd_scale.pack(fill=tk.X)
        self.lbl_kd = ttk.Label(control_frame, text="0.01")
        self.lbl_kd.pack(anchor=tk.E)

        ttk.Separator(control_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=15)
        
        # Auto Tune Button
        self.btn_tune = ttk.Button(control_frame, text="Auto Tune (Ziegler-Nichols)", command=self.start_auto_tune)
        self.btn_tune.pack(fill=tk.X, pady=10)
        self.lbl_tune_status = ttk.Label(control_frame, text="Status: Ready", foreground="blue")
        self.lbl_tune_status.pack(anchor=tk.W)

        ttk.Separator(control_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=15)
        
        ttk.Label(control_frame, text="[Graph] Y-Axis Range (+/- deg):", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.scale_graph = ttk.Scale(control_frame, from_=1.0, to=20.0, orient=tk.HORIZONTAL, command=self._update_graph_scale)
        self.scale_graph.set(6.0)
        self.scale_graph.pack(fill=tk.X, pady=5)
        self.lbl_graph_scale = ttk.Label(control_frame, text="Range: +/- 6.0 deg")
        self.lbl_graph_scale.pack(anchor=tk.E)

        ttk.Separator(control_frame, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=15)
        
        self.btn_reset = ttk.Button(control_frame, text="Reset Simulation", command=self.reset_simulation)
        self.btn_reset.pack(fill=tk.X, pady=5)

        viz_frame = ttk.Frame(main_frame)
        viz_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.canvas = tk.Canvas(viz_frame, bg="white", height=350, bd=2, relief="sunken")
        self.canvas.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.graph_canvas = tk.Canvas(viz_frame, bg="#f0f0f0", height=200, bd=2, relief="sunken")
        self.graph_canvas.pack(fill=tk.BOTH, expand=True, pady=5)

    def _update_params(self, event=None):
        self.noise_stddev = self.noise_scale.get()
        self.lbl_noise.config(text=f"StdDev: {self.noise_stddev:.2f} deg")
        
        kp = self.kp_scale.get()
        ki = self.ki_scale.get()
        kd = self.kd_scale.get()
        self.pid.set_tunings(kp, ki, kd)
        
        self.lbl_kp.config(text=f"{kp:.2f}")
        self.lbl_ki.config(text=f"{ki:.2f}")
        self.lbl_kd.config(text=f"{kd:.2f}")

    def _update_graph_scale(self, val):
        v = float(val)
        self.lbl_graph_scale.config(text=f"Range: +/- {v:.1f} deg")
        self._draw_graph()

    def start_auto_tune(self):
        if not self.tuner.active:
            self.tuner.start(self.time_step * self.dt)
            self.lbl_tune_status.config(text="Status: Tuning... (Wait)", foreground="red")

    def apply_tuning_results(self, kp, ki, kd):
        self.kp_scale.set(kp)
        self.ki_scale.set(ki)
        self.kd_scale.set(kd)
        self._update_params()
        self.lbl_tune_status.config(text="Status: Tuned!", foreground="green")
        print(f"Applied PID: Kp={kp:.3f}, Ki={ki:.3f}, Kd={kd:.3f}")

    def reset_simulation(self):
        self.pid.reset()
        self.tuner.active = False
        self.suspension.reset()
        self.lbl_tune_status.config(text="Status: Ready", foreground="blue")
        
        self.actuator_level = 50.0
        self.time_step = 0
        
        self.history_pitch = deque([0.0]*self.maxlen, maxlen=self.maxlen)
        self.history_actuator = deque([50.0]*self.maxlen, maxlen=self.maxlen)
        self.history_road = deque([0.0]*self.maxlen, maxlen=self.maxlen)
        
        self._draw_scene()
        self._draw_graph()

    def _start_simulation(self):
        self.running = True
        self._loop()

    def _loop(self):
        if not self.running: return
        
        t = self.time_step * self.dt
        rtype = self.road_type.get()
        
        road_pitch = 0.0
        if rtype == 1: road_pitch = 1.0 * math.sin(0.5 * t)
        elif rtype == 2: road_pitch = 0.5 * math.sin(2.0 * t) + 0.2 * math.sin(10.0 * t)
        elif rtype == 3: road_pitch = 4.0 * math.sin(0.2 * t)
        
        # Apply Suspension Dynamics (Road -> Chassis)
        self.true_pitch = self.suspension.update(road_pitch, self.dt)
        
        noise = random.gauss(0.0, self.noise_stddev)
        self.sensor_pitch = self.true_pitch + noise
        
        target_raw = 50.0 - (self.sensor_pitch * 10.0)
        self.target_level = max(0.0, min(100.0, target_raw))
        
        # Auto Tune Override
        if self.tuner.active:
            error = self.target_level - self.actuator_level
            control = self.tuner.update(error, t)
        else:
            control = self.pid.update(self.target_level, self.actuator_level)
            
        self.actuator_level += control
        self.actuator_level = max(0.0, min(100.0, self.actuator_level))
        
        self.history_pitch.append(self.true_pitch)
        self.history_actuator.append(self.actuator_level)
        self.history_road.append(road_pitch)
        
        self._draw_scene()
        self._draw_graph()
        
        self.time_step += 1
        self.root.after(int(self.dt * 1000), self._loop)

    def _draw_scene(self):
        c = self.canvas
        c.delete("all")
        w = c.winfo_width()
        h = c.winfo_height()
        if w < 10 or h < 10: return

        cx, cy = w/2, h/2
        
        # Car Pitch (Nose Up = Positive Angle)
        angle_rad = math.radians(self.true_pitch)
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)
        
        cw, ch = 240, 70
        corners = [(-cw/2, -ch/2), (cw/2, -ch/2), (cw/2, ch/2), (-cw/2, ch/2)]
        
        poly_points = []
        for x, y in corners:
            rx = x * cos_a - y * sin_a
            ry = x * sin_a + y * cos_a
            poly_points.append(cx + rx)
            poly_points.append(cy - ry)
            
        # Headlamp Beam
        beam_rel_deg = (self.actuator_level - 50.0) / 10.0
        total_beam_angle = self.true_pitch + beam_rel_deg
        
        beam_len = 400
        beam_rad = math.radians(total_beam_angle)
        
        hx, hy = cw/2, -10
        rhx = hx * cos_a - hy * sin_a
        rhy = hx * sin_a + hy * cos_a
        hl_screen_x = cx + rhx
        hl_screen_y = cy - rhy
        
        spread = 0.25
        bx1 = hl_screen_x + beam_len * math.cos(beam_rad - spread)
        by1 = hl_screen_y - beam_len * math.sin(beam_rad - spread)
        bx2 = hl_screen_x + beam_len * math.cos(beam_rad + spread)
        by2 = hl_screen_y - beam_len * math.sin(beam_rad + spread)
        
        # Draw Beam (Behind Car)
        c.create_polygon(hl_screen_x, hl_screen_y, bx1, by1, bx2, by2, fill="yellow", stipple="gray50", outline="")
        
        # Draw Car Body
        c.create_polygon(poly_points, fill="#4A90E2", outline="black", width=2)

        # Draw Wheels
        for wx_offset in [-cw/2 + 40, cw/2 - 40]:
            wy_offset = ch/2 + 15
            rx = wx_offset * cos_a - wy_offset * sin_a
            ry = wx_offset * sin_a + wy_offset * cos_a
            wcx, wcy = cx + rx, cy - ry
            c.create_oval(wcx-20, wcy-20, wcx+20, wcy+20, fill="#333", outline="black")
        
        # Info Text
        info_text = f"Pitch: {self.true_pitch:.2f}° | Actuator: {self.actuator_level:.1f}%"
        c.create_text(10, 10, anchor=tk.NW, text=info_text, font=("Consolas", 10))

    def _draw_graph(self):
        c = self.graph_canvas
        c.delete("all")
        w = c.winfo_width()
        h = c.winfo_height()
        if w < 10 or h < 10: return
        
        cy = h / 2
        rng = self.scale_graph.get()
        scale_y = h / (rng * 2.0)
        dx = w / self.maxlen
        
        points_pitch = []
        points_act = []
        points_total = []
        points_road = []
        
        for i, (r, p, a) in enumerate(zip(self.history_road, self.history_pitch, self.history_actuator)):
            x = i * dx
            y_p = cy - (p * scale_y)
            y_r = cy - (r * scale_y)
            
            a_deg = (a - 50.0) / 10.0
            y_a = cy - (a_deg * scale_y)
            
            # Total Result (Should be near 0)
            total = p + a_deg
            y_t = cy - (total * scale_y)
            
            points_pitch.extend([x, y_p])
            points_act.extend([x, y_a])
            points_total.extend([x, y_t])
            points_road.extend([x, y_r])
            
        if len(points_pitch) > 2:
            c.create_line(0, cy, w, cy, fill="gray", dash=(2,2))
            c.create_line(points_road, fill="orange", width=1, dash=(4,2), tag="road")
            c.create_line(points_pitch, fill="blue", width=2, tag="pitch")
            c.create_line(points_act, fill="red", width=2, tag="actuator")
            c.create_line(points_total, fill="green", width=2, tag="total")
            
            # Legend
            c.create_text(10, h-15, anchor=tk.W, text="Orange: Road | Blue: Chassis | Red: Actuator | Green: Result", fill="black", font=("Arial", 9))

if __name__ == "__main__":
    root = tk.Tk()
    app = HeadlampSimulatorGUI(root)
    root.mainloop()