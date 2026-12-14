import random


class Machine:
    """A fake CNC machine. Call step() once a second to advance it."""

    def __init__(self, name, ideal_rpm=12000, cycle_s=20):
        self.name = name
        self.ideal_rpm = ideal_rpm
        self.cycle_s = cycle_s          # seconds to make one part
        self.temperature = 25.0         # deg C
        self.spindle_rpm = 0.0
        self.part_count = 0
        self.state = "RUNNING"          # RUNNING | FAULT
        self.alarm = ""                 # "" | OVER_TEMP | SPINDLE_JAM
        self.fault_mode = "none"        # none | overheat | jam | wear
        self._progress = 0.0
        self._wear = 0.0

    def step(self, dt=1.0):
        # 1. Spindle and part counting
        if self.fault_mode == "jam":
            self.state = "FAULT"
            self.spindle_rpm = 0.0
        else:
            self.state = "RUNNING"
            self.spindle_rpm = self.ideal_rpm + random.gauss(0, 150)
            self._progress += dt
            if self._progress >= self.cycle_s:
                self._progress = 0.0
                self.part_count += 1

        # 2. Temperature moves toward a target, with noise
        target = 25 + 40 * (self.spindle_rpm / self.ideal_rpm)   # about 65 C when running
        if self.fault_mode == "overheat":
            target = 110
        if self.fault_mode == "wear":
            self._wear += 0.05 * dt                               # slow drift: +3 C a minute
            target += self._wear
        else:
            self._wear = 0.0
        self.temperature += (target - self.temperature) * 0.1 + random.gauss(0, 0.3)

        # 3. Alarms
        if self.state == "FAULT":
            self.alarm = "SPINDLE_JAM"
        elif self.temperature > 90:
            self.alarm = "OVER_TEMP"
        else:
            self.alarm = ""