"""复盘模块单元测试：失误识别 / 错失机会 / 漏防胜点。"""
from gomoku.review import analyze_game


def _moves(seq):
    return [{"player": "black" if i % 2 == 0 else "white", "x": x, "y": y, "n": i + 1}
            for i, (x, y) in enumerate(seq)]


def test_analyze_basic_report():
    seq = [(7, 7), (8, 8), (8, 7), (8, 9), (9, 7), (9, 9), (10, 7), (10, 9), (11, 7)]
    text, stats = analyze_game(_moves(seq), "black")
    assert "复盘报告" in text
    assert stats["moves"] == len(seq)
    assert "counts" in stats and "missed" in stats


def test_missed_defense_of_five_point():
    # 第 9 手黑成五前，白第 8 手没有堵 (11,7) —— 应被记为「漏防胜点」失误
    seq = [(7, 7), (8, 8), (8, 7), (8, 9), (9, 7), (9, 9), (10, 7), (10, 9), (11, 7)]
    _, stats = analyze_game(_moves(seq), "black")
    white_blunders = [b for b in stats["blunders"].get("white", [])]
    assert any(b["severity"].startswith("漏防胜点") for b in white_blunders), \
        "白方漏堵成五点应被识别为漏防胜点"


def test_perfect_ai_game_has_no_blunders_for_winner():
    # 两边都按推荐走（L3），黑连胜负手不该出现"漏防成五"
    from gomoku.engine import Board
    from gomoku.ai import best_move
    b, res = Board(), {"over": False}
    while not res["over"] and len(b.moves) < 60:
        x, y, _ = best_move(b, 3)
        res = b.place("black" if len(b.moves) % 2 == 0 else "white", x, y)
    _, stats = analyze_game(b.moves, res["winner"])
    for side, blunders in stats["blunders"].items():
        for bl in blunders:
            assert bl["severity"] != "漏防胜点", f"{side} 不应在完美对局中漏防成五"
