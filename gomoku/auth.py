"""用户认证服务：注册 / 登录 / 会话管理。

密码使用加盐 SHA-256 存储；会话 token 为 secrets 随机串，
由客户端以 `Authorization: Bearer <token>` 或 `X-Auth-Token` 携带。
"""
import hashlib
import secrets

from gomoku import db

_SALT = "douququ-gomoku-v1"


def _hash(password: str) -> str:
    return hashlib.sha256((_SALT + password).encode("utf-8")).hexdigest()


def register(username: str, password: str):
    username = (username or "").strip()
    if not username or not password:
        return None, "用户名和密码不能为空"
    if len(username) > 24:
        return None, "用户名过长（最多 24 字符）"
    if len(password) < 6:
        return None, "密码至少 6 位"
    if db.get_user_by_username(username):
        return None, "用户名已存在"
    uid = db.create_user(username, _hash(password))
    return _login_session(uid, username), None


def login(username: str, password: str):
    u = db.get_user_by_username((username or "").strip())
    if not u or u["password_hash"] != _hash(password or ""):
        return None, "用户名或密码错误"
    return _login_session(u["id"], u["username"]), None


def _login_session(uid, username):
    token = secrets.token_hex(24)
    db.create_session(uid, token)
    return {"user_id": uid, "username": username, "token": token}


def logout(token: str):
    if token:
        db.delete_session(token)


def current_user(token: str):
    if not token:
        return None
    return db.get_session_user(token)
