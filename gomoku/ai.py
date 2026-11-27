"""本地 AI agent：棋型评估 + 极小极大搜索 + alpha-beta 剪枝。

三档难度：1 入门(贪心一步) / 2 进阶(深度2) / 3 大师(深度4 + 启发排序)。
"""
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


def _line_score(cells):
    """对一条含两端边界的线段序列打分。cells: 1/2/0/-1(边界)"""
    s = 0
    n = len(cells)
    i = 0
    while i < n:
        if cells[i] in (1, 2):
            p = cells[i]
            j = i
            while j < n and cells[j] == p:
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
    """全局评估：player 视角分值。"""
    opp = WHITE if player == BLACK else BLACK
    my = opp_s = 0
    for cells in _all_lines(board):
        my += _line_score(cells)
        flipped = [None if c == -1 else (0 if c == 0 else (WHITE if c == BLACK else BLACK))
                   for c in cells]
        opp_s += _line_score(flipped)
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
        s += _line_score(cells)
    board.grid[y][x] = saved
    return s


def _minimax(board, depth, alpha, beta, maximizing, ai_player):
    cur = board.next_player()
    if depth == 0 or board.is_full():
        return evaluate(board, ai_player)

    moves = candidates(board)
    if maximizing:
        best = -10**18
        for x, y in moves:
            board.grid[y][x] = cur
            board.moves.append({"player": "black" if cur == BLACK else "white",
                                "x": x, "y": y})
            if board._win_line(x, y, cur):
                score = 10**9 + depth  # 越早赢越好
            else:
                score = _minimax(board, depth - 1, alpha, beta, False, ai_player)
            board.moves.pop()
            board.grid[y][x] = EMPTY
            best = max(best, score)
            alpha = max(alpha, best)
            if beta <= alpha:
                break
        return best
    else:
        best = 10**18
        for x, y in moves:
            board.grid[y][x] = cur
            board.moves.append({"player": "black" if cur == BLACK else "white",
                                "x": x, "y": y})
            if board._win_line(x, y, cur):
                score = -10**9 - depth
            else:
                score = _minimax(board, depth - 1, alpha, beta, True, ai_player)
            board.moves.pop()
            board.grid[y][x] = EMPTY
            best = min(best, score)
            beta = min(beta, best)
            if beta <= alpha:
                break
        return best


def best_move(board, level=2):
    """AI agent 决策入口。返回 (x, y, 评估分)。"""
    p = board.next_player()
    moves = candidates(board, limit=12 if level >= 3 else 20)
    if not moves:
        c = SIZE // 2
        return (c, c, 0)
    if level <= 1:  # 入门：纯贪心一步
        scored = [(_point_score(board, x, y, p) + 0.9 * _point_score(
            board, x, y, BLACK if p == WHITE else WHITE), x, y) for x, y in moves]
        scored.sort(reverse=True)
        s, x, y = scored[0]
        return (x, y, s)

    depth = {2: 2, 3: 4}.get(level, 2)
    best, bx, by = -10**18, moves[0][0], moves[0][1]
    alpha, beta = -10**18, 10**18
    for x, y in moves:
        board.grid[y][x] = p
        board.moves.append({"player": "black" if p == BLACK else "white", "x": x, "y": y})
        if board._win_line(x, y, p):
            score = 10**9
        elif board.is_full():
            score = 0
        else:
            score = _minimax(board, depth - 1, alpha, beta, False, p)
        board.moves.pop()
        board.grid[y][x] = EMPTY
        if score > best:
            best, bx, by = score, x, y
        alpha = max(alpha, best)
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
