/* 对战页逻辑：pvp / pve */
let curState = null;
let busy = false;

function toast(msg, isErr) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(t._t);
  t._t = setTimeout(() => t.classList.remove("show"), isErr ? 6000 : 2200);
}

async function api(path, opts) {
  const r = await fetch(path, opts);
  if (!r.ok) {
    let msg = r.statusText;
    try { msg = (await r.json()).error || msg; } catch (e) {}
    throw new Error(msg);
  }
  return r.json();
}

const playBoard = document.getElementById("board");
drawBoard(playBoard, [], null, null, null);  // 初始空棋盘

function renderState(s) {
  curState = s;
  const lm = s.moves.length ? s.moves[s.moves.length - 1] : null;
  drawBoard(playBoard, s.moves, lm, s.win_line, null);
  const isPlaying = s.status === "playing";
  document.getElementById("chip-black").textContent = `黑 ${s.black_type === "ai" ? "AI L" + s.ai_level_black : "人类"}`;
  document.getElementById("chip-white").textContent = `白 ${s.white_type === "ai" ? "AI L" + s.ai_level_white : "人类"}`;
  let text;
  if (!isPlaying) {
    text = s.winner === "draw" ? "和棋" : (s.winner === "black" ? "⚫ 黑方获胜！" : "⚪ 白方获胜！");
  } else {
    text = `轮到 ${s.next === "black" ? "黑方" : "白方"}`;
    if ((s.next === "black" && s.black_type === "ai") || (s.next === "white" && s.white_type === "ai")) text += "（思考中…）";
  }
  document.getElementById("status-text").textContent = text;
  const log = s.moves.map(m => `${m.n}. ${m.player === "black" ? "●" : "○"}${boardCoord(m.x, m.y)}`).join("  ");
  document.getElementById("move-log").textContent = log || "—";
}

function boardCoord(x, y) {
  return String.fromCharCode(65 + x) + (y + 1);
}

function myTurn(s) {
  if (s.status !== "playing") return false;
  const nextIsAi = (s.next === "black" && s.black_type === "ai") || (s.next === "white" && s.white_type === "ai");
  return !nextIsAi;
}

async function onBoardClick(g) {
  if (!curState || !myTurn(curState) || busy) return;
  busy = true;
  try {
    const r = await api(`/api/games/${curState.id}/move`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(g),
    });
    renderState(r.state);
    if (r.state.status === "finished") toast(r.state.winner === "draw" ? "和棋！" : `${r.state.winner === "black" ? "黑方" : "白方"}获胜！`);
  } catch (e) { toast(e.message, true); }
  busy = false;
}

async function doAnalysis() {
  if (!curState || curState.status !== "playing") { toast("对局未在进行中"); return; }
  document.getElementById("analysis-box").textContent = "AI 正在评估局面…";
  try {
    const r = await api(`/api/games/${curState.id}/analysis`);
    const a = r.result;
    const adv = a.advantage ? `优势方：<b>${a.advantage === "black" ? "黑方" : "白方"}</b>` : "局面均衡";
    document.getElementById("analysis-box").innerHTML =
      `${adv}<br>局面分（黑方视角）：${a.score}<br>推荐着法：<b>${a.suggest.coord}</b>`;
    window._suggest = a.suggest;
    drawBoard(playBoard, curState.moves, curState.moves.length ? curState.moves[curState.moves.length - 1] : null, curState.win_line, a.suggest);
  } catch (e) { document.getElementById("analysis-box").textContent = e.message; }
}

function revealPlayCard() {
  document.getElementById("play-card").classList.remove("board-hidden");
}

// 首次进入：完整版风吹樱花开场，棋盘浮现
Sakura.intro("full", revealPlayCard);

async function newGame() {
  const mode = document.getElementById("mode").value;
  const body = {
    mode,
    human_color: document.getElementById("human-color").value,
    ai_level_white: +document.getElementById("ai-level").value,
    ai_level_black: +document.getElementById("ai-level").value,
  };
  try {
    const r = await api("/api/games", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    renderState(r.state);
    toast("对局开始，执黑先行");
    document.getElementById("analysis-box").textContent = "在对局中点击「局面分析」查看 AI 评估。";
    // 每局开始：短版风吹樱花动画
    const card = document.getElementById("play-card");
    card.classList.add("board-hidden");
    Sakura.intro("short", revealPlayCard);
  } catch (e) { toast(e.message, true); }
}

document.getElementById("btn-new-game").addEventListener("click", newGame);
document.getElementById("btn-analysis").addEventListener("click", doAnalysis);
document.getElementById("btn-resign").addEventListener("click", async () => {
  if (!curState || curState.status !== "playing") return;
  if (!confirm("确认认输并结束本局？")) return;
  try {
    const r = await api(`/api/games/${curState.id}/resign`, { method: "POST" });
    renderState(r.state);
    toast(`${r.state.winner === "black" ? "黑方" : "白方"}获胜（对方认输）`);
  } catch (e) { toast(e.message, true); }
});
