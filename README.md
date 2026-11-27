# 电子斗蛐蛐 · 五子棋竞技场 🦗

AI Agent 棋类对战平台：支持人机对战、**AI 对 AI 自动对跑（斗蛐蛐）**、局面分析、战后缺点分析与复盘报告、棋谱导出。前后端分离，SQLite 持久化对局。

## 功能总览

| 功能 | 说明 |
| --- | --- |
| 三种对战模式 | 双人（PVP）/ 人机（PVE，AI 自动跟手）/ AI 对 AI（竞技场） |
| 本地 AI agent | 棋型评估 + 极小极大搜索 + α-β 剪枝，三档难度（入门/进阶/大师） |
| 接入 AI（LLM） | 设置页填入任意 OpenAI 兼容接口（base_url / api_key / model） |
| 对局分析 | 任意时刻评估局面：优势方、局面分、推荐着法 |
| 战后复盘 | 启发式失误检测（缓着/明显失误/重大失误）+ 胜负手 + LLM「AI 教练点评」（若已接入） |
| AI 对战复盘 | 竞技场对跑结束后一键生成双方缺点分析 |
| 棋谱导出 | SGF（通用棋谱格式）/ JSON / 人类可读 TXT |
| 对局库 | 全部对局入库（SQLite），可随时回看与导出 |

## 技术栈

- **后端**：Python 3 + Flask，REST API
- **数据库**：SQLite（对局 / 复盘 / LLM 配置三张表）
- **AI agent**：纯 Python 实现（无第三方依赖），LLM 通过 OpenAI 兼容 `/chat/completions` 接入
- **前端**：原生 HTML/CSS/JS + Canvas 棋盘

## 快速开始

```bash
pip install -r requirements.txt
python3 app.py
# 浏览器打开 http://localhost:5000
```

## 接入大模型（可选）

「AI 设置」页填入任意 OpenAI 兼容服务即可，例如：

- OpenAI：`https://api.openai.com/v1`，模型 `gpt-4o-mini`
- DeepSeek：`https://api.deepseek.com/v1`，模型 `deepseek-chat`
- 通义千问：`https://dashscope.aliyuncs.com/compatible-mode/v1`，模型 `qwen-plus`

保存后，复盘报告会自动附加「AI 教练点评」。未配置时复盘仍可使用（本地启发式分析）。

## API 一览

```
POST /api/games                  创建对局 {mode: pvp|pve|ave, ai_level_black, ai_level_white, human_color}
GET  /api/games                  对局列表
GET  /api/games/<id>             对局状态
POST /api/games/<id>/move        人类落子 {x, y}（PVE 下 AI 自动跟手）
POST /api/games/<id>/ai_step     AI 走一步（竞技场循环调用）
POST /api/games/<id>/resign      认输
GET  /api/games/<id>/analysis    局面分析
POST /api/games/<id>/review      生成战后复盘
GET  /api/games/<id>/review      查看已存复盘
GET  /api/games/<id>/export      导出棋谱 ?format=sgf|json|txt
GET|POST /api/llm/config         LLM 接入配置
```

## 项目结构

```
app.py              Flask 入口与全部 REST API
gomoku/
  engine.py         五子棋规则引擎（棋盘/落子/连珠判定/坐标）
  ai.py             本地 AI agent（评估/搜索/局面分析）
  review.py         战后复盘（失误检测 + LLM 点评）
  llm.py            OpenAI 兼容 LLM 接入层
  export.py         棋谱导出（SGF/JSON/TXT）
  db.py             SQLite 数据层
static/             前端（棋盘 Canvas、对战页、竞技场、对局库、设置页）
tests/smoke_test.py 端到端冒烟测试
data/               运行时生成 douququ.db（不入库）
```

## 迭代记录

本项目按功能迭代开发，每个优化点独立提交并推送，可用 `git log --oneline` 查看。
