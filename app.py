"""电子斗蛐蛐 · 五子棋竞技场 — 应用入口（薄壳）。

分层结构：
  gomoku/config.py   配置（环境变量）
  gomoku/api.py      HTTP 路由（create_app 工厂）
  gomoku/service.py  业务逻辑（对局流程）
  gomoku/db.py       SQLite 数据访问
  gomoku/engine.py   五子棋规则引擎
  gomoku/ai.py       本地 AI agent（战术层 + 搜索）
  gomoku/review.py   战后复盘 / 缺点分析
  gomoku/llm.py      OpenAI 兼容大模型接入
  gomoku/export.py   棋谱导出（SGF/JSON/TXT）

API 一览：
  POST /api/games                  创建对局 (mode: pvp/pve/ave)
  GET  /api/games                  对局列表
  GET  /api/games/<id>             对局状态
  POST /api/games/<id>/move        人类落子（pve 下 AI 自动跟手）
  POST /api/games/<id>/ai_step     AI 走一步（竞技场循环调用）
  POST /api/games/<id>/resign      当前行棋方认输
  GET  /api/games/<id>/analysis    当前局面分析
  POST /api/games/<id>/review      生成战后复盘
  GET  /api/games/<id>/review      已保存的复盘
  GET  /api/games/<id>/export      棋谱导出 (format=sgf/json/txt)
  GET|POST /api/llm/config         LLM 接入配置
"""
from gomoku import db, config
from gomoku.api import create_app

app = create_app()

if __name__ == "__main__":
    db.init_db()
    app.run(host=config.HOST, port=config.PORT, debug=False)
