"""Generate data from the simulator, fit one pair of models per noise level.

Settings are chosen on a validation run. The printed scores come from a
separate test run that played no part in that choice.
"""
import json
from pathlib import Path

import numpy as np

from models import compare, sindy
from models.esn import ESN, ESN_DT, WARMUP
from models.forecaster import NOISE_LEVELS
from sim.lorenz import DT, START, simulate

ARTIFACTS = Path(__file__).parent / "artifacts"
TRANSIENT = int(20 / DT)  # drop the first 20 time units
EVERY = round(ESN_DT / DT)
RIDGES = (1e-8, 1e-6, 1e-4, 1e-2)
THRESHOLDS = (0.1, 0.3)
FORECAST_STEPS = int(24 / DT)


def make_run(start, duration):
    states = simulate(start, TRANSIENT + int(duration / DT))
    return states[TRANSIENT:]


def training_runs():
    """One long run, plus short runs that start right after a random spin."""
    main_run = make_run(START, 100)
    rng = np.random.default_rng(0)
    runs = [main_run]
    for i in rng.choice(len(main_run), 6, replace=False):
        start = main_run[i].copy()
        start[0] = rng.uniform(-30, 30)
        runs.append(simulate(start, int(10 / DT)))
    return runs


def median_valid_time(forecast, run, scale, spacing=2000):
    """Median valid time over forecasts started at several points of `run`."""
    first = (WARMUP - 1) * EVERY
    times = []
    for i in range(first, len(run) - FORECAST_STEPS, spacing):
        samples = run[i - first:i + 1:EVERY]
        truth = run[i:i + FORECAST_STEPS + 1:EVERY]
        times.append(compare.valid_time(forecast(run[i], samples), truth, scale, ESN_DT)[0])
    return float(np.median(times))


def sindy_forecast(coefs):
    return lambda state, samples: sindy.forecast(coefs, state, FORECAST_STEPS)[::EVERY]


def esn_forecast(model):
    return lambda state, samples: model.forecast(samples, FORECAST_STEPS // EVERY)


def main():
    ARTIFACTS.mkdir(exist_ok=True)
    runs = training_runs()
    validation = make_run((3.0, -4.0, 25.0), 80)
    test = make_run((-5.0, 3.0, 20.0), 80)
    scale = compare.attractor_scale(runs[0])
    lyapunov = compare.lyapunov_exponent()
    spread = runs[0].std(axis=0)
    rng = np.random.default_rng(1)

    print(f"Lyapunov exponent for b = 1: {lyapunov:.3f}")
    for level in NOISE_LEVELS:
        noisy = [r + rng.standard_normal(r.shape) * spread * level / 100 for r in runs]

        candidates = [sindy.fit(noisy, noisy=level > 0, threshold=t) for t in THRESHOLDS]
        coefs = max(candidates, key=lambda c: median_valid_time(
            sindy_forecast(c), validation, scale))
        esns = [ESN(ridge=r).fit([run[::EVERY] for run in noisy]) for r in RIDGES]
        esn = max(esns, key=lambda m: median_valid_time(esn_forecast(m), validation, scale))

        np.savez(ARTIFACTS / f"sindy_{level}.npz", coefs=coefs)
        esn.save(ARTIFACTS / f"esn_{level}.npz")

        scores = [median_valid_time(f, test, scale, spacing=500) * lyapunov
                  for f in (sindy_forecast(coefs), esn_forecast(esn))]
        print(f"\nNoise {level}%  (median valid time in Lyapunov times: "
              f"SINDy {scores[0]:.1f}, network {scores[1]:.1f}; ridge {esn.ridge:g})")
        for line in sindy.equations(coefs):
            print("  " + line)

    (ARTIFACTS / "meta.json").write_text(json.dumps({"scale": scale, "lyapunov": lyapunov}))


if __name__ == "__main__":
    main()
