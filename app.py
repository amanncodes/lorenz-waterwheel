"""Flask app: one page, one simulator per visitor, streamed over Socket.IO."""
from pathlib import Path

from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit

from game import server as ludo_server
from models.forecaster import NOISE_LEVELS, Forecaster
from sim.session import Session

FRAME_SECONDS = 1 / 30
MAX_SESSIONS = 20
ARTIFACTS = Path(__file__).parent / "artifacts"
TRUE_EQUATIONS = (
    r"\begin{aligned}\dot{x} &= \sigma (y - x) \\"
    r" \dot{y} &= x (r - z) - y \\ \dot{z} &= x y - b z\end{aligned}"
)

app = Flask(__name__)
socketio = SocketIO(app, async_mode="threading")
sessions = {}
forecaster = Forecaster.load(ARTIFACTS)


def run_forecast(sid, session, job):
    state, samples, t0, generation, noise = job
    result = forecaster.run(state, samples, t0, noise)
    with session.lock:
        if session.alive and session.generation == generation:
            socketio.emit("forecast", result, to=sid)


def stream(sid, session):
    while session.alive:
        with session.lock:
            batch = None if session.paused else session.advance()
            job = session.take_forecast_job() if forecaster else None
        if batch:
            socketio.emit("state", batch, to=sid)
        if job:
            socketio.start_background_task(run_forecast, sid, session, job)
        socketio.sleep(FRAME_SECONDS)


@app.get("/")
def index():
    found = forecaster.equations(0) if forecaster else None
    return render_template("index.html", truth=TRUE_EQUATIONS, found=found,
                           levels=NOISE_LEVELS)


@socketio.on("connect")
def on_connect():
    if len(sessions) >= MAX_SESSIONS:
        return False
    session = sessions[request.sid] = Session()
    socketio.start_background_task(stream, request.sid, session)


@socketio.on("disconnect")
def on_disconnect(reason=None):
    session = sessions.pop(request.sid, None)
    if session:
        session.alive = False


@socketio.on("spin")
def on_spin(data):
    session = sessions.get(request.sid)
    if session and isinstance(data, dict):
        with session.lock:
            session.spin(data.get("value"))


@socketio.on("forecast_now")
def on_forecast_now(data=None):
    session = sessions.get(request.sid)
    if session:
        with session.lock:
            session.request_forecast()


@socketio.on("noise")
def on_noise(data):
    session = sessions.get(request.sid)
    level = data.get("level") if isinstance(data, dict) else None
    if session and forecaster and type(level) is int and level in NOISE_LEVELS:
        with session.lock:
            session.set_noise(level)
        emit("equations", {"tex": forecaster.equations(level)})


@socketio.on("control")
def on_control(data):
    session = sessions.get(request.sid)
    action = data.get("action") if isinstance(data, dict) else None
    if session and action in ("pause", "resume", "reset"):
        with session.lock:
            session.control(action)
            if action == "reset":
                emit("cleared")


ludo_server.register(app, socketio)

if __name__ == "__main__":
    socketio.run(app, debug=True)
