/* 棋盘渲染与交互（Canvas，15 路） */
const SIZE = 15;
const cellW = 42, cellH = 42, pad = 32;
const W = pad * 2 + cellW * (SIZE - 1);

const boardCanvas = document.getElementById("board");
const ctx = boardCanvas.getContext("2d");

function px(x) { return pad + x * cellW; }
function py(y) { return pad + y * cellH; }

function drawBoard(moves, lastMove, winLine) {
  ctx.clearRect(0, 0, W, W);
  // 木纹底色渐变
  const grad = ctx.createLinearGradient(0, 0, W, W);
  grad.addColorStop(0, "#d3a960");
  grad.addColorStop(1, "#b98c46");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, W, W);
  // 网格
  ctx.strokeStyle = "rgba(60,35,10,.65)";
  ctx.lineWidth = 1;
  for (let i = 0; i < SIZE; i++) {
    ctx.beginPath(); ctx.moveTo(px(0), py(i)); ctx.lineTo(px(SIZE - 1), py(i)); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(px(i), py(0)); ctx.lineTo(px(i), py(SIZE - 1)); ctx.stroke();
  }
  // 星位
  [[3,3],[11,3],[7,7],[3,11],[11,11]].forEach(([x,y]) => {
    ctx.beginPath(); ctx.arc(px(x), py(y), 3.2, 0, Math.PI*2);
    ctx.fillStyle = "rgba(60,35,10,.8)"; ctx.fill();
  });
  // 胜利连线高亮底
  if (winLine) {
    ctx.strokeStyle = "rgba(255,107,107,.85)";
    ctx.lineWidth = 6; ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(px(winLine[0][0]), py(winLine[0][1]));
    ctx.lineTo(px(winLine[4][0]), py(winLine[4][1]));
    ctx.stroke();
  }
  // 棋子
  moves.forEach(m => {
    const x = px(m.x), y = py(m.y);
    ctx.beginPath(); ctx.arc(x, y, 17, 0, Math.PI * 2);
    ctx.fillStyle = m.player === "black" ? "#151515" : "#f4f4f4";
    ctx.fill();
    if (m.player === "black") { ctx.strokeStyle = "#000"; ctx.lineWidth = 1; ctx.stroke(); }
    else { ctx.strokeStyle = "#bbb"; ctx.stroke(); }
  });
  // 最后一手标记
  if (lastMove) {
    ctx.beginPath(); ctx.arc(px(lastMove.x), py(lastMove.y), 5, 0, Math.PI * 2);
    ctx.fillStyle = lastMove.player === "black" ? "#ffb84d" : "#ff8a3d";
    ctx.fill();
  }
  // 建议点
  if (window._suggest && !lastMove) {}
  if (window._suggest) {
    ctx.beginPath(); ctx.arc(px(window._suggest.x), py(window._suggest.y), 8, 0, Math.PI*2);
    ctx.strokeStyle = "#4da3ff"; ctx.lineWidth = 3; ctx.stroke();
  }
}

function canvasClickToGrid(e) {
  const rect = boardCanvas.getBoundingClientRect();
  const cx = (e.clientX - rect.left) * (W / rect.width);
  const cy = (e.clientY - rect.top) * (W / rect.height);
  const x = Math.round((cx - pad) / cellW);
  const y = Math.round((cy - pad) / cellH);
  if (x < 0 || x >= SIZE || y < 0 || y >= SIZE) return null;
  // 容差检查
  const dx = cx - px(x), dy = cy - py(y);
  if (dx * dx + dy * dy > 19 * 19) return null;
  return { x, y };
}

boardCanvas.addEventListener("click", e => {
  if (typeof onBoardClick === "function") {
    const g = canvasClickToGrid(e);
    if (g) onBoardClick(g);
  }
});
