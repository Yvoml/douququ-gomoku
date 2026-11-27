"""本地 AI agent：棋型评估 + 迭代加深 alpha-beta + Zobrist 置换表 + VCF 连续冲四杀棋。

三档难度：
  1 入门(贪心一步) / 2 进阶(迭代加深至深度3) / 3 大师(战术层+VCF+迭代加深至深度6)。
"""
import time
import random

from gomoku.engine import SIZE, EMPTY, BLACK, WHITE

# 棋型分值
SCORES = {
    "five": 10_000_000,
    "live_four": 1_000_000,
    "rush_four": 100_000,
    "live_three": 50_000,
    "sleep_three": 5_000,
    "live_two": 2_000,
    "sleep_two": 300,
}

WIN = 10 ** 9          # 搜索中的必胜分
INF = 10 ** 18

# ---------------- Zobrist 哈希与置换表 ----------------
random.seed(20240501)   # 固定种子保证可复现
_ZOBRIST = {
    (x, y): (random.getrandbits(64), random.getrandbits(64))
    for y in range(SIZE) for x in range(SIZE)
}
# flag: 0=精确值 1=下界(alpha 剪枝) 2=上界(beta 剪枝)
_TT = {}   # hash -> (depth, flag, score)


def _piece_zobrist(player):
    return _ZOBRIST if False else None   # placeholder, unused


def _hash_move(h, x, y, player):
    """增量更新局面哈希。"""
    z = _ZOBRIST[(x, y)]
    return h ^ (z[0] if player == BLACK else z[1])


def board_hash(board):
    h = 0
    for m in board.moves:
        h = _hash_move(h, m["x"], m["y"], BLACK if m["player"] == "black" else WHITE)
    return h


def _line_score(cells, player):
    """对一条线段打分，只统计 player 的棋型（1=黑 2=白 0=空 -1=边界）。"""
    s = 0
    n = len(cells)
    i = 0
    while i < n:
        if cells[i] == player:
            j = i
            while j < n and cells[j] == player:
                j += 1
            cnt = j - i
            left = cells[i - 1] if i > 0 else -1
            right = cells[j] if j < n else -1
            l_open = left == 0
            r_open = right == 0
            if cnt >= 5:
                s += SCORES["five"]
            elif cnt == 4:
                if l_open and r_open:
                    s += SCORES["live_four"]
                elif l_open or r_open:
                    s += SCORES["rush_four"]
            elif cnt == 3:
                if l_open and r_open:
                    s += SCORES["live_three"]
                elif l_open or r_open:
                    s += SCORES["sleep_three"]
            elif cnt == 2:
                if l_open and r_open:
                    s += SCORES["live_two"]
                elif l_open or r_open:
                    s += SCORES["sleep_two"]
            i = j
        else:
            i += 1
    return s


def _all_lines(board):
    """生成棋盘上所有长度>=5的直线（横/竖/两斜）。"""
    lines = []
    for y in range(SIZE):
        lines.append([board.at(x, y) for x in range(SIZE)])
    for x in range(SIZE):
        lines.append([board.at(x, y) for y in range(SIZE)])
    for k in range(-SIZE + 1, SIZE):  # 主对角 (x=y+k)
        cells = []
        for y in range(SIZE):
            x = y + k
            if 0 <= x < SIZE:
                cells.append(board.at(x, y))
        if len(cells) >= 5:
            lines.append(cells)
    for k in range(0, 2 * SIZE - 1):  # 反对角 (x+y=k)
        cells = []
        for y in range(SIZE):
            x = k - y
            if 0 <= x < SIZE:
                cells.append(board.at(x, y))
        if len(cells) >= 5:
            lines.append(cells)
    return lines


def evaluate(board, player):
    """全局评估：player 视角分值（双方分别计分，再做差）。"""
    opp = WHITE if player == BLACK else BLACK
    my = opp_s = 0
    for cells in _all_lines(board):
        my += _line_score(cells, player)
        opp_s += _line_score(cells, opp)
    return my - opp_s * 1.1  # 略偏重防守对手


def candidates(board, radius=2, limit=20):
    """候选落子点：已有棋子附近的空位，按启发分排序取前 limit 个。"""
    occupied = [(m["x"], m["y"]) for m in board.moves]
    if not occupied:
        c = SIZE // 2
        return [(c, c)]
    cand = set()
    for cx, cy in occupied:
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                x, y = cx + dx, cy + dy
                if 0 <= x < SIZE and 0 <= y < SIZE and board.grid[y][x] == EMPTY:
                    cand.add((x, y))
    scored = []
    p = board.next_player()
    for x, y in cand:
        quick = _point_score(board, x, y, p) + _point_score(board, x, y, BLACK if p == WHITE else WHITE)
        scored.append((quick, x, y))
    scored.sort(reverse=True)
    return [(x, y) for _, x, y in scored[:limit]]


