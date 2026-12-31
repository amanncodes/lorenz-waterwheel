# Lorenz waterwheel

Spin a chaotic waterwheel, watch the Lorenz butterfly respond, and compare how
long two methods can forecast it: SINDy (recovers the equations) and an echo
state network.

## Demo

- [Lorenz Waterwheel](https://lorenz-waterwheel-demo1.onrender.com/)
- [Ludo with the Waterwheel die](https://lorenz-waterwheel-demo1.onrender.com/ludo)

## Run it (Windows PowerShell)

Tested on Linux with Python 3.13. Use Python 3.10 or newer.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python train.py      # about a minute; writes artifacts/
python app.py        # open http://127.0.0.1:5000
pytest
```

On macOS or Linux, activate with `source .venv/bin/activate` instead.

## Using it

Drag the wheel and let go, press a spin button, or focus the wheel and use the
arrow keys. After each spin the app warms up for 4 time units (about 7 seconds),
then both methods forecast from the same moment. A forecast counts as valid
until its normalised error first passes 0.4.

## How fair is the comparison?

- SINDy's polynomial library contains every true term, so it has an advantage
  built in.
- "Noise" means noise added to the training data. Forecasts start from the clean
  current state for both methods.
- The network's ridge penalty and SINDy's threshold are chosen on a validation
  run. Scores printed by `train.py` come from a separate test run.

Median valid time on the test run, in Lyapunov times (exponent about 0.48 for
b = 1), from one run of `train.py`:

| Training noise | SINDy | Network |
|---|---|---|
| 0% | 5.6 | 8.7 |
| 1% | 6.0 | 4.1 |
| 5% | 4.4 | 2.8 |
| 10% | 2.9 | 1.6 |

The network leads on clean data and SINDy leads with noise. Single forecasts
vary a lot, so one spin can show the opposite.

## Deploy

The host must support WebSockets and keep one long-running process.

- Build command: `pip install -r requirements.txt && python train.py`
- Start command: `gunicorn -w 1 --threads 100 app:app` (see `Procfile`)

Keep one worker: each visitor's wheel lives in that process's memory. The app
accepts 20 visitors at a time. Gunicorn does not run on Windows.

## Ludo

Open http://127.0.0.1:5000/ludo for two-player Ludo on one screen (players choose
names and colours), with the
waterwheel as the die. The wheel is simulated on the server for 24 time units
per spin. In a test of 60,000 spins with identical strength and random starting
states, each face came up close to 1 in 6; rolls shorter than 20 time units
were measurably biased. The result is chaotic, not truly random.

Rules: a 6 leaves base and earns another spin, three 6s in a row lose the turn,
captures and reaching home earn another spin, stars and start squares are safe,
and home needs an exact roll. There are no blockades. Reloading the page starts
a new game.

## Not built yet

Hiding y and z, butterfly-effect mode, r and b sliders, and CSV export.
