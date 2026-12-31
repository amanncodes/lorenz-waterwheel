import pytest

from sim.session import Session


def test_spin_changes_x_only_and_raises_the_segment():
    session = Session()
    before = session.state.copy()
    assert session.spin(12)
    assert session.state[0] == 12
    assert list(session.state[1:]) == list(before[1:])
    assert session.segment == 1


@pytest.mark.parametrize("value", [float("nan"), float("inf"), "5", None, True, 10**400])
def test_invalid_spins_are_rejected(value):
    session = Session()
    assert not session.spin(value)
    assert session.segment == 0


def test_huge_spin_is_limited():
    session = Session()
    session.spin(1e9)
    assert session.state[0] == 30
    session.spin(-1e9)
    assert session.state[0] == -30


def test_reset_returns_to_the_start():
    session = Session()
    start = session.state.copy()
    session.spin(5)
    session.advance(100)
    session.reset()
    assert (session.state == start).all() and session.segment == 0


def test_noise_choice_asks_for_a_new_forecast_and_survives_reset():
    session = Session()
    session.advance(796)
    session.take_forecast_job()
    session.set_noise(5)
    assert session.take_forecast_job()[-1] == 5
    session.reset()
    assert session.noise == 5
