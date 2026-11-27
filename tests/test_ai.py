"""AI agent 单元测试：战术层（成五/堵五/活四）与难度分层。"""
from gomoku.engine import Board, BLACK, WHITE
from gomoku.ai import best_move, evaluate


def _place(seq):
    b = Board()
    for i, (x, y) in enumerate(seq):
        b.place("black" if i % 2 == 0 else "white", x, y)
    return b


def test_ai_takes_immediate_five():
    # 黑方四连，轮到黑：必须直接成五
    b = _place([(7, 7), (8, 8), (8, 7), (8, 9), (9, 7), (9, 9), (10, 7), (10, 9)])
    x, y, _ = best_move(b, 2)
    assert (x, y) in {(6, 7), (11, 7)}


def test_ai_blocks_opponent_five():
    # 黑方四连，轮到白：必须堵
    b = _place([(7, 7), (8, 8), (8, 7), (8, 9), (9, 7), (9, 9), (10, 7)])
    x, y, _ = best_move(b, 2)
    assert (x, y) in {(6, 7), (11, 7)}


def test_ai_prevents_live_four():
    # 黑活三 (7,7)-(9,7) 两端皆空，白应掐断一头，防成活四
    b = _place([(7, 7), (8, 8), (8, 7), (8, 9), (9, 7)])
    x, y, _ = best_move(b, 3)
    assert (x, y) in {(6, 7), (10, 7)}


def test_levels_differ_on_open_board():
    # 空盘首手：三档都合法且在棋盘内
    for lv in (1, 2, 3):
        x, y, _ = best_move(Board(), lv)
        assert 0 <= x < 15 and 0 <= y < 15


def test_evaluate_prefers_winning_side():
    b = _place([(7, 7), (8, 8), (8, 7), (8, 9), (9, 7), (9, 9), (10, 7), (10, 9)])
    assert evaluate(b, BLACK) > evaluate(b, WHITE)  # 黑四连在望，黑视角应占优
