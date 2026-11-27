"""电子斗蛐蛐 · 五子棋竞技场 — Flask 后端入口。

API 一览：
  POST /api/games                  创建对局 (mode: pvp/pve/ave)
  GET  /api/games                  对局列表
  GET  /api/games/<id>             对局状态
  POST /api/games/<id>/move        人类落子（pve 下 AI 自动跟手）
  POST /api/games/<id>/ai_step     AI 走一步（竞技场循环调用）
  GET  /api/games/<id>/analysis    当前局面分析
  POST /api/games/<id>/review      生成战后复盘
  GET  /api/games/<id>/review      已保存的复盘
  GET  /api/games/<id>/export      棋谱导出 (format=sgf/json/txt)
  GET|POST /api/llm/config         LLM 接入配置
"""
import json
from flask import Flask, jsonify, request, send_from_directory, Response

from gomoku import db, ai, review, export, llm
from gomoku.engine import Board, RuleError, PLAYER_NAME

app = Flask(__name__, static_folder="static", static_url_path="/static")


def _load_board(g):
    b = Board()
    for m in g["moves"]:
        b.place(m["player"], m["x"], m["y"])
    return b


def _state(g):
    b = _load_board(g)
    nxt = PLAYER_NAME[b.next_player()]
    return {
        "id": g["id"], "mode": g["mode"],
        "black_type": g["black_type"], "white_type": g["white_type"],
        "ai_level_black": g["ai_level_black"], "ai_level_white": g["ai_level_white"],
        "moves": g["moves"], "status": g["status"], "winner": g["winner"],
        "win_line": g["win_line"], "next": nxt,
    }


@app.get("/")
def index():
    return send_from_directory("static", "index.html")


@app.get("/api/health")
def health():
    return jsonify(ok=True)


@app.post("/api/games")
def create_game():
    d = request.get_json(force=True)
    mode = d.get("mode", "pvp")
    if mode not in ("pvp", "pve", "ave"):
        return jsonify(error="mode 必须是 pvp/pve/ave"), 400
    lb = int(d.get("ai_level_black", 2))
    lw = int(d.get("ai_level_white", 2))
    if mode == "pvp":
        bt, wt = "human", "human"
    elif mode == "pve":
        human_color = d.get("human_color", "black")
        bt, wt = ("human", "ai") if human_color == "black" else ("ai", "human")
    else:
        bt, wt = "ai", "ai"
    gid = db.create_game(mode, bt, wt, lb, lw)
    return jsonify(state=_state(db.get_game(gid))), 201


@app.get("/api/games")
def list_games():
    return jsonify(games=db.list_games())


@app.get("/api/games/<int:gid>")
def get_game(gid):
    g = db.get_game(gid)
    if not g:
        return jsonify(error="对局不存在"), 404
    return jsonify(state=_state(g))


@app.post("/api/games/<int:gid>/move")
def move(gid):
    g = db.get_game(gid)
    if not g:
        return jsonify(error="对局不存在"), 404
    if g["status"] != "playing":
        return jsonify(error="对局已结束"), 400
    d = request.get_json(force=True)
    b = _load_board(g)
    try:
        res = b.place(d.get("player") or PLAYER_NAME[b.next_player()],
                      int(d["x"]), int(d["y"]))
    except (RuleError, KeyError, TypeError, ValueError) as e:
        return jsonify(error=str(e)), 400
    db.append_move(gid, b.moves[-1])
    if res["over"]:
        db.finish_game(gid, res["winner"], res["win_line"])
    g = db.get_game(gid)

    # pve：人落子后 AI 自动跟手
    ai_reply = None
    if not res["over"] and g["mode"] == "pve":
        nxt = PLAYER_NAME[b.next_player()]
        side_is_ai = (nxt == "black" and g["black_type"] == "ai") or \
                     (nxt == "white" and g["white_type"] == "ai")
        if side_is_ai:
            ai_reply = _do_ai_move(g, b)
    g = db.get_game(gid)
    state = _state(g)
    if ai_reply:
        state["ai_reply"] = ai_reply
    return jsonify(state=state)


