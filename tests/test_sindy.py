import numpy as np

from models import sindy
from sim.lorenz import START, simulate

# Terms: 1, x, y, z, x^2, xy, xz, y^2, yz, z^2
TRUE = np.zeros((3, 10))
TRUE[0, [1, 2]] = -10, 10
TRUE[1, [1, 2, 6]] = 28, -1, -1
TRUE[2, [3, 5]] = -1, 1


def test_recovers_the_seven_true_terms_on_clean_data():
    run = simulate(START, 24000)[4000:]
    coefs = sindy.fit([run])
    assert np.array_equal(coefs != 0, TRUE != 0)
    assert np.allclose(coefs, TRUE, atol=0.1)
