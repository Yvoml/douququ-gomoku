/* 棋盘渲染与交互（Canvas，15 路），支持多画布 */
const SIZE = 15;
const CELL = 42, PAD = 36;
const W = PAD * 2 + CELL * (SIZE - 1);

function px(x) { return PAD + x * CELL; }
function py(y) { return PAD + y * CELL; }

function drawBoard(canvas, moves, lastMove, winLine, suggest) {
  const ctx = canvas.getContext("2d");
  ctx.clearRect(0, 0, W, W);

  // ---- 樱花粉木纹底 + 光影（配色取自照片樱花粉白） ----
  const grad = ctx.createLinearGradient(0, 0, W, W);
  grad.addColorStop(0, "#fff0f5");
  grad.addColorStop(0.5, "#fcd7e4");
  grad.addColorStop(1, "#f3bccf");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, W, W);
  // 木纹（细线，视觉质感）
  ctx.save();
  ctx.globalAlpha = 0.06;
  ctx.strokeStyle = "#c06a8c";
  for (let i = 0; i < 26; i++) {
    const yy = (i * 971) % W;
    ctx.beginPath();
    ctx.moveTo(0, yy);
    ctx.bezierCurveTo(W * 0.3, yy + ((i * 53) % 9) - 4, W * 0.7, yy - ((i * 37) % 9) + 4, W, yy);
    ctx.stroke();
  }
  ctx.restore();
  // 内阴影
  const inner = ctx.createRadialGradient(W / 2, W / 2, W * 0.35, W / 2, W / 2, W * 0.75);
  inner.addColorStop(0, "rgba(0,0,0,0)");
  inner.addColorStop(1, "rgba(190,90,125,.2)");
  ctx.fillStyle = inner;
  ctx.fillRect(0, 0, W, W);

  // ---- 网格 ----
  ctx.strokeStyle = "rgba(160,70,100,.62)";
  ctx.lineWidth = 1;
  for (let i = 0; i < SIZE; i++) {
    ctx.beginPath(); ctx.moveTo(px(0), py(i)); ctx.lineTo(px(SIZE - 1), py(i)); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(px(i), py(0)); ctx.lineTo(px(i), py(SIZE - 1)); ctx.stroke();
  }
  // 外框加粗
  ctx.lineWidth = 2;
  ctx.strokeRect(px(0), py(0), CELL * (SIZE - 1), CELL * (SIZE - 1));

  // ---- 星位 ----
  [[3,3],[11,3],[7,7],[3,11],[11,11]].forEach(([x,y]) => {
    ctx.beginPath(); ctx.arc(px(x), py(y), 3.5, 0, Math.PI*2);
    ctx.fillStyle = "rgba(60,35,10,.85)"; ctx.fill();
  });

  // ---- 坐标标注 ----
  ctx.fillStyle = "rgba(150,65,95,.85)";
  ctx.font = "600 11px ui-monospace, monospace";
  ctx.textAlign = "center"; ctx.textBaseline = "middle";
  for (let x = 0; x < SIZE; x++) ctx.fillText(String.fromCharCode(65 + x), px(x), PAD - 20);
  for (let y = 0; y < SIZE; y++) ctx.fillText(String(y + 1), PAD - 22, py(y));

  // ---- 胜利连线（发光） ----
  if (winLine) {
    ctx.save();
    ctx.shadowColor = "#ff5f9e"; ctx.shadowBlur = 14;
    ctx.strokeStyle = "rgba(240,80,140,.9)";
    ctx.lineWidth = 7; ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(px(winLine[0][0]), py(winLine[0][1]));
    ctx.lineTo(px(winLine[4][0]), py(winLine[4][1]));
    ctx.stroke();
    ctx.restore();
  }

  // ---- 棋子（立体渐变 + 投影） ----
  moves.forEach(m => {
    const x = px(m.x), y = py(m.y);
    ctx.save();
    ctx.shadowColor = "rgba(40,20,0,.45)";
    ctx.shadowBlur = 4; ctx.shadowOffsetY = 2;
    const g = ctx.createRadialGradient(x - 5, y - 6, 2, x, y, 18);
    if (m.player === "black") {
      g.addColorStop(0, "#5a5a5a"); g.addColorStop(0.45, "#222"); g.addColorStop(1, "#000");
    } else {
      g.addColorStop(0, "#ffffff"); g.addColorStop(0.55, "#f0f0f0"); g.addColorStop(1, "#c9c9c9");
    }
    ctx.beginPath(); ctx.arc(x, y, 17, 0, Math.PI * 2);
    ctx.fillStyle = g; ctx.fill();
    ctx.restore();
    if (m.player === "black") { ctx.strokeStyle = "rgba(0,0,0,.6)"; ctx.lineWidth = 1; ctx.stroke(); }
    else { ctx.strokeStyle = "rgba(120,120,120,.55)"; ctx.lineWidth = 1; ctx.stroke(); }
  });

  // ---- 最后一手标记（呼吸虚线圈） ----
  if (lastMove) {
    ctx.beginPath(); ctx.arc(px(lastMove.x), py(lastMove.y), 9, 0, Math.PI * 2);
    ctx.strokeStyle = "#e84393"; ctx.lineWidth = 2.5;
    ctx.setLineDash([4, 3]); ctx.stroke(); ctx.setLineDash([]);
  }

  // ---- AI 推荐点 ----
  if (suggest) {
    ctx.save();
    ctx.shadowColor = "#4da3ff"; ctx.shadowBlur = 8;
    ctx.beginPath(); ctx.arc(px(suggest.x), py(suggest.y), 9, 0, Math.PI*2);
    ctx.strokeStyle = "#4da3ff"; ctx.lineWidth = 3; ctx.stroke();
    ctx.restore();
  }
}

function canvasClickToGrid(canvas, e) {
  const rect = canvas.getBoundingClientRect();
  const cx = (e.clientX - rect.left) * (W / rect.width);
  const cy = (e.clientY - rect.top) * (W / rect.height);
  const x = Math.round((cx - PAD) / CELL);
  const y = Math.round((cy - PAD) / CELL);
  if (x < 0 || x >= SIZE || y < 0 || y >= SIZE) return null;
  const dx = cx - px(x), dy = cy - py(y);
  if (dx * dx + dy * dy > 19 * 19) return null;
  return { x, y };
}

document.querySelectorAll("canvas.interactive").forEach(cv => {
  cv.addEventListener("click", e => {
    if (typeof onBoardClick === "function") {
      const g = canvasClickToGrid(cv, e);
      if (g) onBoardClick(g);
    }
  });
});