def _point_score(board, x, y, player):
    """假设 player 在 (x,y) 落子后，经过该点的4条线的即时分值（用于排序/贪心）。"""
    saved = board.grid[y][x]
    board.grid[y][x] = player
    s = 0
    for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
        cells = []
        for i in range(-4, 5):
            cells.append(board.at(x + dx * i, y + dy * i))
        s += _line_score(cells, player)
    board.grid[y][x] = saved
    return s


def _make(board, x, y, p):
    """搜索用快速落子（跳过规则校验）。返回是否直接取胜。"""
    board.grid[y][x] = p
    board.moves.append({"player": "black" if p == BLACK else "white", "x": x, "y": y})
    return board._win_line(x, y, p) is not None


def _unmake(board, x, y):
    board.moves.pop()
    board.grid[y][x] = EMPTY


def _minimax(board, depth, alpha, beta, maximizing, ai_player, h, deadline):
    """alpha-beta 搜索 + 置换表。h 为当前局面 Zobrist 哈希。"""
    if time.time() > deadline:
        return evaluate(board, ai_player)

    entry = _TT.get(h)
    if entry is not None and entry[0] >= depth:
        d, flag, v = entry
        if flag == 0:
            return v
        if flag == 1 and v >= beta:
            return v
        if flag == 2 and v <= alpha:
            return v

    if depth == 0 or board.is_full():
        return evaluate(board, ai_player)

    orig_alpha, orig_beta = alpha, beta
    cur = board.next_player()
    best = -INF if maximizing else INF
    for x, y in candidates(board):
        won = _make(board, x, y, cur)
        nh = _hash_move(h, x, y, cur)
        if won:
            score = WIN + depth          # 越早赢越好
        else:
            score = _minimax(board, depth - 1, alpha, beta, not maximizing, ai_player, nh, deadline)
        _unmake(board, x, y)
        if maximizing:
            if score > best:
                best = score
            alpha = max(alpha, best)
        else:
            if score < best:
                best = score
            beta = min(beta, best)
        if beta <= alpha:
            break

    # 写入置换表
    if best <= orig_alpha:
        flag = 2
    elif best >= orig_beta:
        flag = 1
    else:
        flag = 0
    _TT[h] = (depth, flag, best)
    return best


def _five_points(board, p):
    """p 当前可直接成五的点。"""
    pts = []
    for x, y in candidates(board, limit=30):
        if _point_score(board, x, y, p) >= SCORES["five"]:
            pts.append((x, y))
    return pts


def _four_points(board, p):
    """p 落子后形成冲四/活四的点（落子后对手必须应对）。"""
    pts = []
    for x, y in candidates(board, limit=30):
        if SCORES["rush_four"] <= _point_score(board, x, y, p) < SCORES["five"]:
            pts.append((x, y))
    return pts


def _live_four_points(board, p):
    """p 落子后能形成活四（两个成五点，对手堵不住）的点。"""
    return [xy for xy in _four_points(board, p)
            if _point_score(board, xy[0], xy[1], p) >= SCORES["live_four"]]


def vcf(board, attacker, max_depth=8, deadline=None):
    """VCF：连续冲四强制杀棋搜索（每一手都是冲四，对手被迫堵）。

    返回杀棋首步 (x, y) 或 None。冲四为强制着法，分支极小，可深搜。
    """
    opp = WHITE if attacker == BLACK else BLACK

    def rec(depth):
        if deadline is not None and time.time() > deadline:
            return None
        # 1) 直接成五 -> 杀
        for x, y in candidates(board, limit=30):
            if _point_score(board, x, y, attacker) >= SCORES["five"]:
                return (x, y)
        if depth <= 0:
            return None
        # 2) 每个冲四点：落子 -> 对手被迫堵我方五点 -> 递归
        for x, y in candidates(board, limit=30):
            ps = _point_score(board, x, y, attacker)
            if not (SCORES["rush_four"] <= ps < SCORES["five"]):
                continue
            _make(board, x, y, attacker)
            must_block = _five_points(board, attacker)   # 对手必须堵的点
            success = False
            if must_block:
                success = True
                for bx, by in must_block[:2]:
                    if board.grid[by][bx] != EMPTY:
                        continue
                    _make(board, bx, by, opp)
                    r = rec(depth - 1)
                    _unmake(board, bx, by)
                    if not r:
                        success = False
                        break
            _unmake(board, x, y)
            if success:
                return (x, y)
        return None

    return rec(max_depth)


