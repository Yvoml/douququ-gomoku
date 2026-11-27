"""五子棋规则引擎：棋盘、落子、胜负判定、坐标工具。"""
import json

SIZE = 15
EMPTY, BLACK, WHITE = 0, 1, 2
PLAYER_NAME = {BLACK: "black", WHITE: "white"}


class RuleError(Exception):
    pass


class Board:
    def __init__(self, moves=None):
        self.grid = [[EMPTY] * SIZE for _ in range(SIZE)]
        self.moves = []
        self._over = False   # 胜负已分后锁盘
        if moves:
            for m in moves:
                self.place(m["player"], m["x"], m["y"])

    def place(self, player, x, y):
        """落子并返回胜负结果。player: 'black'/'white'。非法则抛 RuleError。"""
        if self._over:
            raise RuleError("对局已结束")
        p = BLACK if player == "black" else WHITE
        if not (0 <= x < SIZE and 0 <= y < SIZE):
            raise RuleError("坐标越界")
        if self.grid[y][x] != EMPTY:
            raise RuleError("该位置已有棋子")
        expected = PLAYER_NAME[self.next_player()]
        if player != expected:
            raise RuleError(f"轮到 {expected} 落子")
        self.grid[y][x] = p
        self.moves.append({"player": player, "x": x, "y": y, "n": len(self.moves) + 1})
        line = self._win_line(x, y, p)
        if line:
            self._over = True
            return {"over": True, "winner": player, "win_line": line}
        if len(self.moves) >= SIZE * SIZE:
            self._over = True
            return {"over": True, "winner": "draw", "win_line": None}
        return {"over": False, "winner": None, "win_line": None}

    def next_player(self):
        return BLACK if len(self.moves) % 2 == 0 else WHITE

    def _win_line(self, x, y, p):
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
            cells = [(x, y)]
            for s in (1, -1):
                nx, ny = x + dx * s, y + dy * s
                while 0 <= nx < SIZE and 0 <= ny < SIZE and self.grid[ny][nx] == p:
                    cells.append((nx, ny))
                    nx, ny = nx + dx * s, ny + dy * s
            if len(cells) >= 5:
                cells = sorted(cells, key=lambda c: (c[0], c[1]))
                return [[cx, cy] for cx, cy in cells[:5]]
        return None

    def at(self, x, y):
        if 0 <= x < SIZE and 0 <= y < SIZE:
            return self.grid[y][x]
        return -1  # 越界视为障碍

    def is_full(self):
        return len(self.moves) >= SIZE * SIZE

    # ---- 序列化 ----
    def to_json(self):
        return json.dumps(self.moves, ensure_ascii=False)

    @staticmethod
    def coord_name(x, y):
        """人类可读坐标，如 H8（列字母 + 行号）。"""
        return chr(ord("A") + x) + str(y + 1)

    @staticmethod
    def sgf_coord(x, y):
        """SGF 坐标：小写字母 aa..oo。"""
        return chr(ord("a") + x) + chr(ord("a") + y)

    def __str__(self):
        rows = []
        for y in range(SIZE):
            row = "".join({EMPTY: ".", BLACK: "X", WHITE: "O"}[self.grid[y][x]]
                          for x in range(SIZE))
            rows.append(row)
        return "\n".join(rows)
