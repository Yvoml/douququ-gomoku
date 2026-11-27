"""战后复盘：启发式缺点分析 + 可选 LLM 增强解说。

思路：逐步重放棋谱，在每一步前后用评估函数计算局面分，
分值剧烈波动处即“胜负手/失误点”；统计双方失误，给出缺点分析。
"""
from gomoku.engine import Board, BLACK, WHITE
from gomoku import ai
from gomoku import llm


def _fmt_moves(board):
    out = []
    for m in board.moves:
        out.append(f"{m['n']}. {'黑' if m['player'] == 'black' else '白'} {Board.coord_name(m['x'], m['y'])}")
    return " ".join(out)


def analyze_game(moves, winner):
    """本地启发式复盘，返回 (markdown 文本, 结构化数据)。"""
    board = Board()
    events = []  # 每步的评估 swing
    prev_eval = 0  # 黑方视角
    for m in moves:
        p = BLACK if m["player"] == "black" else WHITE
        board.grid[m["y"]][m["x"]] = p
        ev_black = ai.evaluate(board, BLACK)
        swing = ev_black - prev_eval
        events.append({"n": m["n"], "player": m["player"],
                       "coord": Board.coord_name(m["x"], m["y"]),
                       "eval_black": ev_black, "swing": swing})
        prev_eval = ev_black

    # 失误判定：轮到己方落子后，己方视角评估反而大幅下跌 => 疑似失误
    blunders = {"black": [], "white": []}
    for i, e in enumerate(events):
        side = e["player"]
        sign = 1 if side == "black" else -1  # 己方视角
        gain = e["swing"] * sign
        if gain < -150_000:
            sev = "重大失误（可能直接送出胜机）"
        elif gain < -50_000:
            sev = "明显失误（让出主动权）"
        elif gain < -15_000:
            sev = "缓着（效率不足）"
        else:
            continue
        blunders[side].append({
            "n": e["n"], "coord": e["coord"], "severity": sev,
            "eval_after": e["eval_black"],
        })

    total = {"black": len(blunders["black"]), "white": len(blunders["white"])}
    loser = "white" if winner == "black" else "black"
    stats = {
        "moves": len(moves),
        "blunders": blunders,
        "counts": total,
        "key_moments": [e for e in events if abs(e["swing"]) > 100_000][:6],
    }

    lines = []
    lines.append(f"# 复盘报告（共 {len(moves)} 手）")
    if winner in ("black", "white"):
        lines.append(f"\n**结果**：{'黑胜' if winner == 'black' else '白胜'}")
    else:
        lines.append("\n**结果**：进行中（按当前局面复盘）")
    if total["black"] == total["white"]:
        lines.append(f"\n双方失误数相当（黑 {total['black']} / 白 {total['white']}）。")
    else:
        worse = "黑" if total["black"] > total["white"] else "白"
        lines.append(f"\n**失误统计**：黑 {total['black']} 次 / 白 {total['white']} 次，{worse}方失误更多，与败局走向一致。")

    for side, name in (("black", "黑方"), ("white", "白方")):
        if blunders[side]:
            lines.append(f"\n## {name}的缺点分析")
            for b in blunders[side][:5]:
                lines.append(f"- 第 {b['n']} 手 {b['coord']}：{b['severity']}")
            miss = blunders[side][0]
            lines.append(f"\n{name}最值得反思的是第 {miss['n']} 手 {miss['coord']}。"
                         f"建议：落子前先检查对手的冲四/活三点，优先做防守性评估。")

    if stats["key_moments"]:
        lines.append("\n## 胜负手")
        for e in stats["key_moments"]:
            lines.append(f"- 第 {e['n']} 手 {e['coord']}（{'黑' if e['player']=='black' else '白'}）：局面分变化 {round(e['swing']):+d}")

    # 败方建议（仅在对局已分胜负时给出）
    if winner in ("black", "white"):
        name = "黑方" if loser == "black" else "白方"
        lines.append(f"\n## 给{name}的改进建议")
        tips = {
            "black": "开局优先占据中心与斜线交叉点，中盘注意联结己方棋型而非单子游走。",
            "white": "执白后手要更早建立自己的棋型联动，避免一味跟随对手走棋。",
        }
        lines.append(f"- {tips[loser]}")
        lines.append(f"- 全局失误 {total[loser]} 次，其中开局 10 手内若出现失误，往往决定整局基调。")

    text = "\n".join(lines)
    return text, stats


def full_review(game):
    """先本地复盘，再尝试 LLM 增强。返回 dict。"""
    moves = game["moves"]
    winner = game.get("winner")
    text, stats = analyze_game(moves, winner)
    engine = "local"

    board = Board(moves)
    move_list = _fmt_moves(board)
    prompt = (
        "你是职业五子棋教练。下面是一局15路五子棋的棋谱（坐标如 H8 表示第8行第H列，1-15），"
        "以及程序计算出的失误点。请用中文写一段 300 字以内的复盘解说："
        "概括开局、中盘争夺、胜负手，并针对败方指出 2-3 条具体缺点与改进建议。"
        "不要逐手罗列。\n\n"
        f"对局结果：{winner or '未结束'}\n"
        f"棋谱：{move_list}\n"
        f"程序失误点：{ {k: [(b['n'], b['coord'], b['severity']) for b in v] for k, v in stats['blunders'].items()} }"
    )
    content, err = llm.chat([
        {"role": "system", "content": "你是一位严谨、专业的五子棋教练。"},
        {"role": "user", "content": prompt},
    ])
    if content:
        engine = "llm"
        text = text + "\n\n## AI 教练点评（LLM）\n\n" + content
    elif err:
        text += f"\n\n> （LLM 解说不可用：{err}，以上为本地启发式分析。）"

    return {"text": text, "stats": stats, "engine": engine}
