import pytest

from game.ludo import BASE, HOME, Ludo, clean_players


def test_needs_a_six_to_leave_base():
    game = Ludo()
    game.set_roll(3)
    assert game.turn == 1 and game.tokens[0] == [BASE] * 4


def test_six_leaves_base_and_spins_again():
    game = Ludo()
    game.set_roll(6)
    game.move(0)
    assert game.tokens[0][0] == 0 and game.turn == 0 and game.can_roll()


def test_landing_on_an_opponent_captures_it():
    game = Ludo()
    game.tokens[0][0] = 2
    game.tokens[1][0] = 31  # track square (26 + 31) % 52 = 5
    game.set_roll(3)
    game.move(0)
    assert game.tokens[1][0] == BASE and game.turn == 0


def test_safe_squares_protect_tokens():
    game = Ludo()
    game.tokens[0][0] = 5
    game.tokens[1][0] = 34  # track square 8, a star
    game.set_roll(3)
    game.move(0)
    assert game.tokens[1][0] == 34 and game.turn == 1


def test_home_needs_an_exact_roll():
    game = Ludo()
    game.tokens[0][0] = 54
    game.set_roll(3)
    assert game.turn == 1 and game.tokens[0][0] == 54


def test_third_six_loses_the_turn():
    game = Ludo()
    for _ in range(2):
        game.set_roll(6)
        game.move(0)
    game.set_roll(6)
    assert game.turn == 1 and game.tokens[0][0] == 6


def test_last_token_home_wins():
    game = Ludo()
    game.tokens[0] = [HOME, HOME, HOME, 54]
    game.set_roll(2)
    game.move(3)
    assert game.winner == 0 and not game.can_roll()


def test_cannot_move_out_of_turn_order():
    game = Ludo()
    with pytest.raises(ValueError):
        game.move(0)


def test_messages_use_the_chosen_names():
    game = Ludo([("Asha", "blue"), ("Ravi", "green")])
    assert game.message == "Asha to spin."
    game.set_roll(2)
    assert game.message == "Asha spun 2 and cannot move. Ravi to spin."


def test_player_input_is_cleaned():
    players = clean_players([{"name": "  A\n very long name indeed ", "color": "pink"},
                             {"name": 7, "color": "red"}])
    assert players == [("A very long na", "red"), ("Player 2", "yellow")]
    assert clean_players("junk") == [("Player 1", "red"), ("Player 2", "yellow")]


def test_capture_home_and_win_are_reported():
    game = Ludo()
    game.tokens[0][0], game.tokens[1][0] = 2, 31
    game.set_roll(3)
    game.move(0)
    assert game.events == [{"type": "capture", "player": 1, "token": 0, "square": 5}]
    game.tokens[0] = [HOME, HOME, HOME, 54]
    game.set_roll(2)
    game.move(3)
    assert [e["type"] for e in game.events] == ["home", "win"]
