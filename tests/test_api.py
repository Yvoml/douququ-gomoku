"""REST API 集成测试（Flask test client，走完整业务链路）。"""

WIN_SEQ = [(7, 7), (8, 8), (8, 7), (8, 9), (9, 7), (9, 9), (10, 7), (10, 10), (11, 7)]


def _play(client, moves, mode="pvp"):
    """创建 pvp 对局并按坐标序列落子，返回 (game_id, 最后响应)。"""
    r = client.post("/api/games", json={"mode": mode}).get_json()
    gid = r["state"]["id"]
    last = None
    for x, y in moves:
        last = client.post(f"/api/games/{gid}/move", json={"x": x, "y": y})
    return gid, last


def test_health(client):
    assert client.get("/api/health").get_json() == {"ok": True}


def test_create_and_state(client):
    r = client.post("/api/games", json={"mode": "pve", "ai_level_white": 2})
    assert r.status_code == 201
    s = r.get_json()["state"]
    assert s["mode"] == "pve" and s["black_type"] == "human" and s["white_type"] == "ai"
    assert s["next"] == "black" and s["status"] == "playing"


def test_create_invalid_mode(client):
    assert client.post("/api/games", json={"mode": "xxx"}).status_code == 400


def test_move_and_ai_reply(client):
    r = client.post("/api/games", json={"mode": "pve", "ai_level_white": 1}).get_json()
    gid = r["state"]["id"]
    r = client.post(f"/api/games/{gid}/move", json={"x": 7, "y": 7})
    assert r.status_code == 200
    s = r.get_json()["state"]
    assert len(s["moves"]) == 2, "人机模式：人落一手 AI 应跟一手"
    assert s["ai_reply"] and s["ai_reply"]["player"] == "white"


def test_move_validation(client):
    gid, _ = _play(client, [(7, 7)])
    r = client.post(f"/api/games/{gid}/move", json={"x": 7, "y": 7})
    assert r.status_code == 400, "重复落子应被拒绝"
    r = client.post(f"/api/games/{gid}/move", json={"x": -1, "y": 0})
    assert r.status_code == 400, "越界应被拒绝"


def test_full_game_and_win(client):
    gid, last = _play(client, WIN_SEQ)
    s = last.get_json()["state"]
    assert s["status"] == "finished" and s["winner"] == "black"
    assert s["win_line"] and len(s["win_line"]) == 5
    r = client.post(f"/api/games/{gid}/move", json={"x": 0, "y": 0})
    assert r.status_code == 400, "结束后不能再落子"


def test_analysis_and_review_flow(client):
    gid, _ = _play(client, WIN_SEQ[:7])
    a = client.get(f"/api/games/{gid}/analysis")
    assert a.status_code == 200 and "result" in a.get_json()
    gid2, _ = _play(client, WIN_SEQ)
    rv = client.post(f"/api/games/{gid2}/review")
    assert rv.status_code == 200
    body = rv.get_json()["review"]
    assert "复盘报告" in body["content"]
    assert client.get(f"/api/games/{gid2}/review").get_json()["review"]["game_id"] == gid2


def test_review_needs_five_moves(client):
    gid, _ = _play(client, [(7, 7), (8, 8)])
    assert client.post(f"/api/games/{gid}/review").status_code == 400


def test_export_three_formats(client):
    gid, _ = _play(client, WIN_SEQ)
    for fmt, marker in (("sgf", "(;"), ("json", '"game_id"'), ("txt", "棋谱")):
        r = client.get(f"/api/games/{gid}/export?format={fmt}")
        assert r.status_code == 200 and marker in r.get_data(as_text=True)


def test_export_invalid_format(client):
    gid, _ = _play(client, [(7, 7)])
    assert client.get(f"/api/games/{gid}/export?format=pdf").status_code == 400


def test_ai_step_arena(client):
    r = client.post("/api/games", json={"mode": "ave", "ai_level_black": 1, "ai_level_white": 1})
    gid = r.get_json()["state"]["id"]
    step = client.post(f"/api/games/{gid}/ai_step")
    assert step.status_code == 200
    s = step.get_json()["state"]
    assert len(s["moves"]) == 1


def test_resign(client):
    gid, _ = _play(client, [(7, 7)])
    # 一手后轮到白方行棋，白认输 => 黑胜
    r = client.post(f"/api/games/{gid}/resign")
    s = r.get_json()["state"]
    assert s["status"] == "finished" and s["winner"] == "black"


def test_llm_config_roundtrip_and_mask(client):
    r = client.post("/api/llm/config",
                    json={"base_url": "https://api.test/v1", "api_key": "sk-secret-123456", "model": "m1"})
    assert r.status_code == 200
    cfg = client.get("/api/llm/config").get_json()["config"]
    assert cfg["model"] == "m1"
    assert cfg["api_key"].startswith("sk-sec") and "..." in cfg["api_key"]
    assert "123456" not in cfg["api_key"], "API Key 必须脱敏返回"


def test_404_for_missing_game(client):
    assert client.get("/api/games/99999").status_code == 404
    assert client.post("/api/games/99999/move", json={"x": 0, "y": 0}).status_code == 404
