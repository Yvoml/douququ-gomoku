/* ============================================================
 * 樱花场景 · 开场动画（Canvas 插画式重绘，配色取自用户照片）
 *   - Sakura.startBG()                 常驻背景：蓝天/樱花树/草地/小径 + 飘落花瓣
 *   - Sakura.intro(mode, onReveal,...) 开场动画：一阵风横扫，花瓣吹散，棋盘浮现
 *     mode: 'full'（首次进入 ~2.6s）/ 'short'（每局开始 ~1.5s）
 * ============================================================ */
const Sakura = (() => {
  const DPR = Math.min(window.devicePixelRatio || 1, 2);
  const REDUCED = window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const PINK = ["#ffd7e3", "#ffc2d6", "#ffe6ee", "#f9b3cb", "#fff0f5"];
  const rand = (a, b) => a + Math.random() * (b - a);
  const pick = arr => arr[(Math.random() * arr.length) | 0];

  /* ---------------- 常驻背景场景 ---------------- */
  let bgCv, bgCtx, W = 0, H = 0;
  let canopy = [], grassDots = [], houses = [], petals = [];
  let running = false;

  function resize() {
    W = window.innerWidth; H = window.innerHeight;
    bgCv.width = W * DPR; bgCv.height = H * DPR;
    bgCv.style.width = W + "px"; bgCv.style.height = H + "px";
    bgCtx.setTransform(DPR, 0, 0, DPR, 0, 0);
    buildScene();
  }

  function buildScene() {
    // 樱花树冠：以 (cx, cy) 为中心的多层粉色花簇（外层深粉打底，内层粉白提亮）
    canopy = [];
    const cx = W * 0.66, cy = H * 0.20, spreadX = W * 0.42, spreadY = H * 0.22;
    for (let pass = 0; pass < 2; pass++) {
      const n = pass === 0 ? 55 : 85;
      for (let i = 0; i < n; i++) {
        canopy.push({
          dx: rand(-spreadX, spreadX * 0.7) + rand(-30, 30),
          dy: rand(-spreadY, spreadY) * Math.sqrt(1 - Math.min(1, Math.abs(i) / n)),
          r: pass === 0 ? rand(24, 52) : rand(10, 26),
          c: pass === 0 ? pick(["#f9b3cb", "#f8a9c4", "#fbc0d4"]) : pick(["#ffd7e3", "#ffe6ee", "#fff0f5", "#ffc2d6"]),
          o: rand(0.8, 1),
        });
      }
    }
    // 地平线上的小屋剪影
    houses = [];
    let hx = W * 0.02;
    while (hx < W * 0.45) {
      const wHouse = rand(60, 130), hHouse = rand(28, 58);
      houses.push({ x: hx, w: wHouse, h: hHouse });
      hx += wHouse + rand(18, 70);
    }
    // 草地上的落花点
    grassDots = [];
    for (let i = 0; i < 140; i++) {
      grassDots.push({
        x: rand(0, W), y: rand(H * 0.64, H),
        s: rand(1.5, 4), rot: rand(0, Math.PI),
        c: pick(["rgba(255,255,255,.8)", "rgba(255,205,222,.9)", "rgba(255,236,243,.9)"]),
      });
    }
    // 飘落中的花瓣
    petals = [];
    for (let i = 0; i < 48; i++) petals.push(newPetal(true));
  }

  function newPetal(anywhere) {
    return {
      x: rand(-40, W * 0.85),
      y: anywhere ? rand(0, H) : rand(-60, -10),
      s: rand(4, 9),
      rot: rand(0, Math.PI * 2),
      rs: rand(-0.06, 0.06),
      vy: rand(0.5, 1.6),
      ph: rand(0, Math.PI * 2),
      c: pick(PINK),
      o: rand(0.7, 1),
    };
  }

  function drawPetal(ctx, x, y, s, rot, color, alpha) {
    ctx.save();
    ctx.translate(x, y); ctx.rotate(rot);
    ctx.globalAlpha = alpha;
    ctx.beginPath();
    ctx.moveTo(0, -s);
    ctx.bezierCurveTo(s * 0.9, -s * 0.35, s * 0.65, s * 0.75, 0, s);
    ctx.bezierCurveTo(-s * 0.65, s * 0.75, -s * 0.9, -s * 0.35, 0, -s);
    ctx.fillStyle = color;
    ctx.fill();
    // 花瓣中脉
    ctx.globalAlpha = alpha * 0.35;
    ctx.strokeStyle = "rgba(200,110,145,.8)";
    ctx.lineWidth = 0.6;
    ctx.beginPath(); ctx.moveTo(0, -s * 0.5); ctx.lineTo(0, s * 0.6); ctx.stroke();
    ctx.restore();
  }

  function scene(t) {
    const ctx = bgCtx;
    // 天空（照片的晴空蓝）
    const sky = ctx.createLinearGradient(0, 0, 0, H * 0.68);
    sky.addColorStop(0, "#1e6fd0");
    sky.addColorStop(0.55, "#4a97e6");
    sky.addColorStop(1, "#9fd4f7");
    ctx.fillStyle = sky;
    ctx.fillRect(0, 0, W, H * 0.68);
    // 云
    ctx.save();
    ctx.globalAlpha = 0.5;
    ctx.fillStyle = "#ffffff";
    [[0.15, 0.10, 90], [0.4, 0.06, 60], [0.85, 0.14, 110]].forEach(([rx, ry, r]) => {
      ctx.beginPath();
      ctx.ellipse(((rx * W) + t * 0.006) % (W + 200) - 100, ry * H, r, r * 0.32, 0, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.restore();

    // 草地
    const grass = ctx.createLinearGradient(0, H * 0.6, 0, H);
    grass.addColorStop(0, "#8cc95e");
    grass.addColorStop(0.5, "#5fae3f");
    grass.addColorStop(1, "#3e8a2b");
    ctx.fillStyle = grass;
    ctx.fillRect(0, H * 0.62, W, H * 0.38);

    // 小屋
    houses.forEach(hs => {
      const baseY = H * 0.62 + 6;
      ctx.fillStyle = "#f4f1ea";
      ctx.fillRect(hs.x, baseY - hs.h, hs.w, hs.h);
      ctx.fillStyle = "#8a99a8";
      ctx.beginPath();
      ctx.moveTo(hs.x - 6, baseY - hs.h);
      ctx.lineTo(hs.x + hs.w / 2, baseY - hs.h - hs.h * 0.45);
      ctx.lineTo(hs.x + hs.w + 6, baseY - hs.h);
      ctx.closePath(); ctx.fill();
    });

    // 石径（透视梯形）
    ctx.fillStyle = "#cfd3d8";
    ctx.beginPath();
    ctx.moveTo(W * 0.435, H * 0.62);
    ctx.lineTo(W * 0.505, H * 0.62);
    ctx.lineTo(W * 0.62, H);
    ctx.lineTo(W * 0.30, H);
    ctx.closePath(); ctx.fill();
    ctx.fillStyle = "rgba(255,214,228,.5)";
    for (let i = 0; i < 26; i++) {
      const yy = H * (0.64 + 0.36 * ((i * 137) % 100) / 100);
      const xx = W * (0.4 + 0.16 * ((i * 89) % 100) / 100) + (yy - H * 0.62) / H * W * 0.08;
      ctx.beginPath(); ctx.ellipse(xx, yy, 4, 2.4, 0.4, 0, Math.PI * 2); ctx.fill();
    }

    // 树干（右侧，向上弯曲）
    const sway = Math.sin(t / 1500) * 9;
    const trunkX = W * 0.72, canopyCX = W * 0.64 + sway, canopyCY = H * 0.20 + sway * 0.3;
    ctx.strokeStyle = "#5a4436";
    ctx.lineCap = "round";
    ctx.lineWidth = Math.max(14, W * 0.02);
    ctx.beginPath();
    ctx.moveTo(W * 0.80, H);
    ctx.bezierCurveTo(trunkX + 10, H * 0.78, trunkX - 10, H * 0.52, canopyCX + 20, canopyCY + 60);
    ctx.stroke();
    ctx.lineWidth = 7;
    ctx.beginPath();
    ctx.moveTo(canopyCX + 20, canopyCY + 60);
    ctx.quadraticCurveTo(canopyCX - 60, canopyCY + 40, canopyCX - 130, canopyCY + 30);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(canopyCX + 20, canopyCY + 60);
    ctx.quadraticCurveTo(canopyCX + 90, canopyCY + 30, canopyCX + 150, canopyCY + 10);
    ctx.stroke();

    // 花簇（多层圆斑 + 光影）
    canopy.forEach(b => {
      const x = canopyCX + b.dx, y = canopyCY + b.dy;
      const g = ctx.createRadialGradient(x - b.r * 0.3, y - b.r * 0.3, b.r * 0.1, x, y, b.r);
      g.addColorStop(0, "#ffffff");
      g.addColorStop(0.5, b.c);
      g.addColorStop(1, "rgba(249,179,203,.65)");
      ctx.globalAlpha = b.o;
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(x, y, b.r, 0, Math.PI * 2); ctx.fill();
    });
    ctx.globalAlpha = 1;

    // 草地落花
    grassDots.forEach(d => {
      ctx.save(); ctx.translate(d.x, d.y); ctx.rotate(d.rot);
      ctx.fillStyle = d.c;
      ctx.beginPath(); ctx.ellipse(0, 0, d.s, d.s * 0.5, 0, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    });

    // 飘落的花瓣
    petals.forEach(p => {
      p.y += p.vy;
      p.x += Math.sin(t / 900 + p.ph) * 0.7 + 0.25;
      p.rot += p.rs;
      if (p.y > H + 20 || p.x > W + 30) Object.assign(p, newPetal(false));
      drawPetal(ctx, p.x, p.y, p.s, p.rot, p.c, p.o);
    });
  }

  function loopBG(t) {
    if (!running) return;
    scene(t);
    requestAnimationFrame(loopBG);
  }

  function startBG() {
    bgCv = document.getElementById("bg-scene");
    if (!bgCv || running) return;
    bgCtx = bgCv.getContext("2d");
    resize();
    window.addEventListener("resize", resize);
    running = true;
    requestAnimationFrame(loopBG);
  }

  /* ---------------- 开场动画：风吹花瓣散 → 棋盘浮现 ---------------- */
  let active = false;

  function intro(mode, onReveal, onDone) {
    if (active || REDUCED) {           // 动画中重复触发 or 用户偏好减弱动效：直接显示
      onReveal && onReveal(); onDone && onDone();
      return;
    }
    active = true;
    const cv = document.getElementById("sakura-overlay");
    const hint = document.getElementById("sakura-hint");
    const ctx = cv.getContext("2d");
    const w = window.innerWidth, h = window.innerHeight;
    cv.width = w * DPR; cv.height = h * DPR;
    cv.style.width = w + "px"; cv.style.height = h + "px";
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);

    const dur = mode === "full" ? 2600 : 1500;
    const N = mode === "full" ? 340 : 150;
    const gust = [];   // 被风吹的花瓣
    const streaks = []; // 风的流线
    const start = performance.now();
    let revealed = false, done = false, raf = 0;

    hint.textContent = "🌸 点击任意处跳过";
    hint.classList.add("show");

    function finish() {
      if (done) return;
      done = true;
      cancelAnimationFrame(raf);
      if (!revealed) { revealed = true; onReveal && onReveal(); }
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

      // 风力曲线：快速增强 → 缓慢衰减
      const wind = p < 0.15 ? p / 0.15 : Math.max(0, 1 - (p - 0.15) / 0.85);

      // 生成被吹散的花瓣（从树冠区域向右下飞）
      if (p < 0.5 && gust.length < N) {
        for (let i = 0; i < 14; i++) {
          gust.push({
            x: rand(-w * 0.05, w * 0.55),
            y: rand(0, h * 0.5),
            s: rand(5, 12),
            vx: rand(6, 15) * (0.5 + wind),
            vy: rand(0.5, 3.5),
            rot: rand(0, Math.PI * 2),
            rs: rand(-0.25, 0.25),
            c: pick(PINK),
            o: rand(0.75, 1),
          });
        }
      }
      // 风的流线
      if (p < 0.45 && Math.random() < 0.5 && streaks.length < 14) {
        streaks.push({ x: -rand(100, 400), y: rand(h * 0.08, h * 0.6), len: rand(120, 320), sp: rand(14, 26), o: rand(0.18, 0.4) });
      }

      // 流线绘制
      streaks.forEach(s => {
        s.x += s.sp;
        ctx.strokeStyle = "rgba(255,255,255," + s.o + ")";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(s.x, s.y);
        ctx.quadraticCurveTo(s.x + s.len * 0.5, s.y - 8, s.x + s.len, s.y);
        ctx.stroke();
      });
      for (let i = streaks.length - 1; i >= 0; i--) if (streaks[i].x > w) streaks.splice(i, 1);

      // 花瓣物理
      gust.forEach(pt => {
        pt.x += pt.vx * (0.4 + wind);
        pt.y += pt.vy + Math.sin(pt.x / 60) * 1.6;
        pt.rot += pt.rs;
        drawPetal(ctx, pt.x, pt.y, pt.s, pt.rot, pt.c, pt.o * Math.min(1, (1 - p) * 3));
      });

      // 棋盘浮现（进度 50% 时触发）
      if (p >= 0.5 && !revealed) { revealed = true; onReveal && onReveal(); }

      if (p >= 1) finish();
      else raf = requestAnimationFrame(frame);
    }
    raf = requestAnimationFrame(frame);
  }

  return { startBG, intro, isActive: () => active };
})();

// 启动常驻背景
Sakura.startBG();
