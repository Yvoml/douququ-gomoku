"""LLM 接入层：任意 OpenAI 兼容 /chat/completions 接口。

用户在设置里填 base_url / api_key / model，即可让 AI agent 调用大模型
做对局解说与复盘。未配置时自动回退到本地启发式分析。
"""
import requests
import gomoku.db as db


def chat(messages, timeout=60, temperature=0.7):
    cfg = db.get_llm_config()
    if not cfg or not cfg.get("base_url") or not cfg.get("api_key"):
        return None, "LLM 未配置"
    url = cfg["base_url"].rstrip("/")
    if not url.endswith("/chat/completions"):
        url += "/chat/completions"
    headers = {
        "Authorization": f"Bearer {cfg['api_key']}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": cfg.get("model") or "gpt-4o-mini",
        "messages": messages,
        "temperature": temperature,
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"], None
    except requests.RequestException as e:
        return None, f"LLM 请求失败: {e}"
    except (KeyError, ValueError) as e:
        return None, f"LLM 响应格式异常: {e}"
