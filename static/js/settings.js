/* AI 设置：LLM 接入配置 */
async function loadLlmConfig() {
  try {
    const r = await api("/api/llm/config");
    const cfg = r.config;
    if (cfg) {
      document.getElementById("llm-url").value = cfg.base_url || "";
      document.getElementById("llm-model").value = cfg.model || "";
      if (cfg.api_key) document.getElementById("llm-key").placeholder = `已保存（${cfg.api_key}），重新输入可覆盖`;
      document.getElementById("llm-status").textContent = `已配置模型：${cfg.model}`;
    } else {
      document.getElementById("llm-status").textContent = "尚未接入 AI";
    }
  } catch (e) {
    document.getElementById("llm-status").textContent = e.message;
  }
}

document.getElementById("llm-save").addEventListener("click", async () => {
  const body = {
    base_url: document.getElementById("llm-url").value.trim(),
    api_key: document.getElementById("llm-key").value.trim(),
    model: document.getElementById("llm-model").value.trim(),
  };
  if (!body.base_url || !body.api_key || !body.model) { toast("请填写完整 base_url / api_key / model"); return; }
  try {
    await api("/api/llm/config", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    toast("AI 接入配置已保存");
    document.getElementById("llm-key").value = "";
    loadLlmConfig();
  } catch (e) { toast(e.message, true); }
});

window.onSettingsShow = loadLlmConfig;
