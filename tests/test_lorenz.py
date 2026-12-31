import numpy as np

from sim.lorenz import DT, START, simulate


def test_origin_stays_at_rest():
    assert np.array_equal(simulate((0, 0, 0), 200), np.zeros((201, 3)))


def test_halving_dt_barely_changes_a_short_run():
    coarse = simulate(START, 200, DT)[-1]
    fine = simulate(START, 400, DT / 2)[-1]
    assert np.allclose(coarse, fine, atol=1e-3)


def test_wheel_reverses_direction():
    x = simulate(START, 8000)[:, 0]
    assert x.max() > 5 and x.min() < -5
