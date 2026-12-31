"""Flask app: one page, one simulator per visitor, streamed over Socket.IO."""
from flask import Flask, render_template, request
from flask_socketio import SocketIO, emit

from sim.session import Session

FRAME_SECONDS = 1 / 30
MAX_SESSIONS = 20

app = Flask(__name__)
socketio = SocketIO(app, async_mode="threading")
sessions = {}


def stream(sid, session):
    while session.alive:
        with session.lock:
            batch = None if session.paused else session.advance()
        if batch:
            socketio.emit("state", batch, to=sid)
        socketio.sleep(FRAME_SECONDS)


@app.get("/")
def index():
    return render_template("index.html")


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


@socketio.on("control")
def on_control(data):
    session = sessions.get(request.sid)
    action = data.get("action") if isinstance(data, dict) else None
    if session and action in ("pause", "resume", "reset"):
        with session.lock:
            session.control(action)
            if action == "reset":
                emit("cleared")


if __name__ == "__main__":
    socketio.run(app, debug=True)
