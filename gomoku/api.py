"""HTTP API 层：create_app 工厂 + 路由注册。

路由只做请求编解码与状态码映射，业务逻辑在 service.py，
数据访问在 db.py。测试可用 create_app() 直接构建应用实例。
"""
from flask import Flask, jsonify, request, send_from_directory, Response

from gomoku import db, service, ai, review, export
from gomoku.config import STATIC_DIR

EXPORT_META = {   # format -> (mimetype, 导出函数)
    "sgf": ("application/x-go-sgf", export.export_sgf),
    "json": ("application/json", export.export_json),
    "txt": ("text/plain", export.export_text),
}


def create_app() -> Flask:
    app = Flask(__name__, static_folder=STATIC_DIR, static_url_path="/static")
    register_routes(app)
    return app


def register_routes(app: Flask):
    @app.get("/")
    def index():
        return send_from_directory(STATIC_DIR, "index.html")

    @app.get("/api/health")
    def health():
        return jsonify(ok=True)

    @app.post("/api/games")
    def create_game():
        state, err = service.create_game(request.get_json(force=True))
        return (jsonify(error=err), 400) if err else (jsonify(state=state), 201)

    @app.get("/api/games")
    def list_games():
        return jsonify(games=db.list_games())

    @app.get("/api/games/<int:gid>")
    def get_game(gid):
        g = db.get_game(gid)
        return (jsonify(error="对局不存在"), 404) if not g else jsonify(state=service.state_of(g))

    @app.post("/api/games/<int:gid>/move")
    def move(gid):
        state, _, err = service.do_move(gid, request.get_json(force=True))
        return (jsonify(error=err), 404 if err == "对局不存在" else 400) if err else jsonify(state=state)

    @app.post("/api/games/<int:gid>/ai_step")
    def ai_step(gid):
        state, done, err = service.ai_step(gid)
        return (jsonify(error=err), 404) if err else jsonify(state=state, done=done)

    @app.post("/api/games/<int:gid>/resign")
    def resign(gid):
        state, err = service.resign(gid)
        return (jsonify(error=err), 404 if err == "对局不存在" else 400) if err else jsonify(state=state)

    @app.get("/api/games/<int:gid>/analysis")
    def analysis(gid):
        g = db.get_game(gid)
        if not g:
            return jsonify(error="对局不存在"), 404
        if g["status"] != "playing":
            return jsonify(error="对局已结束"), 400
        return jsonify(result=ai.analyze_position(service.load_board(g)))

    @app.post("/api/games/<int:gid>/review")
    def make_review(gid):
        g = db.get_game(gid)
        if not g:
            return jsonify(error="对局不存在"), 404
        if len(g["moves"]) < 5:
            return jsonify(error="对局步数太少，无法复盘"), 400
        r = review.full_review(g)
        db.save_review(gid, r["text"], r["stats"], r["engine"])
        return jsonify(review=db.get_review(gid))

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
        if fmt not in EXPORT_META:
            return jsonify(error="format 必须是 sgf/json/txt"), 400
        mime, fn = EXPORT_META[fmt]
        fname = f"douququ-game{gid}.{fmt}"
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
        if cfg and cfg.get("api_key"):
            cfg["api_key"] = cfg["api_key"][:6] + "..."   # 脱敏
        return jsonify(config=cfg)
