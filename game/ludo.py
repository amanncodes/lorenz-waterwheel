"""Two-player Ludo rules. No web or physics code here.

A token's progress is -1 in base, 0..50 on the shared track, 51..55 in its
home column and 56 once it is home.
"""
COLORS = ("red", "yellow", "green", "blue", "purple", "orange")
DEFAULT_PLAYERS = (("Player 1", "red"), ("Player 2", "yellow"))
NAME_LENGTH = 14
START = (0, 26)  # where each player joins the 52-square track
SAFE = {0, 8, 13, 21, 26, 34, 39, 47}
BASE, LAST_TRACK, HOME = -1, 50, 56
TOKENS = 4


def clean_players(data):
    """Turn what the browser sent into two (name, colour) pairs."""
    if not isinstance(data, list) or len(data) != 2:
        data = [{}, {}]
    players = []
    for entry, (default_name, default_color) in zip(data, DEFAULT_PLAYERS):
        entry = entry if isinstance(entry, dict) else {}
        name = entry.get("name")
        name = name if isinstance(name, str) else ""
        name = " ".join("".join(c for c in name if c.isprintable()).split())
        color = entry.get("color")
        color = color if color in COLORS else default_color
        players.append((name[:NAME_LENGTH].strip() or default_name, color))
    (first, color1), (second, color2) = players
    if color1 == color2:
        color2 = next(c for c in COLORS if c != color1)
    if first.casefold() == second.casefold():
        second = f"{second} 2"
    return [(first, color1), (second, color2)]


class Ludo:
    def __init__(self, players=DEFAULT_PLAYERS):
        self.names = [name for name, _ in players]
        self.colors = [color for _, color in players]
        self.events = []  # what the last action did, for animations
        self.tokens = [[BASE] * TOKENS for _ in self.names]
        self.turn = 0
        self.roll = None  # set while waiting for the player to pick a token
        self.sixes = 0
        self.winner = None
        self.message = f"{self.names[0]} to spin."

    def can_roll(self):
        return self.winner is None and self.roll is None

    def movable(self):
        if self.roll is None:
            return []
        found = []
        for i, progress in enumerate(self.tokens[self.turn]):
            if progress == BASE:
                if self.roll == 6:
                    found.append(i)
            elif progress < HOME and progress + self.roll <= HOME:
                found.append(i)
        return found

    def set_roll(self, value):
        if not self.can_roll():
            raise ValueError("not waiting for a roll")
        self.events = []
        name = self.names[self.turn]
        self.sixes = self.sixes + 1 if value == 6 else 0
        if self.sixes == 3:
            self._pass(f"{name} spun three sixes in a row and loses the turn.")
            return
        self.roll = value
        if not self.movable():
            self.roll = None
            if value == 6:
                self.message = f"{name} spun 6 but cannot move. Spin again."
            else:
                self._pass(f"{name} spun {value} and cannot move.")
            return
        self.message = f"{name} spun {value}. Pick a token."

    def move(self, token):
        if type(token) is not int or token not in self.movable():
            raise ValueError("that token cannot move")
        player, value = self.turn, self.roll
        progress = self.tokens[player][token]
        self.events = []
        progress = 0 if progress == BASE else progress + value
        self.tokens[player][token] = progress
        captured = self._capture(player, progress)
        self.roll = None
        if progress == HOME:
            self.events.append({"type": "home", "player": player, "token": token})
        name = self.names[player]
        if all(p == HOME for p in self.tokens[player]):
            self.winner = player
            self.message = f"{name} wins!"
            self.events.append({"type": "win", "player": player})
        elif value == 6 or captured or progress == HOME:
            reason = f"captured {self.names[1 - player]}'s token" if captured else (
                "brought a token home" if progress == HOME else "spun a 6")
            self.message = f"{name} {reason}. Spin again."
        else:
            self._pass()

    def _capture(self, player, progress):
        if not 0 <= progress <= LAST_TRACK:
            return False
        square = (START[player] + progress) % 52
        if square in SAFE:
            return False
        other = 1 - player
        captured = False
        for i, p in enumerate(self.tokens[other]):
            if 0 <= p <= LAST_TRACK and (START[other] + p) % 52 == square:
                self.tokens[other][i] = BASE
                captured = True
                self.events.append({"type": "capture", "player": other, "token": i,
                                    "square": square})
        return captured

    def _pass(self, why=""):
        self.turn = 1 - self.turn
        self.roll = None
        self.sixes = 0
        self.message = f"{why} {self.names[self.turn]} to spin.".strip()

    def snapshot(self):
        return {"tokens": self.tokens, "turn": self.turn, "movable": self.movable(),
                "winner": self.winner, "canRoll": self.can_roll(),
                "names": self.names, "colors": self.colors, "events": self.events,
                "message": self.message}
