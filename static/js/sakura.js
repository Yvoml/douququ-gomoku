/* ============================================================
 * 樱花真实场景（用户实拍照片为背景）
 *   - 常驻层：底部溪水流动 + 三层小草随风摆动 + 花瓣飘落
 *   - 开场：一阵风从左扫过树冠 → 花瓣被吹散 → 风前锋到达画面正中时
 *           棋盘正好从正中浮上来（三者严格同步）
 * API: Sakura.startBG() / Sakura.intro(mode,onReveal,onDone) / isActive()
 * ============================================================ */
const Sakura = (() => {
  "use strict";
  const DPR = Math.min(window.devicePixelRatio || 1, 2);
  const REDUCED = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const rand = (a, b) => a + Math.random() * (b - a);
  const pick = a => a[(Math.random() * a.length) | 0];
  const TAU = Math.PI * 2;

  const PETAL_COLORS = ["#ffd9e6", "#ffc6da", "#ffe9f1", "#f9b9d0", "#fff2f7"];
  const GRASS_COLORS = ["#2f7a2b", "#3f8f34", "#56a842", "#6cbb55", "#87cc6b"];

  /* ---------------- 常驻自然层 ---------------- */
  let nc, nx, W = 0, H = 0, running = false;
  let grasses = [], sparkles = [], ambience = [];
  let gust = 0;                       // 全局风力 0~1，受开场动画驱动
  const t0 = performance.now();

  function resize() {
    W = window.innerWidth; H = window.innerHeight;
    nc.width = W * DPR; nc.height = H * DPR;
    nc.style.width = W + "px"; nc.style.height = H + "px";
    nx.setTransform(DPR, 0, 0, DPR, 0, 0);
    buildNature();
  }

  function buildNature() {
    // 三层小草：远处矮而淡 → 近处高而深（细而密的草叶更符合真实照片）
    grasses = [];
    const layers = [
      { n: Math.round(W / 6),  hMin: 10, hMax: 22, w: 1.1, yBase: 0.905, col: [3, 4], alpha: 0.42 },
      { n: Math.round(W / 9),  hMin: 18, hMax: 38, w: 1.5, yBase: 0.945, col: [2, 3], alpha: 0.58 },
      { n: Math.round(W / 13), hMin: 32, hMax: 62, w: 2.0, yBase: 0.995, col: [0, 1, 2], alpha: 0.72 },
    ];
    layers.forEach((L, li) => {
      for (let i = 0; i < L.n; i++) {
        const blades = 2 + ((Math.random() * 3) | 0);   // 每丛 2~4 片叶
        const rootX = rand(-10, W + 10);
        for (let b = 0; b < blades; b++) {
          grasses.push({
            x: rootX + rand(-5, 5), baseY: H * L.yBase + rand(-3, 8),
            h: rand(L.hMin, L.hMax), w: L.w * rand(0.6, 1.1),
            bend: rand(-0.34, 0.34), speed: rand(0.0010, 0.0022),
            phase: rand(0, TAU), color: GRASS_COLORS[pick(L.col)], layer: li,
            alpha: L.alpha,
          });
        }
      }
    });
    // 水面波光点
    sparkles = [];
    for (let i = 0; i < 70; i++) {
      sparkles.push({ x: rand(0, W), y: rand(0, 1), w: rand(3, 14), v: rand(0.01, 0.05), a: rand(0.15, 0.55) });
    }
    // 常驻飘落花瓣
    ambience = [];
    for (let i = 0; i < 32; i++) ambience.push(newAmb(true));
  }

  function newAmb(anywhere) {
    return {
      x: rand(-30, W * 0.9), y: anywhere ? rand(0, H) : rand(-40, -10),
      s: rand(4, 9), rot: rand(0, TAU), rs: rand(-0.03, 0.03),
      vy: rand(0.3, 0.9), ph: rand(0, TAU), c: pick(PETAL_COLORS),
      o: rand(0.55, 0.95), flip: 1, fp: rand(0, TAU),
    };
  }

  /* 单片樱花瓣：带顶端缺口，渐变填充 + 中脉，flip 模拟 3D 翻滚 */
  function drawPetal(ctx, x, y, s, rot, color, alpha, flip) {
    ctx.save();
    ctx.translate(x, y); ctx.rotate(rot); ctx.scale(1, flip);
    ctx.globalAlpha = alpha;
    const g = ctx.createLinearGradient(0, -s, 0, s);
    g.addColorStop(0, "#fff8fb"); g.addColorStop(0.55, color); g.addColorStop(1, "rgba(226,130,165,.9)");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.moveTo(0, s);
    ctx.bezierCurveTo(-s * 0.95, s * 0.3, -s * 0.92, -s * 0.5, -s * 0.44, -s * 0.72);
    ctx.quadraticCurveTo(-s * 0.18, -s * 0.86, 0, -s * 0.5);
    ctx.quadraticCurveTo(s * 0.18, -s * 0.86, s * 0.44, -s * 0.72);
    ctx.bezierCurveTo(s * 0.92, -s * 0.5, s * 0.95, s * 0.3, 0, s);
    ctx.fill();
    ctx.globalAlpha = alpha * 0.32;
    ctx.strokeStyle = "rgba(200,90,135,.8)"; ctx.lineWidth = 0.5;
    ctx.beginPath(); ctx.moveTo(0, s * 0.68); ctx.lineTo(0, -s * 0.32); ctx.stroke();
    ctx.restore();
  }

  function drawGrass(t) {
    grasses.forEach(g => {
      const sway = Math.sin(t * g.speed * (1 + gust * 3) + g.phase) * (0.1 + gust * 1.1);
      const bend = g.bend + sway + gust * 0.35;
      const h = g.h * (1 + gust * 0.08);
      const tipX = g.x + Math.sin(bend) * h;
      const tipY = g.baseY - Math.cos(bend) * h;
      const cpX = g.x + Math.sin(bend) * h * 0.5;
      const cpY = g.baseY - h * 0.55;
      nx.beginPath();
      nx.moveTo(g.x - g.w / 2, g.baseY);
      nx.quadraticCurveTo(cpX - g.w * 0.25, cpY, tipX, tipY);
      nx.quadraticCurveTo(cpX + g.w * 0.25, cpY, g.x + g.w / 2, g.baseY);
      nx.closePath();
      nx.fillStyle = g.color;
      nx.globalAlpha = g.alpha * (1 + gust * 0.3);
      nx.fill();
    });
    nx.globalAlpha = 1;
  }

  function drawWater(t) {
    const top = H * 0.85;
    // 水体渐变
    const wg = nx.createLinearGradient(0, top, 0, H);
    wg.addColorStop(0, "rgba(150,210,230,0)");
    wg.addColorStop(0.35, "rgba(125,195,225,.28)");
    wg.addColorStop(1, "rgba(70,140,190,.5)");
    nx.fillStyle = wg; nx.fillRect(0, top, W, H - top);
    // 多层流动波纹（风大时振幅与速度增强）
    const speed = 1 + gust * 2.2;
    for (let k = 0; k < 4; k++) {
      nx.beginPath();
      const amp = (3 + k * 1.5) * (1 + gust * 1.4);
      for (let x = 0; x <= W; x += 10) {
        const y = top + 14 + k * 20 + Math.sin(x / 85 - t * (0.0016 + k * 0.0004) * speed + k) * amp;
        if (x === 0) nx.moveTo(x, y); else nx.lineTo(x, y);
      }
      nx.strokeStyle = "rgba(255,255,255," + (0.1 + k * 0.045 + gust * 0.08) + ")";
      nx.lineWidth = 1.6; nx.stroke();
    }
    // 波光
    sparkles.forEach(s => {
      const x = ((s.x + t * s.v * speed) % (W + 80)) - 40;
      const y = top + 16 + s.y * (H - top - 30) + Math.sin(x / 60 + t * 0.002) * 2;
      nx.globalAlpha = s.a * (0.6 + gust * 0.5);
      nx.fillStyle = "#ffffff";
      nx.beginPath(); nx.ellipse(x, y, s.w, 1.4, 0, 0, TAU); nx.fill();
    });
    nx.globalAlpha = 1;
  }

  function drawNature(now) {
    const t = now - t0;
    nx.clearRect(0, 0, W, H);
    drawWater(t);
    drawGrass(t);
    ambience.forEach(p => {
      p.y += p.vy * (1 + gust * 2);
      p.x += Math.sin(t * 0.001 + p.ph) * 0.5 + 0.12 + gust * 1.2;
      p.rot += p.rs;
      p.flip = 1 + 1.3 * (0.5 + 0.5 * Math.sin(t * 0.002 + p.fp));
      if (p.y > H + 20 || p.x > W + 30) Object.assign(p, newAmb(false));
      drawPetal(nx, p.x, p.y, p.s, p.rot, p.c, p.o, p.flip);
    });
  }

  function natureLoop(now) { if (!running) return; drawNature(now); requestAnimationFrame(natureLoop); }

  function startBG() {
    nc = document.getElementById("nature-canvas");
    if (!nc || running) return;
    nx = nc.getContext("2d");
    resize();
    window.addEventListener("resize", resize);
    running = true;
    requestAnimationFrame(natureLoop);
  }

  /* ---------------- 开场动画：风吹树冠 → 棋盘浮上 ---------------- */
  let active = false;
  function intro(mode, onReveal, onDone) {
    if (active || REDUCED) { onReveal && onReveal(); onDone && onDone(); return; }
    active = true;
    const cv = document.getElementById("sakura-overlay");
    const hint = document.getElementById("sakura-hint");
    const ctx = cv.getContext("2d");
    const w = window.innerWidth, h = window.innerHeight;
    cv.width = w * DPR; cv.height = h * DPR;
    cv.style.width = w + "px"; cv.style.height = h + "px";
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);

    const dur = mode === "full" ? 3200 : 1900;
    const start = performance.now();
    const gustP = [], streaks = [];
    let revealed = false, done = false, raf = 0;

    hint.textContent = "🌸 点击任意处跳过";
    hint.classList.add("show");

    function finish() {
      if (done) return; done = true;
      cancelAnimationFrame(raf);
      if (!revealed) { revealed = true; onReveal && onReveal(); }
      gust = 0;
      hint.classList.remove("show");
      window.removeEventListener("pointerdown", skip);
      ctx.clearRect(0, 0, w, h);
      active = false;
      onDone && onDone();
    }
    function skip() { finish(); }
    window.addEventListener("pointerdown", skip);

    function frame(now) {
      const p = Math.min(1, (now - start) / dur);
      ctx.clearRect(0, 0, w, h);

      // 风力：起 → 强 → 尾部衰减（让小草平滑恢复）
      const wind = p < 0.18 ? p / 0.18 : (p < 0.72 ? 1 : Math.max(0, 1 - (p - 0.72) / 0.28));
      gust = wind;

      // 风前锋：从左向右扫过画面（easeOut）
      const travel = p < 0.78 ? Math.pow(p / 0.78, 0.72) : 1;
      const frontX = -120 + (w + 260) * travel;

      // 树冠带被吹散的花瓣（在风前锋附近生成）
      if (p < 0.7 && gustP.length < 420) {
        for (let i = 0; i < 16; i++) {
          gustP.push({
            x: frontX - rand(0, 260), y: rand(-20, h * 0.46),
            s: rand(4.5, 11), vx: rand(4, 13) * (0.5 + wind), vy: rand(-0.5, 3.2),
            rot: rand(0, TAU), rs: rand(-0.28, 0.28), c: pick(PETAL_COLORS),
            o: rand(0.7, 1), flip: rand(1, 3), fp: rand(0, TAU),
          });
        }
      }
      // 风流线
      if (p < 0.72 && Math.random() < 0.65 && streaks.length < 20) {
        streaks.push({ x: frontX - rand(60, 420), y: rand(h * 0.04, h * 0.62), len: rand(140, 380), sp: rand(12, 26), o: rand(0.14, 0.4) });
      }
      streaks.forEach(s => {
        s.x += s.sp * (0.5 + wind);
        ctx.strokeStyle = "rgba(255,255,255," + s.o + ")";
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(s.x, s.y);
        ctx.quadraticCurveTo(s.x + s.len * 0.5, s.y - 10, s.x + s.len, s.y);
        ctx.stroke();
      });
      for (let i = streaks.length - 1; i >= 0; i--) if (streaks[i].x > w) streaks.splice(i, 1);

      gustP.forEach(pt => {
        pt.x += pt.vx * (0.35 + wind);
        pt.y += pt.vy + Math.sin(pt.x / 70) * 1.4;
        pt.rot += pt.rs;
        pt.flip = 1 + 1.6 * (0.5 + 0.5 * Math.sin(now * 0.003 + pt.fp));
        drawPetal(ctx, pt.x, pt.y, pt.s, pt.rot, pt.c, pt.o * Math.min(1, (1 - p) * 2.6), pt.flip);
      });

      // ★ 严格同步：风前锋扫到画面正中 → 棋盘此刻浮上来
      if (!revealed && frontX >= w * 0.48) { revealed = true; onReveal && onReveal(); }

      if (p >= 1) finish(); else raf = requestAnimationFrame(frame);
    }
    raf = requestAnimationFrame(frame);
  }

  return { startBG, intro, isActive: () => active };
})();

Sakura.startBG();
