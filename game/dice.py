"""The waterwheel as a die: the face under the pointer is the roll."""
import math
import random

import numpy as np

from sim.lorenz import DT, rk4_step

FACES = 6
ROLL_TIME = 24.0  # time units; rolls shorter than 20 were measurably biased
MIN_SPIN, MAX_SPIN = 5.0, 30.0
FRAMES = 480  # points sent to the browser for the animation
MAX_IDLE = 5.0  # most time units the wheel advances between rolls


def face_at(angle):
    """Face under the top pointer after the wheel has turned clockwise by angle."""
    index = int((-angle % (2 * math.pi)) / (2 * math.pi / FACES))
    return min(index, FACES - 1) + 1


def clean_spin(value):
    """Turn whatever the browser sent into a usable spin, or None."""
    if type(value) not in (int, float):
        return None
    if type(value) is float and not math.isfinite(value):
        return None
    size = min(MAX_SPIN, max(MIN_SPIN, abs(value)))
    return float(size if value >= 0 else -size)


class Die:
    def __init__(self, now, rng=None):
        rng = rng or random.SystemRandom()
        self.state = np.array([rng.uniform(-10, 10), rng.uniform(-10, 10),
                               rng.uniform(15, 40)])
        self.angle = rng.uniform(0, 2 * math.pi)
        self.last = now
        for _ in range(int(rng.uniform(5, 15) / DT)):
            self._step()

    def _step(self):
        self.state = rk4_step(self.state)
        self.angle += float(self.state[0]) * DT

    def roll(self, spin, now):
        """Spin the wheel. Return the face and the path to animate."""
        # The wheel keeps running between turns, so the start is never the same.
        for _ in range(int(min(MAX_IDLE, max(0.0, now - self.last)) / DT)):
            self._step()
        self.state[0] = spin
        steps = round(ROLL_TIME / DT)
        every = steps // FRAMES
        path = {"angle": [round(self.angle, 4)], "x": [round(float(self.state[0]), 3)],
                "z": [round(float(self.state[2]), 3)]}
        for i in range(1, steps + 1):
            self._step()
            if i % every == 0:
                path["angle"].append(round(self.angle, 4))
                path["x"].append(round(float(self.state[0]), 3))
                path["z"].append(round(float(self.state[2]), 3))
        self.last = now
        return face_at(path["angle"][-1]), path
