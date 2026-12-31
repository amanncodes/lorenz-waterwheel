"""Two-player Ludo rules. No web or physics code here.

A token's progress is -1 in base, 0..50 on the shared track, 51..55 in its
home column and 56 once it is home.
"""
PLAYERS = ("red", "yellow")
START = (0, 26)  # where each player joins the 52-square track
SAFE = {0, 8, 13, 21, 26, 34, 39, 47}
BASE, LAST_TRACK, HOME = -1, 50, 56
TOKENS = 4


class Ludo:
    def __init__(self):
        self.tokens = [[BASE] * TOKENS for _ in PLAYERS]
        self.turn = 0
        self.roll = None  # set while waiting for the player to pick a token
        self.sixes = 0
        self.winner = None
        self.message = "Red to spin."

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
        name = PLAYERS[self.turn].title()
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
        progress = 0 if progress == BASE else progress + value
        self.tokens[player][token] = progress
        captured = self._capture(player, progress)
        self.roll = None
        name = PLAYERS[player].title()
        if all(p == HOME for p in self.tokens[player]):
            self.winner = player
            self.message = f"{name} wins!"
        elif value == 6 or captured or progress == HOME:
            reason = "captured a token" if captured else (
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
        return captured

    def _pass(self, why=""):
        self.turn = 1 - self.turn
        self.roll = None
        self.sixes = 0
        self.message = f"{why} {PLAYERS[self.turn].title()} to spin.".strip()

    def snapshot(self):
        return {"tokens": self.tokens, "turn": self.turn, "movable": self.movable(),
                "winner": self.winner, "canRoll": self.can_roll(),
                "message": self.message}
