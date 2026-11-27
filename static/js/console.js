/* 系统控制台页：数据库统计 + 系统信息 + 架构/API 文档展示。 */

async function renderConsole() {
  const statsBox = document.getElementById("console-stats");
  const metaBox = document.getElementById("console-meta");
  try {
    const [s, m] = await Promise.all([
      fetch("/api/stats").then(r => r.json()),
      fetch("/api/meta").then(r => r.json()),
    ]);
    const st = s.stats;
    const pct = st.games.total
      ? Math.round((st.games.finished / st.games.total) * 100) : 0;

    statsBox.innerHTML = `
      <div class="stat-cards">
        ${statCard("对局总数", st.games.total, "🎯")}
        ${statCard("已结束", st.games.finished, "🏁")}
        ${statCard("进行中", st.games.playing, "▶")}
        ${statCard("总手数", st.games.total_moves, "⚫")}
        ${statCard("注册用户", st.tables.users, "👤")}
        ${statCard("复盘报告", st.tables.reviews, "📋")}
      </div>
      <table class="db-table">
        <thead><tr><th>数据表</th><th>行数</th><th>说明</th></tr></thead>
        <tbody>
          ${dbRow("games", st.tables.games, "对局记录（棋谱 JSON、胜负、模式）")}
          ${dbRow("reviews", st.tables.reviews, "复盘报告（引擎分析 + LLM 点评）")}
          ${dbRow("users", st.tables.users, "注册用户")}
          ${dbRow("sessions", "—", "登录会话（token 持久化）")}
          ${dbRow("llm_config", st.tables.llm_config, "大模型接入配置")}
        </tbody>
      </table>
      <div class="muted" style="margin-top:8px">
        黑胜 ${st.games.black_wins} · 白胜 ${st.games.white_wins} · 和棋 ${st.games.draws} · 完赛率 ${pct}%
      </div>
      <details style="margin-top:10px"><summary class="muted">最近 5 局（点击展开）</summary>
        <table class="db-table"><thead><tr><th>#</th><th>模式</th><th>状态</th><th>手数</th></tr></thead>
        <tbody>${s.stats.recent.map(g =>
          `<tr><td>${g.id}</td><td>${g.mode}</td><td>${g.status === "finished" ? (g.winner || "和") + "胜" : "进行中"}</td><td>${g.move_count}</td></tr>`
        ).join("")}</tbody></table>
      </details>`;

    metaBox.innerHTML = `
      <table class="db-table">
        <tbody>
          <tr><th>应用</th><td>${m.app}</td></tr>
          <tr><th>版本</th><td>${m.version}</td></tr>
          <tr><th>后端</th><td>${m.backend}</td></tr>
          <tr><th>认证</th><td>${authToken() ? "已登录（会话 token）" : "未登录"}</td></tr>
          <tr><th>LLM</th><td id="console-llm">检测中…</td></tr>
        </tbody>
      </table>`;
    fetch("/api/llm/config").then(r => r.json()).then(d => {
      const el = document.getElementById("console-llm");
      if (el) el.textContent = d.config ? `已配置（${d.config.model || "未知模型"}）` : "未配置（复盘回退本地引擎）";
    });
  } catch (e) {
    statsBox.textContent = "加载失败：" + e.message;
  }
}

function statCard(label, value, icon) {
  return `<div class="stat-card"><div class="icon">${icon}</div>
          <div class="num">${value}</div><div class="label">${label}</div></div>`;
}
function dbRow(name, n, desc) {
  return `<tr><th>${name}</th><td>${n}</td><td class="muted">${desc}</td></tr>`;
}

/* 页签切到控制台时刷新数据（挂在 tabs.js 的全局钩子上） */
window._onPageShow = (page) => { if (page === "console") renderConsole(); };
