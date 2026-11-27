/* AI 竞技场：AI vs AI 自动对跑 + 复盘 */
let arenaState = null;
let arenaTimer = null;
let arenaRunning = false;

const arenaBoard = document.getElementById("arena-board");
drawBoard(arenaBoard, [], null, null, null);

function arenaRender(s) {
  arenaState = s;
  const lm = s.moves.length ? s.moves[s.moves.length - 1] : null;
  drawBoard(arenaBoard, s.moves, lm, s.win_line, null);
  const el = document.getElementById("arena-status");
  if (s.status === "finished") {
    el.textContent = s.winner === "draw" ? "⚖️ 和棋" :
      `🏆 ${s.winner === "black" ? "⚫ 黑方" : "⚪ 白方"}获胜（共 ${s.moves.length} 手）`;
    setArenaButtons(false);
  } else {
    el.textContent = `第 ${s.moves.length + 1} 手 · 轮到 ${s.next === "black" ? "⚫ 黑方" : "⚪ 白方"} AI…`;
  }
}

function setArenaButtons(running) {
  document.getElementById("arena-start").disabled = running;
  document.getElementById("arena-stop").disabled = !running;
  document.getElementById("arena-step").disabled = running || (arenaState && arenaState.status === "finished");
  document.getElementById("arena-review").disabled = !arenaState || arenaState.moves.length < 5;
  document.getElementById("arena-export").disabled = !arenaState;
}

async function arenaStep() {
  try {
    const r = await api(`/api/games/${arenaState.id}/ai_step`, { method: "POST" });
    arenaRender(r.state);
    if (r.done || r.state.status === "finished") {
      arenaStop();
      toast(r.state.winner === "draw" ? "和棋！" : `${r.state.winner === "black" ? "黑方" : "白方"} AI 获胜！`);
    }
  } catch (e) { arenaStop(); toast(e.message, true); }
}

function arenaLoop() {
  clearTimeout(arenaTimer);
  const speed = +document.getElementById("arena-speed").value;
  arenaTimer = setTimeout(async () => {
    await arenaStep();
    if (arenaRunning) arenaLoop();
  }, speed);
}

function arenaStart() {
  const lvb = +document.getElementById("arena-lv-black").value;
  const lvw = +document.getElementById("arena-lv-white").value;
  api("/api/games", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ mode: "ave", ai_level_black: lvb, ai_level_white: lvw }),
  }).then(r => {
    arenaRender(r.state);
    arenaRunning = true;
    setArenaButtons(true);
    // 每局开战：短版风吹樱花动画，棋盘浮现
    const card = document.getElementById("arena-card");
    card.classList.add("board-hidden");
    Sakura.intro("short", () => card.classList.remove("board-hidden"));
    arenaLoop();
  }).catch(e => toast(e.message, true));
}

function arenaStop() {
  arenaRunning = false;
  clearTimeout(arenaTimer);
  setArenaButtons(false);
}

async function arenaReview() {
  if (!arenaState) return;
  const box = document.getElementById("arena-review-box");
  box.textContent = "AI agent 正在复盘（含 LLM 点评，若已配置）…";
  try {
    const r = await api(`/api/games/${arenaState.id}/review`, { method: "POST" });
    box.innerHTML = renderMarkdown(r.review.content);
    box.classList.remove("muted");
    toast(`复盘完成（${r.review.engine === "llm" ? "本地+LLM" : "本地启发式"}）`);
  } catch (e) { box.textContent = e.message; }
}

function arenaExport() {
  if (!arenaState) return;
  window.open(`/api/games/${arenaState.id}/export?format=sgf`, "_blank");
}

function renderMarkdown(md) {
  // 轻量 markdown（标题/加粗/列表），满足复盘报告渲染
  let html = md
    .replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/^### (.*)$/gm, "<h3>$1</h3>")
    .replace(/^## (.*)$/gm, "<h2>$1</h2>")
    .replace(/^# (.*)$/gm, "<h1>$1</h1>")
    .replace(/\*\*(.+?)\*\*/g, "<b>$1</b>")
    .replace(/^- (.*)$/gm, "<li>$1</li>")
    .replace(/^> (.*)$/gm, "<blockquote>$1</blockquote>")
    .replace(/(<li>[\s\S]*?<\/li>)(?!\s*<li>)/g, "<ul>$1</ul>");
  html = html.replace(/\n/g, "<br>")
    .replace(/<\/(h1|h2|h3|ul|li|blockquote)><br>/g, "</$1>")
    .replace(/<br>(<h1|<h2|<h3|<ul|<blockquote)/g, "$1");
  return html;
}

document.getElementById("arena-start").addEventListener("click", arenaStart);
document.getElementById("arena-stop").addEventListener("click", arenaStop);
document.getElementById("arena-step").addEventListener("click", () => { arenaStop(); arenaStep(); });
document.getElementById("arena-review").addEventListener("click", arenaReview);
document.getElementById("arena-export").addEventListener("click", arenaExport);
document.getElementById("arena-speed").addEventListener("input", e => {
  document.getElementById("arena-speed-label").textContent = `${e.target.value}ms/步`;
});
window.onArenaShow = () => { if (arenaState) arenaRender(arenaState); };
