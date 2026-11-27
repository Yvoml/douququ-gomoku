# 电子斗蛐蛐 · 五子棋竞技场

> AI Agent 五子棋对战平台 —— 人机对战 / AI 互搏（"斗蛐蛐"）/ 战后复盘缺点分析 / LLM 教练点评 / 棋谱导出

[![CI](https://github.com/Yvoml/douququ-gomoku/actions/workflows/ci.yml/badge.svg)](https://github.com/Yvoml/douququ-gomoku/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-37%20passed-3fb950)](tests/)
[![Coverage](https://img.shields.io/badge/coverage-91%25-3fb950)](tests/)
[![Live Demo](https://img.shields.io/badge/demo-online-ff69b4)](https://aad4063d67ad55d33.app.workbuddy.host/?sharecode=HITHMXNM5K)
[![Python](https://img.shields.io/badge/python-3.11+-3776ab)](requirements.txt)

## 系统架构

```mermaid
flowchart LR
    subgraph 前端["前端（原生 JS + Canvas）"]
        UI[对战 / 竞技场 / 对局库 / 设置]
        BOARD[棋盘渲染 board.js]
        SAKURA[樱花溶解开场动画 sakura.js]
    end
    subgraph 后端["后端（Flask 分层架构）"]
        API["api.py · 路由层<br/>REST 编解码"]
        SVC["service.py · 业务层<br/>对局流程 / AI 跟手"]
        AI["ai.py · AI Agent<br/>战术层 + α-β 搜索"]
        REV["review.py · 复盘<br/>缺点分析 / 优化建议"]
        LLM["llm.py · LLM 接入<br/>OpenAI 兼容"]
        EXP["export.py · 棋谱导出<br/>SGF / JSON / TXT"]
    end
    DB[("db.py · SQLite<br/>games / reviews / llm_config")]
    ENGINE["engine.py · 规则引擎<br/>连珠判定 / 锁盘"]

    UI --> API
    API --> SVC
    SVC --> AI
    SVC --> DB
    SVC --> ENGINE
    API --> REV & LLM & EXP
    REV --> AI
    REV --> LLM
```

### 目录结构

```
douququ-gomoku/
├── app.py                  # 入口（薄壳）：create_app + 启动
├── gomoku/
│   ├── config.py           # 配置（环境变量：GOMOKU_DB / PORT / HOST）
│   ├── api.py              # HTTP 路由层（create_app 工厂）
│   ├── service.py          # 业务层（对局创建/落子/AI 步进/认输）
│   ├── engine.py           # 五子棋规则引擎（连珠判定/锁盘）
│   ├── ai.py               # 本地 AI agent（棋型评估+战术层+α-β搜索）
│   ├── review.py           # 战后复盘（失误分级/漏防胜点/推荐着法对比）
│   ├── llm.py              # OpenAI 兼容大模型接入（复盘点评）
│   ├── export.py           # 棋谱导出（SGF/JSON/TXT）
│   └── db.py               # SQLite 数据访问（路径可注入）
├── static/                 # 前端（原生 JS/Canvas，无构建依赖）
│   ├── index.html
│   ├── css/style.css
│   ├── img/sakura-real.jpg # 实拍樱花背景
│   └── js/                 # sakura / board / play / arena / library / settings / tabs
├── tests/                  # pytest 单元测试（32 项）+ 端到端冒烟测试
├── .github/workflows/ci.yml  # CI：推送自动跑测试
├── Dockerfile              # 生产镜像（含健康检查）
└── docker-compose.yml      # 一键部署（数据卷持久化）
```

## 快速开始

### 方式一：直接运行

```bash
pip install -r requirements.txt
python app.py                 # http://localhost:5000
```

### 方式二：Docker（推荐生产部署）

```bash
docker compose up --build -d  # http://localhost:5000，数据持久化到 ./data
```

### 运行测试

```bash
pip install -r requirements-dev.txt
python -m pytest tests/ -q --cov=gomoku        # 单元测试 + 覆盖率
python tests/smoke_test.py                     # 端到端冒烟（需先启动服务）
```

### 环境变量

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `PORT` | `5000` | 服务端口 |
| `HOST` | `0.0.0.0` | 监听地址 |
| `GOMOKU_DB` | `<项目>/data/douququ.db` | SQLite 路径（测试/部署可覆盖） |

## API 文档

所有接口返回 JSON，错误格式 `{"error": "..."}`，状态码 400/404。

| 方法 | 路径 | 参数 | 说明 |
| --- | --- | --- | --- |
| `GET` | `/api/health` | — | 健康检查 |
| `POST` | `/api/games` | `mode`(pvp/pve/ave), `human_color`, `ai_level_black`, `ai_level_white` | 创建对局，返回 `state` |
| `GET` | `/api/games` | — | 对局列表 |
| `GET` | `/api/games/<id>` | — | 对局状态 |
| `POST` | `/api/games/<id>/move` | `x`, `y`（0–14）, `player`(可选) | 落子；pve 下 AI 自动跟手，返回含 `ai_reply` |
| `POST` | `/api/games/<id>/ai_step` | — | AI 走一步（竞技场轮询用），返回 `done` |
| `POST` | `/api/games/<id>/resign` | — | 当前行棋方认输 |
| `GET` | `/api/games/<id>/analysis` | — | 局面分析（优势方/局面分/推荐着法） |
| `POST` | `/api/games/<id>/review` | — | 生成复盘（≥5 手），写入数据库 |
| `GET` | `/api/games/<id>/review` | — | 读取已存复盘 |
| `GET` | `/api/games/<id>/export` | `format`=sgf/json/txt | 棋谱导出（attachment 下载） |
| `GET/POST` | `/api/llm/config` | `base_url`, `api_key`, `model` | LLM 配置；GET 返回脱敏 Key |

**state 结构示例**：

```json
{
  "id": 1, "mode": "pve", "black_type": "human", "white_type": "ai",
  "ai_level_black": 2, "ai_level_white": 2,
  "moves": [{"player": "black", "x": 7, "y": 7, "n": 1}],
  "status": "playing", "winner": null, "win_line": null, "next": "white"
}
```

## 功能亮点

- **AI Agent 对战**：三档难度；战术层强制着法（立即成五 / 必堵成五点 / 活四攻防），α-β 剪枝 + 棋型评估（活三/冲四/五连分值表）
- **AI 竞技场（斗蛐蛐）**：任意两档 AI 自动对跑，节奏 60–1500ms 可调，支持暂停/单步
- **战后复盘**：逐步评估回放 → 失误分级（缓着/明显失误/重大失误）、漏防胜点识别、错失机会（AI 推荐着法对比）、着法质量一致率
- **LLM 教练点评**：接入任意 OpenAI 兼容接口（DeepSeek/千问/OpenAI…），复盘自动追加专业解说，未配置自动回退本地分析
- **棋谱导出**：SGF（通用格式）/ JSON / TXT（中文坐标可读棋谱）
- **樱花溶解开场**：实拍照片背景，风吹落花 → 树隐去 → 棋盘浮上（交叉溶解）

## 测试与质量

- **单元测试**：32 项 pytest（规则引擎 / AI 战术 / 复盘 / 导出 / API 集成），覆盖率 91%
- **端到端冒烟**：16 项（真实 HTTP 服务链路）
- **CI**：GitHub Actions 在每次 push / PR 自动跑全量测试 + 覆盖率门禁（≥80%）

## 迭代记录

见 [CHANGELOG.md](CHANGELOG.md)。仓库保持 `feat/fix/refactor/test/ci/docs` 规范提交，
每次功能与修复独立成 commit，可完整回溯演进过程。

## License

MIT
