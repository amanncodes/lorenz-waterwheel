"""Recover the equations from data with PySINDy, and forecast with them.

Only the coefficient matrix is kept after fitting. Forecasting evaluates the
degree-2 polynomial ourselves, which is fast and needs no pickled model.
"""
import numpy as np
import pysindy as ps

from sim.lorenz import DT, simulate


def features(state):
    """Same term order as PySINDy's degree-2 PolynomialLibrary."""
    x, y, z = state
    return np.array([1.0, x, y, z, x * x, x * y, x * z, y * y, y * z, z * z])


TERMS = ["", "x", "y", "z", "x^2", "x y", "x z", "y^2", "y z", "z^2"]


def fit(runs, dt=DT, noisy=False, threshold=0.1):
    """Fit on a list of separate runs, so nothing is differentiated across a gap."""
    if noisy:
        method = ps.SmoothedFiniteDifference(
            smoother_kws={"window_length": 21, "polyorder": 3}
        )
    else:
        method = ps.FiniteDifference()
    model = ps.SINDy(
        optimizer=ps.STLSQ(threshold=threshold),
        feature_library=ps.PolynomialLibrary(degree=2),
        differentiation_method=method,
    )
    model.fit(list(runs), t=dt)
    return np.array(model.coefficients())  # shape (3 equations, 10 terms)


def equations(coefs):
    """Readable equations, one string per variable."""
    lines = []
    for name, row in zip("xyz", coefs):
        parts = [f"{c:+.2f} {term}".strip() for c, term in zip(row, TERMS) if c != 0]
        lines.append(f"{name}' = " + (" ".join(parts) or "0"))
    return lines


def latex(coefs):
    """The same equations as one LaTeX block."""
    rows = []
    for name, row in zip("xyz", coefs):
        parts = [f"{c:+.2f}\\,{term.replace(' ', '')}" for c, term in zip(row, TERMS) if c != 0]
        right = " ".join(parts).lstrip("+") or "0"
        rows.append(f"\\dot{{{name}}} &= {right}")
    return "\\begin{aligned}" + " \\\\ ".join(rows) + "\\end{aligned}"


def forecast(coefs, start, steps, dt=DT):
    def f(state):
        return coefs @ features(state)

    with np.errstate(over="ignore", invalid="ignore"):
        return simulate(start, steps, dt, f)
