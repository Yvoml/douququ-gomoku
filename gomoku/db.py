"""SQLite 数据库层：对局记录、复盘报告、LLM 配置。"""
import sqlite3
import threading
import time
import json
import os

from gomoku.config import db_path as _default_db_path

_db_path_override = None   # 测试/部署可注入（set_db_path）
_lock = threading.RLock()  # 可重入锁：允许统计函数嵌套调用其它查询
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
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                created_at REAL NOT NULL
            );
            """
        )
        # 旧库迁移：games 补 owner_id 列
        cols = {r[1] for r in c.execute("PRAGMA table_info(games)")}
        if "owner_id" not in cols:
            c.execute("ALTER TABLE games ADD COLUMN owner_id INTEGER")


def create_game(mode, black_type, white_type, ai_black=2, ai_white=2, owner_id=None):
    now = time.time()
    with _lock, get_conn() as c:
        cur = c.execute(
            "INSERT INTO games (mode, black_type, white_type, ai_level_black,"
            " ai_level_white, moves, status, created_at, owner_id)"
            " VALUES (?,?,?,?,?, '[]', 'playing', ?, ?)",
            (mode, black_type, white_type, ai_black, ai_white, now, owner_id),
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


# ---------- 用户与会话 ----------

def create_user(username, password_hash):
    now = time.time()
    with _lock, get_conn() as c:
        cur = c.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?,?,?)",
            (username, password_hash, now),
        )
        return cur.lastrowid


def get_user_by_username(username):
    row = get_conn().execute(
        "SELECT * FROM users WHERE username=?", (username,)).fetchone()
    return dict(row) if row else None


def get_user(uid):
    row = get_conn().execute(
        "SELECT id, username, created_at FROM users WHERE id=?", (uid,)).fetchone()
    return dict(row) if row else None


def create_session(user_id, token):
    with _lock, get_conn() as c:
        c.execute(
            "INSERT INTO sessions (token, user_id, created_at) VALUES (?,?,?)",
            (token, user_id, time.time()),
        )
    return token


def get_session_user(token):
    row = get_conn().execute(
        "SELECT u.id, u.username, u.created_at FROM sessions s"
        " JOIN users u ON u.id = s.user_id WHERE s.token=?",
        (token,),
    ).fetchone()
    return dict(row) if row else None


def delete_session(token):
    with _lock, get_conn() as c:
        c.execute("DELETE FROM sessions WHERE token=?", (token,))


# ---------- 控制台统计 ----------

def db_stats():
    with _lock:
        c = get_conn()
        one = lambda sql, *a: c.execute(sql, a).fetchone()[0]
        finished = one("SELECT COUNT(*) FROM games WHERE status='finished'")
        wins_b = one("SELECT COUNT(*) FROM games WHERE winner='black'")
        wins_w = one("SELECT COUNT(*) FROM games WHERE winner='white'")
        return {
            "tables": {
                "games": one("SELECT COUNT(*) FROM games"),
                "reviews": one("SELECT COUNT(*) FROM reviews"),
                "users": one("SELECT COUNT(*) FROM users"),
                "llm_config": one("SELECT COUNT(*) FROM llm_config"),
            },
            "games": {
                "total": one("SELECT COUNT(*) FROM games"),
                "finished": finished,
                "playing": one("SELECT COUNT(*) FROM games WHERE status='playing'"),
                "total_moves": one(
                    "SELECT COALESCE(SUM(json_array_length(moves)),0) FROM games"),
                "black_wins": wins_b,
                "white_wins": wins_w,
                "draws": max(0, finished - wins_b - wins_w),
            },
            "recent": list_games(5),
        }