def best_move(board, level=2):
    """AI agent 决策入口。返回 (x, y, 评估分)。

    决策顺序：
      0. 战术层：立即成五 / 必堵成五 / 制造活四 / 防守活四点
      1. (level>=3) VCF 连续冲四杀棋
      2. 迭代加深 alpha-beta（置换表加速，带时间预算）
    """
    p = board.next_player()
    opp = WHITE if p == BLACK else BLACK
    moves = candidates(board, limit=12 if level >= 3 else 20)
    if not moves:
        c = SIZE // 2
        return (c, c, 0)

    if level >= 2:
        # ---- 战术层（强制着法）----
        for x, y in moves:
            if _point_score(board, x, y, p) >= SCORES["five"]:
                return (x, y, SCORES["five"])          # 1. 立即取胜
        opp_fives = _five_points(board, opp)
        if opp_fives:
            x, y = max(opp_fives, key=lambda xy: _point_score(board, xy[0], xy[1], p))
            return (x, y, -SCORES["five"])             # 2. 被迫堵五
        for x, y in moves:
            if SCORES["live_four"] <= _point_score(board, x, y, p) < SCORES["five"]:
                return (x, y, SCORES["live_four"])     # 3. 制造活四
        opp_l4 = _live_four_points(board, opp)
        if opp_l4:
            x, y = max(opp_l4, key=lambda xy: _point_score(board, xy[0], xy[1], p))
            return (x, y, -SCORES["live_four"])        # 4. 防守活四点

    if level <= 1:  # 入门：纯贪心一步
        scored = [(_point_score(board, x, y, p) + 0.9 * _point_score(
            board, x, y, BLACK if p == WHITE else WHITE), x, y) for x, y in moves]
        scored.sort(reverse=True)
        s, x, y = scored[0]
        return (x, y, s)

    # ---- (level>=3) VCF 杀棋 ----
    if level >= 3:
        budget = {2: 0.6, 3: 2.5}.get(level, 0.6)
        deadline = time.time() + budget * 0.4
        first = vcf(board, p, max_depth=8, deadline=deadline)
        if first:
            return (first[0], first[1], SCORES["five"] * 0.9)

    # ---- 迭代加深 alpha-beta ----
    max_depth = {2: 3, 3: 6}.get(level, 2)
    budget = {2: 0.6, 3: 2.5}.get(level, 0.6)
    deadline = time.time() + budget
    _TT.clear()
    h0 = board_hash(board)

    best, bx, by = -INF, moves[0][0], moves[0][1]
    for depth in range(2, max_depth + 1):
        round_moves = []
        alpha, beta = -INF, INF
        round_best, rx, ry = -INF, moves[0][0], moves[0][1]
        for x, y in moves:
            won = _make(board, x, y, p)
            if won:
                score = WIN + depth
            else:
                score = _minimax(board, depth - 1, alpha, beta, False, p,
                                 _hash_move(h0, x, y, p), deadline)
            _unmake(board, x, y)
            round_moves.append((score, x, y))
            if score > round_best:
                round_best, rx, ry = score, x, y
            alpha = max(alpha, round_best)
            if time.time() > deadline:
                break
        best, bx, by = round_best, rx, ry
        # 按本轮分值排序，加速下一层剪枝
        round_moves.sort(reverse=True)
        moves = [(x, y) for _, x, y in round_moves]
        if best >= WIN or time.time() > deadline:
            break
    return (bx, by, best)


def quick_suggest(board):
    """快速推荐着法（纯贪心，不做搜索），用于复盘时逐步对比。"""
    p = board.next_player()
    opp = WHITE if p == BLACK else BLACK
    best = (-1, None)
    for x, y in candidates(board, limit=20):
        sc = _point_score(board, x, y, p) + 0.9 * _point_score(board, x, y, opp)
        if sc > best[0]:
            best = (sc, (x, y))
    if best[1] is None:
        c = SIZE // 2
        return (c, c, 0)
    x, y = best[1]
    return (x, y, best[0])


def analyze_position(board):
    """局面分析：双方分值、优势方、推荐着法（供'对局分析'功能）。"""
    p = board.next_player()
    score = evaluate(board, p)
    x, y, m = best_move(board, level=2)
    return {
        "next_player": "black" if p == BLACK else "white",
        "score": round(score),
        "advantage": ("black" if (score > 0) == (p == BLACK) else "white") if score != 0 else None,
        "suggest": {"x": x, "y": y, "coord": Board_coord(x, y)},
    }


def Board_coord(x, y):
    from gomoku.engine import Board
    return Board.coord_name(x, y)
