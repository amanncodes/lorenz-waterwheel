"""State of one visitor's wheel."""
import math
import threading
from collections import deque

import numpy as np

from sim.lorenz import DT, START, rk4_step

STEPS_PER_FRAME = 4
MAX_SPIN = 30.0
SAMPLE_EVERY = 4  # one network sample every 4 simulator steps
WARMUP_STATES = 199 * SAMPLE_EVERY + 1  # covers 200 network samples


class Session:
    def __init__(self):
        self.lock = threading.Lock()
        self.alive = True
        self.paused = False
        self.generation = 0
        self.noise = 0  # which pair of models to use; survives a reset
        self.reset()

    def reset(self):
        self.state = np.array(START)
        self.step_count = 0
        self.segment = 0
        self.restart_warmup()

    def restart_warmup(self):
        """Forget the history, so no forecast or fit ever spans a spin."""
        self.history = deque([self.state.copy()], maxlen=WARMUP_STATES)
        self.generation += 1  # any forecast still being computed is now stale
        self.forecast_due = True

    def request_forecast(self):
        self.forecast_due = True

    def set_noise(self, level):
        self.noise = level
        self.generation += 1
        self.forecast_due = True

    def take_forecast_job(self):
        """Return (state, warm-up samples, time, generation, noise) once, when ready."""
        if not self.forecast_due or len(self.history) < WARMUP_STATES:
            return None
        self.forecast_due = False
        samples = np.array(self.history)[::SAMPLE_EVERY]
        return self.state.copy(), samples, self.step_count * DT, self.generation, self.noise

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
        self.restart_warmup()
        return True

    def advance(self, steps=STEPS_PER_FRAME):
        """Step the wheel and return the new points as a message payload."""
        batch = {"t": [], "x": [], "y": [], "z": [], "segment": self.segment}
        for _ in range(steps):
            self.state = rk4_step(self.state)
            self.step_count += 1
            self.history.append(self.state.copy())
            batch["t"].append(round(self.step_count * DT, 3))
            for name, value in zip("xyz", self.state):
                batch[name].append(round(float(value), 4))
        batch["warmup"] = round(len(self.history) / WARMUP_STATES, 3)
        return batch

    def control(self, action):
        if action == "pause":
            self.paused = True
        elif action == "resume":
            self.paused = False
        elif action == "reset":
            self.reset()
