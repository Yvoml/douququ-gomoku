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


def _winning_points(board, p):
    """对手当前可直接成五的点。"""
    from gomoku.ai import SCORES
    pts = []
    for x, y in ai.candidates(board, limit=30):
        if ai._point_score(board, x, y, p) >= SCORES["five"]:
            pts.append((x, y))
    return pts


def analyze_game(moves, winner):
    """本地启发式复盘，返回 (markdown 文本, 结构化数据)。"""
    board = Board()
    events = []  # 每步的评估 swing
    missed = {"black": [], "white": []}  # 错失更优着法
    agree = {"black": 0, "white": 0}     # 与 AI 推荐一致的手数
    side_moves = {"black": 0, "white": 0}
    missed_defense = []                  # 漏防对手胜点
    prev_eval = 0  # 黑方视角
    for m in moves:
        p = BLACK if m["player"] == "black" else WHITE
        opp = WHITE if p == BLACK else BLACK
        # 落子前：对手是否已有可直接成五的点？本手是否去堵？
        threats = _winning_points(board, opp)
        if threats and (m["x"], m["y"]) not in threats:
            missed_defense.append({"n": m["n"], "player": m["player"],
                                   "coord": Board.coord_name(m["x"], m["y"]),
                                   "threat": Board.coord_name(*threats[0])})
        # 落子前：对比 AI 推荐点与实战点（同步走棋前局面）
        sx, sy, _ = ai.quick_suggest(board)
        best_coord = Board.coord_name(sx, sy)
        board.grid[m["y"]][m["x"]] = p
        board.moves.append({"player": m["player"], "x": m["x"], "y": m["y"], "n": m["n"]})
        if board._win_line(m["x"], m["y"], p) and missed_defense and missed_defense[-1]["n"] == m["n"]:
            missed_defense.pop()  # 本手直接成五，防守问题不再成立
        ev_black = ai.evaluate(board, BLACK)
        swing = ev_black - prev_eval
        events.append({"n": m["n"], "player": m["player"],
                       "coord": Board.coord_name(m["x"], m["y"]),
                       "eval_black": ev_black, "swing": swing})
        prev_eval = ev_black
        # 实战着法与推荐点不同且差距显著 => 记录为可改进点
        side_moves[m["player"]] += 1
        if (sx, sy) == (m["x"], m["y"]):
            agree[m["player"]] += 1
        else:
            played = ai._point_score(board, m["x"], m["y"], p)
            best = ai._point_score(board, sx, sy, p)
            if best - played > 20_000:
                missed[m["player"]].append({
                    "n": m["n"], "played": Board.coord_name(m["x"], m["y"]),
                    "best": best_coord, "gap": round(best - played),
                })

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

    # 合并漏防胜点
    for md in missed_defense:
        blunders[md["player"]].append({
            "n": md["n"], "coord": md["coord"],
            "severity": f"漏防胜点（对手 {md['threat']} 可直接成五）",
            "eval_after": None,
        })
    for side in ("black", "white"):
        blunders[side].sort(key=lambda b: b["n"])

    total = {"black": len(blunders["black"]), "white": len(blunders["white"])}
    loser = "white" if winner == "black" else "black"
    stats = {
        "moves": len(moves),
        "blunders": blunders,
        "counts": total,
        "missed": missed,
        "agreement": {
            k: round(agree[k] / side_moves[k], 3) if side_moves[k] else None
            for k in ("black", "white")
        },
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

    if missed["black"] or missed["white"]:
        lines.append("\n## 错失的机会（推荐着法对比）")
        for side, name in (("black", "黑方"), ("white", "白方")):
            for mm in missed[side][:3]:
                lines.append(f"- {name}第 {mm['n']} 手走了 {mm['played']}，AI 推荐 {mm['best']}")
        lines.append("\n这类着法未必立刻输棋，但会浪费先手效率，是水平提升的关键切入点。")

    lines.append("\n## 着法质量（与 AI 推荐一致率）")
    for side, name in (("black", "黑方"), ("white", "白方")):
        if side_moves[side]:
            rate = stats["agreement"][side]
            lines.append(f"- {name}：{round(rate * 100)}%（{agree[side]}/{side_moves[side]} 手与推荐点一致）")
    low = min(("black", "white"), key=lambda k: stats["agreement"][k] if stats["agreement"][k] is not None else 2)
    lines.append(f"\n一致率较低的一方（{'黑方' if low == 'black' else '白方'}）在大局观与棋型选择上仍有提升空间："
                 "建议多练习「先看对手威胁、再看自己进攻」的次序。")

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
