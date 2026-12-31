"""Generate data from the simulator, fit the models, save them to artifacts/."""
from pathlib import Path

import numpy as np

from models import sindy
from sim.lorenz import DT, START, simulate

ARTIFACTS = Path(__file__).parent / "artifacts"
TRANSIENT = int(20 / DT)  # drop the first 20 time units


def make_run(start, duration):
    states = simulate(start, TRANSIENT + int(duration / DT))
    return states[TRANSIENT:]


def main():
    ARTIFACTS.mkdir(exist_ok=True)
    coefs = sindy.fit([make_run(START, 100)])
    np.savez(ARTIFACTS / "sindy.npz", coefs=coefs)
    print("Recovered equations:")
    for line in sindy.equations(coefs):
        print("  " + line)


if __name__ == "__main__":
    main()
