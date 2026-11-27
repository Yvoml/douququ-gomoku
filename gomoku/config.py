"""全局配置：统一读取环境变量，区分开发/测试/部署环境。"""
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def db_path() -> str:
    """SQLite 数据库文件路径，可用环境变量 GOMOKU_DB 覆盖（测试/部署用）。"""
    return os.environ.get("GOMOKU_DB", os.path.join(BASE_DIR, "data", "douququ.db"))


HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", 5000))
STATIC_DIR = os.path.join(BASE_DIR, "static")

# 对局可选模式 -> (黑方类型, 白方类型)
MODES = {
    "pvp": ("human", "human"),
    "pve": None,          # 依 human_color 决定
    "ave": ("ai", "ai"),
}
