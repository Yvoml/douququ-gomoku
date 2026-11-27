"""棋谱导出单元测试：SGF / JSON / TXT 三格式内容校验。"""
from gomoku.export import export_sgf, export_json, export_text


def _game():
    seq = [(7, 7), (8, 8), (8, 7), (8, 9), (9, 7), (9, 9), (10, 7), (10, 9), (11, 7)]
    return {
        "id": 42, "mode": "ave", "black_type": "ai", "white_type": "ai",
        "ai_level_black": 3, "ai_level_white": 2,
        "status": "finished", "winner": "black", "win_line": [[7, 7], [8, 7], [9, 7], [10, 7], [11, 7]],
        "created_at": 1700000000, "ended_at": 1700000600,
        "moves": [{"player": "black" if i % 2 == 0 else "white", "x": x, "y": y, "n": i + 1}
                  for i, (x, y) in enumerate(seq)],
    }


def test_sgf_contains_moves_and_result():
    sgf = export_sgf(_game())
    assert sgf.startswith("(;")
    assert "RE[B" in sgf
    assert ";B[" in sgf and ";W[" in sgf  # 黑白落子节点存在


def test_json_is_valid_structure():
    import json
    data = json.loads(export_json(_game()))
    assert data["game_id"] == 42
    assert len(data["moves"]) == 9
    assert "black" in data["result"]


def test_txt_human_readable():
    txt = export_text(_game())
    assert "棋谱" in txt
    assert "H8" in txt and "黑方" in txt
