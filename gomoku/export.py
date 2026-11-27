"""棋谱导出：SGF（棋谱通用格式）/ JSON / 人类可读文本。"""
from gomoku.engine import Board, SIZE


def export_sgf(game):
    b = Board(game["moves"])
    size = SIZE
    parts = [f"(;GM[1]FF[4]SZ[{size}]DT[{__import__('time').strftime('%Y-%m-%d', __import__('time').localtime(game['created_at']))}]"]
    ev = []
    if game.get("winner") == "black":
        ev = ["RE[B+R]"]
    elif game.get("winner") == "white":
        ev = ["RE[W+R]"]
    elif game.get("winner") == "draw":
        ev = ["RE[0]"]
    parts[0] = "(;GM[1]FF[4]SZ[%d]%sPB[黑方]PW[白方]%s" % (
        size, "".join(ev), "" )
    node = []
    for m in game["moves"]:
        c = Board.sgf_coord(m["x"], m["y"])
        node.append(f";{'B' if m['player'] == 'black' else 'W'}[{c}]")
    parts.append("".join(node))
    parts.append(")")
    return "\n".join(parts)


def export_json(game):
    import json
    payload = {
        "game_id": game["id"],
        "mode": game["mode"],
        "black_type": game["black_type"],
        "white_type": game["white_type"],
        "ai_level_black": game["ai_level_black"],
        "ai_level_white": game["ai_level_white"],
        "board_size": SIZE,
        "result": game["winner"] or "playing",
        "win_line": game.get("win_line"),
        "moves": game["moves"],
        "created_at": game["created_at"],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _side_desc(t, lv):
    return "人类" if t == "human" else f"AI(难度{lv})"


def export_text(game):
    b = Board(game["moves"])
    mode_name = {"pvp": "双人对战", "pve": "人机对战", "ave": "AI 对战"}.get(game["mode"], game["mode"])
    lines = [
        "═══════════════════════════",
        "  电子斗蛐蛐 · 五子棋棋谱",
        "═══════════════════════════",
        f"对局 #{game['id']}   模式：{mode_name}",
        f"黑方：{_side_desc(game['black_type'], game['ai_level_black'])}",
        f"白方：{_side_desc(game['white_type'], game['ai_level_white'])}",
    ]
    w = {"black": "黑方胜", "white": "白方胜", "draw": "和棋"}.get(game["winner"], "进行中")
    lines.append(f"结果：{w}（共 {len(game['moves'])} 手）")
    lines.append("")
    for m in game["moves"]:
        lines.append(f"{m['n']:>3}. {'●黑' if m['player'] == 'black' else '○白'}  {Board.coord_name(m['x'], m['y'])}")
    if game.get("win_line"):
        wl = ", ".join(Board.coord_name(x, y) for x, y in game["win_line"])
        lines.append("")
        lines.append(f"制胜连珠：{wl}")
    return "\n".join(lines)
