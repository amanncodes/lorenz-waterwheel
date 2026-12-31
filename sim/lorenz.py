"""Lorenz equations for the waterwheel, with a fixed-step RK4 solver.

x is the wheel's spin; y and z describe how water is spread around the rim.
"""
import numpy as np

SIGMA, R, B = 10.0, 28.0, 1.0
DT = 0.005
START = (1.0, 1.0, 1.0)


def derivative(state):
    x, y, z = state
    return np.array([SIGMA * (y - x), x * (R - z) - y, x * y - B * z])


def rk4_step(state, dt=DT, f=derivative):
    k1 = f(state)
    k2 = f(state + 0.5 * dt * k1)
    k3 = f(state + 0.5 * dt * k2)
    k4 = f(state + dt * k3)
    return state + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)


def simulate(start, steps, dt=DT, f=derivative):
    """Return an array of shape (steps + 1, 3), including the start state."""
    out = np.empty((steps + 1, 3))
    out[0] = start
    for i in range(steps):
        out[i + 1] = rk4_step(out[i], dt, f)
    return out
