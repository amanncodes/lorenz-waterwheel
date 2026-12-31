"""Generate data from the simulator, fit the models, save them to artifacts/."""
import json
from pathlib import Path

import numpy as np

from models import compare, sindy
from models.esn import ESN, ESN_DT, WARMUP
from sim.lorenz import DT, START, simulate

ARTIFACTS = Path(__file__).parent / "artifacts"
TRANSIENT = int(20 / DT)  # drop the first 20 time units
EVERY = round(ESN_DT / DT)


def make_run(start, duration):
    states = simulate(start, TRANSIENT + int(duration / DT))
    return states[TRANSIENT:]


def main():
    ARTIFACTS.mkdir(exist_ok=True)
    train_run = make_run(START, 100)
    test_run = make_run((-5.0, 3.0, 20.0), 60)[::EVERY]

    coefs = sindy.fit([train_run])
    np.savez(ARTIFACTS / "sindy.npz", coefs=coefs)
    print("Recovered equations:")
    for line in sindy.equations(coefs):
        print("  " + line)

    esn = ESN(ridge=1e-8).fit([train_run[::EVERY]])
    esn.save(ARTIFACTS / "esn.npz")
    predicted = esn.forecast(test_run[:WARMUP], len(test_run) - WARMUP)
    valid, _ = compare.valid_time(predicted, test_run[WARMUP - 1:],
                                  compare.attractor_scale(test_run), ESN_DT)
    print(f"Network follows the test run for {valid:.1f} time units.")

    meta = {"scale": compare.attractor_scale(train_run),
            "lyapunov": compare.lyapunov_exponent()}
    (ARTIFACTS / "meta.json").write_text(json.dumps(meta))
    print(f"Lyapunov exponent for b = 1: {meta['lyapunov']:.3f}")


if __name__ == "__main__":
    main()
