"""pytest 共享夹具：独立临时数据库 + 应用实例，测试互不污染。"""
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gomoku import db                      # noqa: E402
from gomoku.api import create_app          # noqa: E402


@pytest.fixture()
def tmp_db():
    """每个测试用独立临时 SQLite。"""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db.set_db_path(path)
    db.init_db()
    yield path
    db.set_db_path(None)
    os.unlink(path)


@pytest.fixture()
def client(tmp_db):
    app = create_app()
    app.testing = True
    return app.test_client()


def _play(client, moves, mode="pvp"):
    """创建 pvp 对局并按坐标序列落子，返回 (game_id, 最后响应)。"""
    r = client.post("/api/games", json={"mode": mode}).get_json()
    gid = r["state"]["id"]
    last = None
    for x, y in moves:
        last = client.post(f"/api/games/{gid}/move", json={"x": x, "y": y})
    return gid, last
