"""业务服务层：对局流程（创建 / 落子 / AI 步进 / 认输）。

路由层（api.py）只做 HTTP 编解码，所有规则与流程逻辑集中在这里，
便于单元测试直接调用（不依赖 Flask 请求上下文）。
"""
from gomoku import ai, db
from gomoku.config import MODES
from gomoku.engine import Board, RuleError, PLAYER_NAME


def load_board(g) -> Board:
    """按库中棋谱重建 Board 对象。"""
    b = Board()
    for m in g["moves"]:
        b.place(m["player"], m["x"], m["y"])
    return b


def state_of(g) -> dict:
    """对局记录 -> 前端 state 结构。"""
    return {
        "id": g["id"], "mode": g["mode"],
        "black_type": g["black_type"], "white_type": g["white_type"],
        "ai_level_black": g["ai_level_black"], "ai_level_white": g["ai_level_white"],
        "moves": g["moves"], "status": g["status"], "winner": g["winner"],
        "win_line": g["win_line"], "next": PLAYER_NAME[load_board(g).next_player()],
    }


def create_game(payload: dict, owner_id=None):
    """创建对局。返回 (state, None) 或 (None, 错误信息)。"""
    mode = payload.get("mode", "pvp")
    if mode not in MODES:
        return None, "mode 必须是 pvp/pve/ave"
    try:
        lb = int(payload.get("ai_level_black", 2))
        lw = int(payload.get("ai_level_white", 2))
    except (TypeError, ValueError):
        return None, "ai_level 必须是整数"
    if mode == "pvp":
        bt, wt = MODES["pvp"]
    elif mode == "pve":
        human_color = payload.get("human_color", "black")
        if human_color not in ("black", "white"):
            return None, "human_color 必须是 black/white"
        bt, wt = ("human", "ai") if human_color == "black" else ("ai", "human")
    else:
        bt, wt = MODES["ave"]
    gid = db.create_game(mode, bt, wt, lb, lw, owner_id=owner_id)
    return state_of(db.get_game(gid)), None


def _ai_move(g, b: Board):
    """让当前该走棋的 AI 方落子并落库。返回 {"player","x","y",...} 或 None。"""
    nxt = PLAYER_NAME[b.next_player()]
    level = g["ai_level_black"] if nxt == "black" else g["ai_level_white"]
    x, y, score = ai.best_move(b, level)
    res = b.place(nxt, x, y)
    db.append_move(g["id"], b.moves[-1])
    if res["over"]:
        db.finish_game(g["id"], res["winner"], res["win_line"])
    return {"player": nxt, "x": x, "y": y, "score": round(score),
            "over": res["over"], "winner": res["winner"]}


def do_move(gid: int, payload: dict):
    """人类落子；pve 模式下 AI 自动跟手。返回 (state, ai_reply, None) 或 (None, None, err)。"""
    g = db.get_game(gid)
    if not g:
        return None, None, "对局不存在"
    if g["status"] != "playing":
        return None, None, "对局已结束"
    b = load_board(g)
    try:
        res = b.place(payload.get("player") or PLAYER_NAME[b.next_player()],
                      int(payload["x"]), int(payload["y"]))
    except (RuleError, KeyError, TypeError, ValueError) as e:
        return None, None, str(e)
    db.append_move(gid, b.moves[-1])
    if res["over"]:
        db.finish_game(gid, res["winner"], res["win_line"])

    ai_reply = None
    g = db.get_game(gid)
    if not res["over"] and g["mode"] == "pve":
        nxt = PLAYER_NAME[b.next_player()]
        side_is_ai = (nxt == "black" and g["black_type"] == "ai") or \
                     (nxt == "white" and g["white_type"] == "ai")
        if side_is_ai:
            ai_reply = _ai_move(g, b)
    state = state_of(db.get_game(gid))
    if ai_reply:
        state["ai_reply"] = ai_reply
    return state, ai_reply, None


def ai_step(gid: int):
    """竞技场单步：AI 走一步。返回 (state, done, None) 或 (None, None, err)。"""
    g = db.get_game(gid)
    if not g:
        return None, None, "对局不存在"
    if g["status"] != "playing":
        return state_of(g), True, None
    b = load_board(g)
    reply = _ai_move(g, b)
    return state_of(db.get_game(gid)), bool(reply and reply.get("over")), None


def resign(gid: int):
    """当前行棋方认输。返回 (state, None) 或 (None, err)。"""
    g = db.get_game(gid)
    if not g:
        return None, "对局不存在"
    if g["status"] != "playing":
        return None, "对局已结束"
    b = load_board(g)
    winner = "white" if PLAYER_NAME[b.next_player()] == "black" else "black"
    db.finish_game(gid, winner, None)
    return state_of(db.get_game(gid)), None
