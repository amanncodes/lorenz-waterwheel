"""Load the saved models and forecast from the wheel's current state."""
import json
from pathlib import Path

import numpy as np

from models import compare, sindy
from models.esn import ESN, ESN_DT
from sim.lorenz import DT, simulate

HORIZON = 30.0  # time units to forecast
EVERY = round(ESN_DT / DT)


def _columns(states):
    """JSON-safe x, y, z lists. A blown-up forecast becomes gaps, not NaN."""
    safe = np.where(np.abs(states) < 1000, states, np.nan).round(3)
    return {name: [None if np.isnan(v) else float(v) for v in safe[:, i]]
            for i, name in enumerate("xyz")}


class Forecaster:
    def __init__(self, coefs, esn, meta):
        self.coefs, self.esn, self.meta = coefs, esn, meta

    @classmethod
    def load(cls, folder):
        """Return None if train.py has not been run yet."""
        folder = Path(folder)
        if not (folder / "meta.json").exists():
            return None
        return cls(np.load(folder / "sindy.npz")["coefs"],
                   ESN.load(folder / "esn.npz"),
                   json.loads((folder / "meta.json").read_text()))

    def run(self, state, samples, t0):
        """Both methods start from the same moment: `state`, at time t0."""
        steps = round(HORIZON / ESN_DT)
        truth = simulate(state, steps * EVERY)[::EVERY]
        paths = {
            "sindy": sindy.forecast(self.coefs, state, steps * EVERY)[::EVERY],
            "esn": self.esn.forecast(samples, steps),
        }
        result = {"t0": round(float(t0), 3), "dt": ESN_DT, "truth": _columns(truth)}
        for name, path in paths.items():
            valid, held = compare.valid_time(path, truth, self.meta["scale"], ESN_DT)
            result[name] = {**_columns(path), "valid": round(valid, 2), "held": held,
                            "lyapunov_times": round(valid * self.meta["lyapunov"], 2)}
        return result
