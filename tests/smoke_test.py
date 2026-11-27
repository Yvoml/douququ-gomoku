"""端到端冒烟测试：python3 tests/smoke_test.py（需先启动服务）。

覆盖：创建对局（三种模式）→ 落子/AI 跟手 → 竞技场对跑 → 局面分析
→ 复盘 → 棋谱导出（三种格式）→ LLM 配置接口。
"""
import io
import sys
import requests

BASE = "http://127.0.0.1:5000"
passed = failed = 0


def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print(f"  ✔ {name}")
    else:
        failed += 1
        print(f"  ✘ {name} {detail}")


def main():
    print("== 冒烟测试 ==")
    check("health", requests.get(f"{BASE}/api/health").json().get("ok") is True)

    # 首页与静态资源
    r = requests.get(f"{BASE}/")
    check("index.html", r.status_code == 200 and "电子斗蛐蛐" in r.text)
    check("style.css", requests.get(f"{BASE}/static/css/style.css").status_code == 200)
    check("board.js", requests.get(f"{BASE}/static/js/board.js").status_code == 200)

    # PVE：人落子 + AI 跟手
    r = requests.post(f"{BASE}/api/games", json={"mode": "pve", "ai_level_white": 2}).json()
    gid = r["state"]["id"]
    r = requests.post(f"{BASE}/api/games/{gid}/move", json={"x": 7, "y": 7}).json()
    check("pve 落子+AI跟手", len(r["state"]["moves"]) == 2)

    # 非法落子被拒绝
    r = requests.post(f"{BASE}/api/games/{gid}/move", json={"x": 7, "y": 7})
    check("重复落子报错", r.status_code == 400)

    # 局面分析
    r = requests.get(f"{BASE}/api/games/{gid}/analysis").json()
    check("局面分析", "suggest" in r["result"])

    # PVP 走到分出胜负（黑四连冲五）
    r = requests.post(f"{BASE}/api/games", json={"mode": "pvp"}).json()
    gid2 = r["state"]["id"]
    seq = [(7, 7), (8, 8), (8, 7), (8, 9), (9, 7), (9, 9), (10, 7), (10, 9), (11, 7)]
    winner = None
    for i, (x, y) in enumerate(seq):
        rr = requests.post(f"{BASE}/api/games/{gid2}/move", json={"x": x, "y": y}).json()
        if rr["state"]["status"] == "finished":
            winner = rr["state"]["winner"]
    check("五连判定黑胜", winner == "black", f"got {winner}")

    # 复盘
    r = requests.post(f"{BASE}/api/games/{gid2}/review").json()
    check("复盘生成", "复盘报告" in r["review"]["content"])
    r2 = requests.get(f"{BASE}/api/games/{gid2}/review").json()
    check("复盘持久化", r2["review"]["game_id"] == gid2)

    # 棋谱导出
    sgf = requests.get(f"{BASE}/api/games/{gid2}/export", params={"format": "sgf"}).text
    check("SGF 导出", sgf.startswith("(;GM[1]") and ";B[hh]" in sgf)
    js = requests.get(f"{BASE}/api/games/{gid2}/export", params={"format": "json"}).json()
    check("JSON 导出", js["game_id"] == gid2 and len(js["moves"]) == 9)
    txt = requests.get(f"{BASE}/api/games/{gid2}/export", params={"format": "txt"}).text
    check("TXT 导出", "棋谱" in txt and "黑方胜" in txt)

    # 竞技场：AI 对 AI 走 6 步
    r = requests.post(f"{BASE}/api/games", json={"mode": "ave", "ai_level_black": 1,
                                                 "ai_level_white": 1}).json()
    gid3 = r["state"]["id"]
    for _ in range(6):
        rr = requests.post(f"{BASE}/api/games/{gid3}/ai_step").json()
        if rr.get("done"):
            break
    check("竞技场 AI 步进", len(rr["state"]["moves"]) >= 6)

    # LLM 配置（写入 + 脱敏读取）
    requests.post(f"{BASE}/api/llm/config", json={
        "base_url": "https://api.example.com/v1", "api_key": "sk-test-123456",
        "model": "test-model"})
    cfg = requests.get(f"{BASE}/api/llm/config").json()["config"]
    check("LLM 配置保存", cfg["model"] == "test-model" and "..." in cfg["api_key"])

    # 对局列表
    games = requests.get(f"{BASE}/api/games").json()["games"]
    check("对局列表", any(g["id"] == gid3 for g in games))

    print(f"\n结果：{passed} 通过 / {failed} 失败")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
