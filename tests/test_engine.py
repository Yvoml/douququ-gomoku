"""规则引擎单元测试：落子合法性 / 连珠判定 / 边界。"""
import pytest

from gomoku.engine import Board, RuleError, PLAYER_NAME


def test_first_move_must_be_black():
    b = Board()
    assert PLAYER_NAME[b.next_player()] == "black"
    with pytest.raises(RuleError):
        b.place("white", 7, 7)


def test_out_of_board_rejected():
    b = Board()
    for bad in ((-1, 0), (0, -1), (15, 0), (0, 15), (99, 99)):
        with pytest.raises(RuleError):
            b.place("black", *bad)


def test_occupied_point_rejected():
    b = Board()
    b.place("black", 7, 7)
    with pytest.raises(RuleError):
        b.place("white", 7, 7)


def test_five_in_row_wins_horizontal():
    b = Board()
    res = None
    seq = [(7, 7), (8, 8), (8, 7), (8, 9), (9, 7), (9, 9), (10, 7), (10, 10), (11, 7)]
    for i, (x, y) in enumerate(seq):
        res = b.place("black" if i % 2 == 0 else "white", x, y)
    assert res["over"] and res["winner"] == "black"
    assert res["win_line"] and len(res["win_line"]) == 5


def test_five_in_row_vertical_and_diagonal():
    vertical = [(5, 5), (0, 0), (5, 6), (0, 1), (5, 7), (0, 2), (5, 8), (0, 3), (5, 9)]
    diagonal = [(5, 5), (0, 0), (6, 6), (0, 1), (7, 7), (0, 2), (8, 8), (0, 3), (9, 9)]
    for seq in (vertical, diagonal):
        b = Board()
        res = None
        for i, (x, y) in enumerate(seq):
            res = b.place("black" if i % 2 == 0 else "white", x, y)
        assert res["over"] and res["winner"] == "black", seq


def test_after_win_board_is_locked():
    b = Board()
    seq = [(7, 7), (8, 8), (8, 7), (8, 9), (9, 7), (9, 9), (10, 7), (10, 10), (11, 7)]
    for i, (x, y) in enumerate(seq):
        b.place("black" if i % 2 == 0 else "white", x, y)
    with pytest.raises(RuleError):
        b.place("white", 6, 6)


def test_coord_name():
    assert Board.coord_name(7, 7) == "H8"
    assert Board.coord_name(0, 0) == "A1"
    assert Board.coord_name(14, 14) == "O15"
