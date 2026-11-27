"""SQLite 数据库层：对局记录、复盘报告、LLM 配置。"""
import sqlite3
import threading
import time
import json
import os

from gomoku.config import db_path as _default_db_path

_db_path_override = None   # 测试/部署可注入（set_db_path）
_lock = threading.Lock()
_conn = None


def set_db_path(path: str):
    """切换数据库文件（重置连接）。pytest 用临时库，避免污染真实数据。"""
    global _db_path_override, _conn
    _db_path_override = path
    _conn = None


def get_db_path() -> str:
    return _db_path_override or _default_db_path()


def _connect():
    os.makedirs(os.path.dirname(get_db_path()) or ".", exist_ok=True)
    conn = sqlite3.connect(get_db_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def get_conn():
    global _conn
    if _conn is None:
        _conn = _connect()
    return _conn


def init_db():
    with _lock, get_conn() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS games (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mode TEXT NOT NULL,             -- pvp / pve / ave
                black_type TEXT NOT NULL,       -- human / ai
                white_type TEXT NOT NULL,
                ai_level_black INTEGER DEFAULT 2,
                ai_level_white INTEGER DEFAULT 2,
                moves TEXT NOT NULL DEFAULT '[]',
                status TEXT NOT NULL DEFAULT 'playing',  -- playing / finished
                winner TEXT,                    -- black / white / draw / null
                win_line TEXT,                  -- 连珠五子坐标
                created_at REAL NOT NULL,
                ended_at REAL
            );
            CREATE TABLE IF NOT EXISTS reviews (
                game_id INTEGER PRIMARY KEY,
                content TEXT NOT NULL,
                data TEXT,                      -- 结构化分析(JSON)
                engine TEXT,                    -- local / llm
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS llm_config (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                base_url TEXT,
                api_key TEXT,
                model TEXT,
                updated_at REAL
            );
            """
        )


def create_game(mode, black_type, white_type, ai_black=2, ai_white=2):
    now = time.time()
    with _lock, get_conn() as c:
        cur = c.execute(
            "INSERT INTO games (mode, black_type, white_type, ai_level_black,"
            " ai_level_white, moves, status, created_at)"
            " VALUES (?,?,?,?,?, '[]', 'playing', ?)",
            (mode, black_type, white_type, ai_black, ai_white, now),
        )
        return cur.lastrowid


def get_game(gid):
    with _lock:
        row = get_conn().execute("SELECT * FROM games WHERE id=?", (gid,)).fetchone()
        if row is None:
            return None
        g = dict(row)
        g["moves"] = json.loads(g["moves"])
        if g["win_line"]:
            g["win_line"] = json.loads(g["win_line"])
        return g


def list_games(limit=100):
    with _lock:
        rows = get_conn().execute(
            "SELECT id, mode, black_type, white_type, ai_level_black,"
            " ai_level_white, status, winner, created_at, ended_at,"
            " json_array_length(moves) AS move_count FROM games ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def append_move(gid, move):
    """原子追加一步落子。move = {"player": "black", "x": 7, "y": 7}"""
    with _lock, get_conn() as c:
        row = c.execute("SELECT moves FROM games WHERE id=?", (gid,)).fetchone()
        if row is None:
            return None
        moves = json.loads(row["moves"])
        moves.append(move)
        c.execute("UPDATE games SET moves=? WHERE id=?", (json.dumps(moves), gid))
        return moves


def finish_game(gid, winner, win_line):
    with _lock, get_conn() as c:
        c.execute(
            "UPDATE games SET status='finished', winner=?, win_line=?, ended_at=? WHERE id=?",
            (winner, json.dumps(win_line) if win_line else None, time.time(), gid),
        )


def save_review(gid, content, data, engine):
    with _lock, get_conn() as c:
        c.execute(
            "INSERT OR REPLACE INTO reviews (game_id, content, data, engine, created_at)"
            " VALUES (?,?,?,?,?)",
            (gid, content, json.dumps(data, ensure_ascii=False) if data else None,
             engine, time.time()),
        )


def get_review(gid):
    with _lock:
        row = get_conn().execute("SELECT * FROM reviews WHERE game_id=?", (gid,)).fetchone()
        if row is None:
            return None
        r = dict(row)
        if r["data"]:
            r["data"] = json.loads(r["data"])
        return r


def set_llm_config(base_url, api_key, model):
    with _lock, get_conn() as c:
        c.execute(
            "INSERT OR REPLACE INTO llm_config (id, base_url, api_key, model, updated_at)"
            " VALUES (1,?,?,?,?)",
            (base_url, api_key, model, time.time()),
        )


def get_llm_config():
    with _lock:
        row = get_conn().execute("SELECT * FROM llm_config WHERE id=1").fetchone()
        if row is None:
            return None
        return dict(row)
