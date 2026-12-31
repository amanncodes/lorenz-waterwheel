"""Page and Socket.IO events for the Ludo game.

It has its own namespace, so opening the game does not start the dashboard's
live simulation.
"""
import threading
import time

from flask import render_template, request
from flask_socketio import emit

from game.dice import Die, clean_spin
from game.ludo import COLORS, Ludo, clean_players

NAMESPACE = "/ludo"
MAX_GAMES = 20


class Table:
    def __init__(self):
        self.lock = threading.Lock()
        self.die = Die(time.monotonic())
        self.game = Ludo()


def register(app, socketio):
    tables = {}

    @app.get("/ludo")
    def ludo_page():
        return render_template("ludo.html", colors=COLORS)

    @socketio.on("connect", namespace=NAMESPACE)
    def connect():
        if len(tables) >= MAX_GAMES:
            return False
        table = tables[request.sid] = Table()
        emit("state", table.game.snapshot())

    @socketio.on("disconnect", namespace=NAMESPACE)
    def disconnect(reason=None):
        tables.pop(request.sid, None)

    @socketio.on("roll", namespace=NAMESPACE)
    def roll(data):
        table = tables.get(request.sid)
        spin = clean_spin(data.get("spin")) if isinstance(data, dict) else None
        if not table or spin is None:
            return
        with table.lock:
            if not table.game.can_roll():
                return
            face, path = table.die.roll(spin, time.monotonic())
            table.game.set_roll(face)
            emit("rolled", {"face": face, "path": path, "state": table.game.snapshot()})

    @socketio.on("move", namespace=NAMESPACE)
    def move(data):
        table = tables.get(request.sid)
        if not table or not isinstance(data, dict):
            return
        with table.lock:
            try:
                table.game.move(data.get("token"))
            except ValueError:
                return
            emit("state", table.game.snapshot())

    @socketio.on("new_game", namespace=NAMESPACE)
    def new_game(data=None):
        table = tables.get(request.sid)
        if table:
            with table.lock:
                players = data.get("players") if isinstance(data, dict) else None
                table.game = Ludo(clean_players(players))
                emit("state", table.game.snapshot())
