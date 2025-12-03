# model.py: simple longitudinal vehicle model + PID controller

class Vehicle:
    def __init__(self, mass=1200.0, drag=0.2):
        self.speed_mps = 0.0  # m/s
        self.mass = mass
        self.drag = drag

    def step(self, throttle, dt):
        # throttle: 0..1 maps to thrust approximate
        thrust = throttle * 3000.0  # N (arbitrary scale)
        drag_force = self.drag * self.speed_mps * self.speed_mps
        acc = (thrust - drag_force) / self.mass
        self.speed_mps += acc * dt
        if self.speed_mps < 0:
            self.speed_mps = 0.0
        return self.speed_mps

    def speed_kph(self):
        return self.speed_mps * 3.6


class PID:
    def __init__(self, kp=0.02, ki=0.001, kd=0.001):
        self.kp = kp; self.ki = ki; self.kd = kd
        self.integral = 0.0
        self.prev_error = None

    def step(self, error, dt):
        self.integral += error * dt
        deriv = 0.0
        if self.prev_error is not None and dt > 0:
            deriv = (error - self.prev_error) / dt
        out = self.kp*error + self.ki*self.integral + self.kd*deriv
        self.prev_error = error
        # clamp to 0..1 (throttle)
        return max(0.0, min(1.0, out))
