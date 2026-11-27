/* ============================================================
 * 真实照片 ↔ 棋盘 交叉溶解（同一画面，两个"镜头"先后叠化）
 *   风吹 → 花瓣从树冠真实抖落 → 樱花照片缓缓隐去 →
 *   在树快隐去时，棋盘在原位淡入浮现
 *   无流水 / 无小草 / 无卡通风线 —— 追求真实照片质感
 * API: Sakura.intro(mode,onReveal,onDone) / Sakura.resetPhoto() / isActive()
 * ============================================================ */
const Sakura = (() => {
  "use strict";
  const DPR = Math.min(window.devicePixelRatio || 1, 2);
  const REDUCED = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const rand = (a, b) => a + Math.random() * (b - a);
  const pick = a => a[(Math.random() * a.length) | 0];
  const TAU = Math.PI * 2;

  const PETAL_COLORS = ["#ffd9e6", "#ffc6da", "#ffe9f1", "#f9b9d0", "#fff2f7"];
  const FINAL_ALPHA = 0.04;   // 樱花隐去后只留极淡痕迹，基本融入浅色背景
  const REVEAL_ALPHA = 0.30;  // 树"快隐去"到这个程度时，棋盘开始浮现

  let photo = null;
  function setPhotoAlpha(a) {
    if (!photo) photo = document.getElementById("bg-photo");
    if (!photo) return;
    photo.style.opacity = String(a);
    photo.style.filter = "saturate(" + (0.6 + a * 0.4) + ") blur(" + ((1 - a) * 2.2).toFixed(2) + "px)";
  }
  function resetPhoto() { setPhotoAlpha(1); }   // 开场前让树恢复清晰

  /* 预渲染花瓣贴图：每种颜色只画一次，运行时贴图旋转/缩放（帧率更稳） */
  const PETAL_SPRITES = PETAL_COLORS.map(c => {
    const size = 56;
    const cv = document.createElement("canvas");
    cv.width = cv.height = size;
    const cx = cv.getContext("2d");
    cx.translate(size / 2, size / 2);
    const r = size * 0.42;
    const g = cx.createLinearGradient(0, -r, 0, r);
    g.addColorStop(0, "#fff8fb");
    g.addColorStop(0.55, c);
    g.addColorStop(1, "rgba(226,130,165,.92)");
    cx.fillStyle = g;
    cx.beginPath();
    cx.moveTo(0, r);
    cx.bezierCurveTo(-r * 0.95, r * 0.3, -r * 0.92, -r * 0.5, -r * 0.44, -r * 0.72);
    cx.quadraticCurveTo(-r * 0.18, -r * 0.86, 0, -r * 0.5);
    cx.quadraticCurveTo(r * 0.18, -r * 0.86, r * 0.44, -r * 0.72);
    cx.bezierCurveTo(r * 0.92, -r * 0.5, r * 0.95, r * 0.3, 0, r);
    cx.fill();
    cx.globalAlpha = 0.35;
    cx.strokeStyle = "rgba(200,90,135,.8)";
    cx.lineWidth = 1;
    cx.beginPath(); cx.moveTo(0, r * 0.68); cx.lineTo(0, -r * 0.32); cx.stroke();
    return cv;
  });

  function drawPetal(ctx, x, y, s, rot, alpha, flip, ci) {
    ctx.save();
    ctx.translate(x, y); ctx.rotate(rot); ctx.scale(1, flip);
    ctx.globalAlpha = alpha;
    ctx.drawImage(PETAL_SPRITES[ci], -s, -s, s * 2, s * 2);
    ctx.restore();
  }

  // 照片透明度随进度：先清晰 → 风吹时缓缓隐去 → 残留极淡氛围
  function photoAlphaAt(p) {
    if (p < 0.10) return 1;
    if (p > 0.66) return FINAL_ALPHA;
    const t = (p - 0.10) / (0.66 - 0.10);
    const ease = t * t * (3 - 2 * t);           // smoothstep
    return 1 - (1 - FINAL_ALPHA) * ease;
  }

  let active = false;
  function intro(mode, onReveal, onDone) {
    if (active) return;
    active = true;
    resetPhoto();
    // 动画期间隐藏全部 UI，让樱花树完整占满画面
    document.body.classList.add("intro-playing");

    // 用户偏好减弱动效：直接呈现终态
    if (REDUCED) {
      setPhotoAlpha(FINAL_ALPHA);
      onReveal && onReveal(); onDone && onDone();
      active = false;
      return;
    }

    const cv = document.getElementById("sakura-overlay");
    const hint = document.getElementById("sakura-hint");
    const ctx = cv.getContext("2d");
    const w = window.innerWidth, h = window.innerHeight;
    cv.width = w * DPR; cv.height = h * DPR;
    cv.style.width = w + "px"; cv.style.height = h + "px";
    ctx.setTransform(DPR, 0, 0, DPR, 0, 0);

    const dur = mode === "full" ? 3600 : 2200;
    const start = performance.now();
    const petals = [];
    let revealed = false, done = false, raf = 0;

    hint.textContent = "🌸 点击任意处跳过";
    hint.classList.add("show");

    function finish() {
      if (done) return; done = true;
      cancelAnimationFrame(raf);
      setPhotoAlpha(FINAL_ALPHA);
      if (!revealed) { revealed = true; onReveal && onReveal(); }
      document.body.classList.remove("intro-playing");   // UI 淡入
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

      // 风力：起 → 强 → 缓
      const wind = p < 0.18 ? p / 0.18 : (p < 0.62 ? 1 : Math.max(0, 1 - (p - 0.62) / 0.38));

      // 花瓣从照片里的树冠带（画面上半）被风吹落
      const limit = mode === "full" ? 220 : 120;
      if (p < 0.62 && petals.length < limit) {
        for (let i = 0; i < 9; i++) {
          const s = rand(4.5, 11);
          petals.push({
            x: rand(-40, w * 1.02),
            y: rand(-30, h * 0.42),
            s,
            vx: rand(1.6, 6.5) * (0.45 + wind),
            vy: rand(0.35, 1.6),                 // 飘落为主，不急不缓
            rot: rand(0, TAU), rs: rand(-0.035, 0.035),
            ci: (Math.random() * PETAL_COLORS.length) | 0,
            o: rand(0.68, 1),
            sw: rand(0.25, 0.8) * (s / 7),       // 摆幅随花瓣大小变化，更真实
            fp: rand(0, TAU),
          });
        }
      }
      petals.forEach(pt => {
        pt.x += pt.vx * 0.7 + Math.sin(now * 0.0009 + pt.fp) * pt.sw;
        pt.y += pt.vy;
        pt.rot += pt.rs;
        pt.flip = 1 + 1.3 * (0.5 + 0.5 * Math.sin(now * 0.0022 + pt.fp));
        drawPetal(ctx, pt.x, pt.y, pt.s, pt.rot,
          pt.o * Math.min(1, (1 - p) * 2.4), pt.flip, pt.ci);
      });

      // 照片随进度隐去（交叉溶解的左半）
      const alpha = photoAlphaAt(p);
      setPhotoAlpha(alpha);

      // ★ 树快隐去时，棋盘在原位浮现（交叉溶解的右半）
      if (!revealed && alpha <= REVEAL_ALPHA) {
        revealed = true;
        onReveal && onReveal();
      }

      if (p >= 1) finish(); else raf = requestAnimationFrame(frame);
    }
    raf = requestAnimationFrame(frame);
  }

  return { intro, resetPhoto, isActive: () => active };
})();
