"""How long does a forecast stay close to the simulation?"""
import numpy as np

from sim.lorenz import DT, START, rk4_step, simulate

THRESHOLD = 0.4


def attractor_scale(run):
    """Typical distance of the true states from their mean."""
    return float(np.sqrt(((run - run.mean(axis=0)) ** 2).sum(axis=1).mean()))


def valid_time(predicted, truth, scale, dt):
    """Time until the normalised error first passes THRESHOLD.

    Returns (seconds of simulated time, True if it never failed).
    """
    with np.errstate(over="ignore", invalid="ignore"):
        error = np.linalg.norm(predicted - truth, axis=1) / scale
    bad = np.flatnonzero(~(error <= THRESHOLD))  # also catches NaN
    if len(bad) == 0:
        return (len(truth) - 1) * dt, True
    return float(bad[0] * dt), False


def lyapunov_exponent(duration=500.0, dt=DT, d0=1e-8):
    """Largest Lyapunov exponent: follow two nearby states and renormalise."""
    a = simulate(START, int(20 / dt), dt)[-1]
    b = a + np.array([d0, 0.0, 0.0])
    total = 0.0
    steps = int(duration / dt)
    for _ in range(steps):
        a, b = rk4_step(a, dt), rk4_step(b, dt)
        distance = np.linalg.norm(b - a)
        total += np.log(distance / d0)
        b = a + (b - a) * (d0 / distance)
    return float(total / (steps * dt))
