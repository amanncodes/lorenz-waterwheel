"""State of one visitor's wheel."""
import math
import threading

import numpy as np

from sim.lorenz import DT, START, rk4_step

STEPS_PER_FRAME = 4
MAX_SPIN = 30.0


class Session:
    def __init__(self):
        self.lock = threading.Lock()
        self.alive = True
        self.paused = False
        self.reset()

    def reset(self):
        self.state = np.array(START)
        self.step_count = 0
        self.segment = 0

    def spin(self, value):
        """Replace x with a new spin. Return False if the value is not usable."""
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        try:
            if not math.isfinite(value):
                return False
        except OverflowError:  # integer too large for a float
            return False
        self.state[0] = max(-MAX_SPIN, min(MAX_SPIN, value))
        self.segment += 1
        return True

    def advance(self, steps=STEPS_PER_FRAME):
        """Step the wheel and return the new points as a message payload."""
        batch = {"t": [], "x": [], "y": [], "z": [], "segment": self.segment}
        for _ in range(steps):
            self.state = rk4_step(self.state)
            self.step_count += 1
            batch["t"].append(round(self.step_count * DT, 3))
            for name, value in zip("xyz", self.state):
                batch[name].append(round(float(value), 4))
        return batch

    def control(self, action):
        if action == "pause":
            self.paused = True
        elif action == "resume":
            self.paused = False
        elif action == "reset":
            self.reset()