def _do_ai_move(g, b):
    """按对局配置让当前手 AI 走一步并落库。返回 {"player","x","y"} 或 None。"""
    nxt = PLAYER_NAME[b.next_player()]
    level = g["ai_level_black"] if nxt == "black" else g["ai_level_white"]
    x, y, score = ai.best_move(b, level)
    res = b.place(nxt, x, y)
    db.append_move(g["id"], b.moves[-1])
    if res["over"]:
        db.finish_game(g["id"], res["winner"], res["win_line"])
    return {"player": nxt, "x": x, "y": y, "score": round(score), "over": res["over"],
            "winner": res["winner"]}


@app.post("/api/games/<int:gid>/ai_step")
def ai_step(gid):
    """竞技场单步：让当前该走棋的 AI 走一步。"""
    g = db.get_game(gid)
    if not g:
        return jsonify(error="对局不存在"), 404
    if g["status"] != "playing":
        return jsonify(state=_state(g), done=True)
    b = _load_board(g)
    reply = _do_ai_move(g, b)
    return jsonify(state=_state(db.get_game(gid)),
                   done=bool(reply and reply.get("over")))


@app.post("/api/games/<int:gid>/resign")
def resign(gid):
    g = db.get_game(gid)
    if not g:
        return jsonify(error="对局不存在"), 404
    if g["status"] != "playing":
        return jsonify(error="对局已结束"), 400
    winner = "white" if g["next"] == "black" else "black"
    db.finish_game(gid, winner, None)
    return jsonify(state=_state(db.get_game(gid)))


@app.get("/api/games/<int:gid>/analysis")
def analysis(gid):
    g = db.get_game(gid)
    if not g:
        return jsonify(error="对局不存在"), 404
    if g["status"] != "playing":
        return jsonify(error="对局已结束"), 400
    b = _load_board(g)
    return jsonify(result=ai.analyze_position(b))


@app.post("/api/games/<int:gid>/review")
def make_review(gid):
    g = db.get_game(gid)
    if not g:
        return jsonify(error="对局不存在"), 404
    if len(g["moves"]) < 5:
        return jsonify(error="对局步数太少，无法复盘"), 400
    r = review.full_review(g)
    db.save_review(gid, r["text"], r["stats"], r["engine"])
    saved = db.get_review(gid)
    return jsonify(review=saved)


@app.get("/api/games/<int:gid>/review")
def get_review(gid):
    r = db.get_review(gid)
    return jsonify(review=r) if r else (jsonify(review=None), 404)


@app.get("/api/games/<int:gid>/export")
def do_export(gid):
    g = db.get_game(gid)
    if not g:
        return jsonify(error="对局不存在"), 404
    fmt = request.args.get("format", "sgf")
    fname = f"douququ-game{gid}.{fmt}"
    mime = {"sgf": "application/x-go-sgf", "json": "application/json",
            "txt": "text/plain"}[fmt]
    fn = {"sgf": export.export_sgf, "json": export.export_json,
          "txt": export.export_text}[fmt]
    return Response(fn(g), mimetype=mime + "; charset=utf-8",
                    headers={"Content-Disposition": f"attachment; filename={fname}"})


@app.route("/api/llm/config", methods=["GET", "POST"])
def llm_config():
    if request.method == "POST":
        d = request.get_json(force=True)
        for k in ("base_url", "api_key", "model"):
            if not d.get(k):
                return jsonify(error=f"缺少 {k}"), 400
        db.set_llm_config(d["base_url"], d["api_key"], d["model"])
        return jsonify(ok=True)
    cfg = db.get_llm_config()
    if cfg:
        cfg["api_key"] = cfg["api_key"][:6] + "..." if cfg.get("api_key") else None
    return jsonify(config=cfg)


if __name__ == "__main__":
    import os
    db.init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
