# Lorenz Waterwheel

**Spin a chaotic waterwheel, watch the Lorenz butterfly respond, race two forecasting methods, and play Ludo with chaos as your die.**

## Demo

![Waterwheel dashboard: spinning wheel, Lorenz butterfly, and SINDy and network forecasts](docs/demo.gif)

| Experience | Link |
|---|---|
| Waterwheel dashboard | **[lorenz-waterwheel-demo1.onrender.com](https://lorenz-waterwheel-demo1.onrender.com/)** |
| Ludo with the waterwheel die | **[lorenz-waterwheel-demo1.onrender.com/ludo](https://lorenz-waterwheel-demo1.onrender.com/ludo)** |

## Contents

- [Features](#features)
- [Quick start](#quick-start)
- [Using the dashboard](#using-the-dashboard)
- [Chaos theory](#chaos-theory)
- [The Lorenz (Malkus) waterwheel](#the-lorenz-malkus-waterwheel)
- [The Lorenz system](#the-lorenz-system)
- [Forecasting chaos](#forecasting-chaos-sindy-vs-echo-state-network)
- [Ludo: chaos as a die](#ludo-chaos-as-a-die)
- [Project structure](#project-structure)
- [Deployment](#deployment)
- [Roadmap](#roadmap)
- [References](#references)

## Features

- **Live simulation** of the waterwheel, streamed to the browser over WebSockets.
- **Interactive spin:** drag the wheel, press a button or use the arrow keys.
- **Forecast duel:** SINDy (recovers the equations) against an echo state network.
- **Noise control:** models trained with 0%, 1%, 5% or 10% noise.
- **Two-player Ludo** where the waterwheel replaces the die.

## Quick start

Use Python 3.10 or newer (tested on Linux with Python 3.13).

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python train.py      # about a minute; writes artifacts/
python app.py        # open http://127.0.0.1:5000
pytest
```

**macOS / Linux**

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python train.py
python app.py
pytest
```

Optional: `python plot.py` writes a 3D plot of the attractor to `butterfly.html`.

## Using the dashboard

1. Drag the wheel and let go, press a spin button, or focus the wheel and use ← / →.
2. The app warms up for 4 time units (about 7 seconds).
3. Both methods then forecast from the same moment.
4. A forecast counts as **valid** until its normalised error first passes 0.4.

## Chaos theory

Chaos theory studies **deterministic** systems that are so sensitive to their starting state that long-term prediction fails in practice. No randomness is involved: the same start always gives the same future, but an *almost* identical start soon gives a very different one.

### A short history

- **1880s:** Henri Poincaré finds non-repeating orbits in the three-body problem.
- **1961:** Edward Lorenz restarts a weather simulation from a printout, where `0.506127` had been rounded to `0.506`. The new run drifts far from the old one.
- **1963:** Lorenz publishes *Deterministic Nonperiodic Flow*, introducing the system used here.
- **1972:** His talk asking whether a butterfly's flap in Brazil could set off a tornado in Texas popularises the **butterfly effect**.

### What makes a system chaotic?

A widely used definition, due to Robert Devaney, asks for three properties:

1. **Sensitive dependence on initial conditions:** nearby states separate.
2. **Topological transitivity:** the motion eventually carries any region into any other.
3. **Dense periodic orbits:** periodic orbits pass arbitrarily close to every point.

### Measuring sensitivity: the Lyapunov exponent

A tiny initial error $\delta_0$ grows roughly exponentially while it stays small:

```math
\lVert \delta(t) \rVert \approx \lVert \delta_0 \rVert \, e^{\lambda t}
```

The largest Lyapunov exponent is

```math
\lambda = \lim_{t \to \infty} \; \lim_{\lVert\delta_0\rVert \to 0} \; \frac{1}{t} \ln \frac{\lVert \delta(t) \rVert}{\lVert \delta_0 \rVert}
```

$\lambda > 0$ together with bounded motion is the usual signature of chaos. Its inverse, $T_\Lambda = 1/\lambda$, is the **Lyapunov time**. For this wheel $\lambda \approx 0.48$, so $T_\Lambda \approx 2.1$ time units.

The time for an error to grow from $\delta_0$ to a tolerance $\Delta$ is

```math
t_{\text{pred}} \approx \frac{1}{\lambda} \ln \frac{\Delta}{\lVert \delta_0 \rVert}
```

The logarithm is the catch: measuring the start 1000 times more precisely only adds $\ln(1000)/\lambda \approx 14$ time units.

## The Lorenz (Malkus) waterwheel

Willem Malkus developed this wheel in the 1960s as a mechanical model of the Lorenz equations. Water pours into the bucket at the top, and every bucket leaks through its base.

| Inflow | Behaviour |
|---|---|
| Low | Settles into steady rotation in one direction (with very little water, friction keeps it still) |
| Higher | Chaotic: speeds up, slows, stops and reverses unpredictably |
| Higher still | Periodic: swings back and forth regularly |

### Where the chaos comes from

```mermaid
flowchart LR
    A[Water fills the top bucket] --> B[Heavy side pulls the wheel round]
    B --> C[Buckets leak as they travel]
    C --> D[Water distribution lags behind]
    D --> E[Wheel overshoots, stalls or reverses]
    E --> A
```

### From water to equations

Let $\theta$ be the angle from the top, $m(\theta,t)$ the water mass per unit angle and $\omega$ the angular velocity. With inflow $Q(\theta)$ and leak rate $K$, conservation of mass gives

```math
\frac{\partial m}{\partial t} = Q(\theta) - K m - \omega \frac{\partial m}{\partial \theta}
```

With moment of inertia $I$, damping $\nu$, wheel radius $R$ and effective gravity $g$, the torque balance is

```math
I \dot{\omega} = -\nu \omega + g R \int_0^{2\pi} m(\theta,t) \sin\theta \, d\theta
```

Expand both in Fourier series:

```math
m = \sum_{n=0}^{\infty} \left[ a_n \sin n\theta + b_n \cos n\theta \right], \qquad Q = \sum_{n=0}^{\infty} q_n \cos n\theta
```

Only the first mode drives the wheel, so the infinite system closes into three equations:

```math
\begin{aligned}
\dot{a}_1 &= \omega b_1 - K a_1 \\
\dot{b}_1 &= -\omega a_1 - K b_1 + q_1 \\
\dot{\omega} &= \frac{-\nu \omega + \pi g R \, a_1}{I}
\end{aligned}
```

Now rescale:

```math
x = \frac{\omega}{K}, \quad y = \frac{\pi g R \, a_1}{K \nu}, \quad z = r - \frac{\pi g R \, b_1}{K \nu}, \quad \tau = K t
```

```math
\sigma = \frac{\nu}{K I}, \qquad r = \frac{\pi g R \, q_1}{K^2 \nu}
```

The result is the Lorenz system with $b = 1$.

## The Lorenz system

```math
\begin{aligned}
\dot{x} &= \sigma (y - x) \\
\dot{y} &= x (r - z) - y \\
\dot{z} &= x y - b z
\end{aligned}
```

| Symbol | Meaning on the wheel | Value here |
|---|---|---|
| $x$ | Spin of the wheel | state |
| $y$, $z$ | How water is spread around the rim | state |
| $\sigma$ | Damping relative to leakage and inertia | 10 |
| $r$ | Scaled inflow | 28 |
| $b$ | Geometry factor, 1 for the waterwheel | 1 |

Lorenz's original weather study used $b = 8/3$. The waterwheel gives $b = 1$.

### Equilibria and stability

The origin (wheel at rest) is always an equilibrium. For $r > 1$ two more appear, one for each direction of rotation:

```math
C_{\pm} = \left( \pm\sqrt{b(r-1)}, \; \pm\sqrt{b(r-1)}, \; r-1 \right) \approx (\pm 5.20, \; \pm 5.20, \; 27)
```

They lose stability when

```math
r > r_H = \frac{\sigma (\sigma + b + 3)}{\sigma - b - 1} = 17.5
```

At $r = 28$ all three equilibria are unstable.

### Why the butterfly stays bounded

The divergence of the flow is constant and negative:

```math
\nabla \cdot \mathbf{f} = -(\sigma + 1 + b) = -12
```

So any volume of starting states shrinks as $V(t) = V(0)\,e^{-12t}$. Trajectories collapse onto a thin **strange attractor**, while still separating *along* it. The two wings correspond to the two directions of rotation.

### Numerical integration

The app uses fourth-order Runge–Kutta with $h = 0.005$:

```math
\begin{aligned}
k_1 &= f(s_n), & k_2 &= f(s_n + \tfrac{h}{2} k_1) \\
k_3 &= f(s_n + \tfrac{h}{2} k_2), & k_4 &= f(s_n + h k_3) \\
s_{n+1} &= s_n + \tfrac{h}{6}\,(k_1 + 2k_2 + 2k_3 + k_4)
\end{aligned}
```

The app integrates the three Lorenz equations, not the individual buckets. The water levels drawn on screen are an illustration.

## Forecasting chaos: SINDy vs echo state network

### SINDy: recover the equations

Sparse Identification of Nonlinear Dynamics assumes $\dot{X} \approx \Theta(X)\,\Xi$, where $\Theta$ is a library of candidate terms:

```math
\Theta = \left[ 1, \; x, \; y, \; z, \; x^2, \; xy, \; xz, \; y^2, \; yz, \; z^2 \right]
```

Sequentially thresholded least squares fits $\Xi$, zeroes small coefficients and refits. Thresholds 0.1 and 0.3 are tried. Noisy data is differentiated with a smoothed finite difference.

### Echo state network: learn the behaviour

A fixed random reservoir of 500 units (5% connected, spectral radius 0.9) is driven by the state $u_t$, sampled every 0.02 time units:

```math
\mathbf{r}_{t+1} = \tanh \left( W \mathbf{r}_t + W_{\text{in}} \begin{bmatrix} 1 \\ u_t \end{bmatrix} \right)
```

Only the output layer is trained, by ridge regression on features $\phi_t = [1, u_t, \mathbf{r}_{t+1}, \mathbf{r}_{t+1}^2]$:

```math
W_{\text{out}} = Y \Phi^{\top} \left( \Phi \Phi^{\top} + \beta I \right)^{-1}, \qquad \hat{u}_{t+1} = W_{\text{out}} \, \phi_t
```

To forecast, each prediction is fed back as the next input.

### Scoring

```math
E(t) = \frac{\lVert \hat{s}(t) - s(t) \rVert}{S}, \qquad S = \sqrt{\big\langle \lVert s - \bar{s} \rVert^2 \big\rangle}
```

The **valid time** is the first time $E(t) > 0.4$, reported in Lyapunov times as $\lambda t_{\text{valid}}$.

### Results

Median valid time on the test run, in Lyapunov times, from one run of `train.py`:

| Training noise | SINDy | Network |
|---|---|---|
| 0% | 5.6 | **8.7** |
| 1% | **6.0** | 4.1 |
| 5% | **4.4** | 2.8 |
| 10% | **2.9** | 1.6 |

The network leads on clean data and SINDy leads with noise. Single forecasts vary a lot, so one spin can show the opposite.

### How fair is the comparison?

- SINDy's library contains every true term, so it has a built-in advantage.
- "Noise" means noise added to the **training** data. Forecasts start from the clean current state for both methods.
- The ridge penalty and SINDy threshold are chosen on a validation run. The scores come from a separate test run.

## Ludo: chaos as a die

Open [`/ludo`](https://lorenz-waterwheel-demo1.onrender.com/ludo) (or `http://127.0.0.1:5000/ludo` locally). Two players share one screen and choose names and colours.

### How a roll works

1. Your spin sets $x$ to a value with magnitude between 5 and 30. The sign sets the direction.
2. The server simulates the wheel for **24 time units**.
3. The wheel angle accumulates the spin:

```math
\vartheta(t) = \vartheta_0 + \int_0^t x(\tau)\, d\tau
```

4. The sector under the top pointer is the roll:

```math
\text{face} = \left\lfloor \frac{(-\vartheta) \bmod 2\pi}{\pi / 3} \right\rfloor + 1
```

The die starts in a random state and keeps running between turns (up to 5 time units), so equal spins need not give equal faces.

### Is it fair?

In a test of 60,000 spins with identical strength and random starting states, each face came up close to 1 in 6. Rolls shorter than 20 time units were measurably biased. The result is **chaotic, not truly random**.

### Rules

- A **6** leaves base and earns another spin.
- **Three 6s** in a row lose the turn.
- **Captures** and **reaching home** earn another spin.
- **Stars and start squares** are safe.
- Reaching home needs an **exact roll**.
- There are no blockades.
- Reloading the page starts a new game.

## Project structure

```text
├── app.py            # Flask + Socket.IO dashboard server
├── train.py          # fits and scores both models
├── plot.py           # static 3D butterfly plot
├── capture_ludo.py   # Ludo screenshots (needs Playwright)
├── sim/              # Lorenz equations, RK4, visitor sessions
├── models/           # SINDy, echo state network, scoring
├── game/             # die, Ludo rules, Ludo server
├── static/           # CSS and JavaScript
├── templates/        # dashboard and Ludo pages
└── tests/            # pytest suite
```

## Deployment

The host must support WebSockets and keep one long-running process.

- **Build:** `pip install -r requirements.txt && python train.py`
- **Start:** `gunicorn -w 1 --threads 100 app:app` (see `Procfile`)

Keep **one worker**: each visitor's wheel lives in that process's memory. The dashboard accepts 20 visitors at a time, and Ludo accepts 20 games. Gunicorn does not run on Windows.

## Roadmap

Not built yet:

- [ ] Hiding $y$ and $z$
- [ ] Butterfly-effect mode
- [ ] $r$ and $b$ sliders
- [ ] CSV export

## References

- [Chaos theory](https://en.wikipedia.org/wiki/Chaos_theory), Wikipedia
- [Malkus waterwheel](https://en.wikipedia.org/wiki/Malkus_waterwheel), Wikipedia
- E. N. Lorenz, "Deterministic Nonperiodic Flow", *J. Atmos. Sci.* 20 (1963)
- S. H. Strogatz, *Nonlinear Dynamics and Chaos* (the waterwheel derivation)
- S. L. Brunton, J. L. Proctor, J. N. Kutz, "Discovering governing equations from data", *PNAS* 113 (2016)
- H. Jaeger, H. Haas, "Harnessing nonlinearity", *Science* 304 (2004)
