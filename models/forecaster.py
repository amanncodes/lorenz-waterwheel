"""Load the saved models and forecast from the wheel's current state."""
import json
from pathlib import Path

import numpy as np

from models import compare, sindy
from models.esn import ESN, ESN_DT
from sim.lorenz import DT, simulate

HORIZON = 30.0  # time units to forecast
NOISE_LEVELS = (0, 1, 5, 10)  # percent of each variable's standard deviation
EVERY = round(ESN_DT / DT)


def _columns(states):
    """JSON-safe x, y, z lists. A blown-up forecast becomes gaps, not NaN."""
    safe = np.where(np.abs(states) < 1000, states, np.nan).round(3)
    return {name: [None if np.isnan(v) else float(v) for v in safe[:, i]]
            for i, name in enumerate("xyz")}


class Forecaster:
    def __init__(self, models, meta):
        self.models, self.meta = models, meta  # models: level -> (coefs, esn)

    @classmethod
    def load(cls, folder):
        """Return None if train.py has not been run yet."""
        folder = Path(folder)
        if not (folder / "meta.json").exists():
            return None
        models = {level: (np.load(folder / f"sindy_{level}.npz")["coefs"],
                          ESN.load(folder / f"esn_{level}.npz"))
                  for level in NOISE_LEVELS}
        return cls(models, json.loads((folder / "meta.json").read_text()))

    def equations(self, level):
        return sindy.equations(self.models[level][0])

    def run(self, state, samples, t0, level=0):
        """Both methods start from the same moment: `state`, at time t0."""
        coefs, esn = self.models[level]
        steps = round(HORIZON / ESN_DT)
        truth = simulate(state, steps * EVERY)[::EVERY]
        paths = {
            "sindy": sindy.forecast(coefs, state, steps * EVERY)[::EVERY],
            "esn": esn.forecast(samples, steps),
        }
        result = {"t0": round(float(t0), 3), "dt": ESN_DT, "truth": _columns(truth)}
        for name, path in paths.items():
            valid, held = compare.valid_time(path, truth, self.meta["scale"], ESN_DT)
            result[name] = {**_columns(path), "valid": round(valid, 2), "held": held,
                            "lyapunov_times": round(valid * self.meta["lyapunov"], 2)}
        return result
