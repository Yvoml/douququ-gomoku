/* 对局库：历史对局列表 + 复盘查看 + 棋谱导出 */
const MODE_NAME = { pvp: "双人", pve: "人机", ave: "AI 对战" };

function sideDesc(t, lv) { return t === "ai" ? `AI L${lv}` : "人类"; }

async function loadGames() {
  const tbody = document.getElementById("games-tbody");
  try {
    const r = await api("/api/games");
    if (!r.games.length) {
      tbody.innerHTML = '<tr><td colspan="8" class="muted">还没有对局，去「对战」页开一局吧。</td></tr>';
      return;
    }
    tbody.innerHTML = r.games.map(g => `
      <tr>
        <td>${g.id}</td>
        <td>${MODE_NAME[g.mode] || g.mode}</td>
        <td>${sideDesc(g.black_type, g.ai_level_black)}</td>
        <td>${sideDesc(g.white_type, g.ai_level_white)}</td>
        <td><span class="badge ${g.status}">${g.status === "playing" ? "进行中" : (g.winner === "draw" ? "和棋" : (g.winner === "black" ? "黑胜" : g.winner === "white" ? "白胜" : "已结束"))}</span></td>
        <td>${g.move_count || 0}</td>
        <td class="muted">${new Date(g.created_at * 1000).toLocaleString()}</td>
        <td>
          <a class="link" href="/api/games/${g.id}/export?format=sgf">SGF</a> ·
          <a class="link" href="/api/games/${g.id}/export?format=json">JSON</a> ·
          <a class="link" href="/api/games/${g.id}/export?format=txt">TXT</a> ·
          <a class="link" href="javascript:void(0)" onclick="showReview(${g.id})">复盘</a>
        </td>
      </tr>`).join("");
  } catch (e) {
    tbody.innerHTML = `<tr><td colspan="8" class="muted">加载失败：${e.message}</td></tr>`;
  }
}

async function showReview(gid) {
  const card = document.getElementById("review-card");
  const box = document.getElementById("library-review-box");
  card.style.display = "block";
  document.getElementById("review-title").textContent = `对局 #${gid} 复盘报告`;
  box.textContent = "加载中…";
  try {
    const r = await api(`/api/games/${gid}/review`);
    if (r.review) {
      box.innerHTML = renderMarkdown(r.review.content);
      box.classList.remove("muted");
    } else {
      box.textContent = "尚未生成复盘。";
    }
  } catch (e) {
    box.textContent = e.message;
  }
}
window.showReview = showReview;
window.onLibraryShow = loadGames;
