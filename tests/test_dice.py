import math
import random
from collections import Counter

from app import app, socketio
from game.dice import Die, clean_spin, face_at


def test_pointer_reads_the_slice_under_it():
    assert face_at(-0.1) == 1
    assert face_at(0.1) == 6
    assert face_at(-0.1 - math.pi / 3) == 2


def test_spin_is_cleaned():
    assert clean_spin(1) == 5 and clean_spin(-99) == -30
    for bad in (None, "9", True, float("nan"), float("inf")):
        assert clean_spin(bad) is None


def test_same_wheel_and_spin_give_the_same_roll():
    first = Die(0, random.Random(3)).roll(12.0, 1.0)
    second = Die(0, random.Random(3)).roll(12.0, 1.0)
    assert first == second


def test_every_face_comes_up():
    die = Die(0, random.Random(1))
    seen = Counter(die.roll(15.0, i)[0] for i in range(60))
    assert set(seen) == {1, 2, 3, 4, 5, 6}


def test_game_events():
    client = socketio.test_client(app, namespace="/ludo")
    client.get_received("/ludo")
    client.emit("roll", {"spin": 12}, namespace="/ludo")
    names = [message["name"] for message in client.get_received("/ludo")]
    client.disconnect(namespace="/ludo")
    assert names == ["rolled"]
