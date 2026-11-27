"""用户认证与统计接口测试。"""
import pytest


def test_register_login_me_flow(client):
    r = client.post("/api/auth/register", json={"username": "alice", "password": "secret66"})
    assert r.status_code == 201
    token = r.get_json()["user"]["token"]

    r = client.post("/api/auth/login", json={"username": "alice", "password": "secret66"})
    assert r.status_code == 200

    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.get_json()["user"]["username"] == "alice"

    r = client.get("/api/auth/me")
    assert r.get_json()["user"] is None


def test_register_rejects_dup_and_short_password(client):
    client.post("/api/auth/register", json={"username": "bob", "password": "secret66"})
    assert client.post("/api/auth/register", json={"username": "bob", "password": "secret66"}).status_code == 400
    assert client.post("/api/auth/register", json={"username": "c", "password": "123"}).status_code == 400


def test_login_wrong_password(client):
    client.post("/api/auth/register", json={"username": "carl", "password": "secret66"})
    assert client.post("/api/auth/login", json={"username": "carl", "password": "wrong!"}).status_code == 401


def test_game_belong_to_logged_in_user(client):
    token = client.post("/api/auth/register",
                        json={"username": "dave", "password": "secret66"}).get_json()["user"]["token"]
    r = client.post("/api/games", json={"mode": "pvp"},
                    headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201


def test_stats_and_meta(client):
    client.post("/api/games", json={"mode": "pvp"})
    s = client.get("/api/stats").get_json()["stats"]
    assert s["tables"]["games"] >= 1
    assert "black_wins" in s["games"]
    m = client.get("/api/meta").get_json()
    assert m["version"] == "v1.0.0" and "SQLite" in m["backend"]
