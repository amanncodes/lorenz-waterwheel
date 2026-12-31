import json

import numpy as np

from models.compare import valid_time
from sim.session import Session


def test_valid_time_stops_at_the_first_large_error():
    truth = np.zeros((10, 3))
    predicted = truth.copy()
    predicted[6:, 0] = 1.0
    assert valid_time(predicted, truth, scale=1.0, dt=0.5) == (3.0, False)


def test_nan_counts_as_failure():
    truth = np.zeros((4, 3))
    predicted = truth.copy()
    predicted[2] = np.nan
    assert valid_time(predicted, truth, 1.0, 1.0) == (2.0, False)


def test_forecast_waits_for_warmup_after_a_spin():
    session = Session()
    session.advance(796)
    assert session.take_forecast_job() is not None
    session.spin(10)
    session.advance(795)
    assert session.take_forecast_job() is None
    session.advance(1)
    state, samples, t0, generation, noise = session.take_forecast_job()
    assert len(samples) == 200
    assert samples[0][0] == 10  # the window starts at the spin, not before it
    assert np.array_equal(samples[-1], state)
    assert json.dumps(t0)
