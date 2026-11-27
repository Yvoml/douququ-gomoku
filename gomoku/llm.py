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
    except requests.exceptions.ConnectTimeout:
        return None, "LLM 服务连接超时"
    except requests.exceptions.ConnectionError:
        return None, "LLM 服务无法连接（请检查 Base URL 与网络）"
    except requests.exceptions.HTTPError as e:
        code = e.response.status_code if e.response is not None else "?"
        return None, f"LLM 接口返回 HTTP {code}（请检查 API Key / 模型名）"
    except (KeyError, ValueError):
        return None, "LLM 响应格式异常"
