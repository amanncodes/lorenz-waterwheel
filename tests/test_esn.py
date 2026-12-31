import numpy as np
import pytest

from models.compare import attractor_scale, valid_time
from models.esn import ESN, ESN_DT, WARMUP
from sim.lorenz import START, simulate


@pytest.fixture(scope="module")
def run():
    return simulate(START, 36000)[4000::4]


def small_esn(run):
    return ESN(size=200, ridge=1e-8, seed=1).fit([run[:4000]])


def test_fixed_seed_gives_the_same_forecast(run):
    first = small_esn(run).forecast(run[4000:4000 + WARMUP], 50)
    second = small_esn(run).forecast(run[4000:4000 + WARMUP], 50)
    assert np.array_equal(first, second)


def test_forecast_follows_a_test_run_at_first(run):
    truth = run[5000 + WARMUP - 1:]
    predicted = small_esn(run).forecast(run[5000:5000 + WARMUP], len(truth) - 1)
    valid, _ = valid_time(predicted, truth, attractor_scale(run), ESN_DT)
    assert valid > 2.0
