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
  const FINAL_ALPHA = 0.10;   // 樱花隐去后残留的极淡氛围
  const REVEAL_ALPHA = 0.32;  // 树"快隐去"到这个程度时，棋盘开始浮现

  let photo = null;
  function setPhotoAlpha(a) {
    if (!photo) photo = document.getElementById("bg-photo");
    if (!photo) return;
    photo.style.opacity = String(a);
    photo.style.filter = "saturate(" + (0.6 + a * 0.4) + ") blur(" + ((1 - a) * 2.2).toFixed(2) + "px)";
  }
  function resetPhoto() { setPhotoAlpha(1); }   // 开场前让树恢复清晰

  /* 单片樱花瓣：带顶端缺口 + 渐变 + 中脉，flip 模拟真实翻滚 */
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
        for (let i = 0; i < 10; i++) {
          petals.push({
            x: rand(-40, w * 1.02),
            y: rand(-30, h * 0.44),
            s: rand(4.5, 10.5),
            vx: rand(2.5, 8.5) * (0.45 + wind),
            vy: rand(0.5, 2.2),
            rot: rand(0, TAU), rs: rand(-0.05, 0.05),
            c: pick(PETAL_COLORS), o: rand(0.7, 1),
            flip: 1, fp: rand(0, TAU),
          });
        }
      }
      petals.forEach(pt => {
        pt.x += pt.vx + Math.sin(now * 0.0011 + pt.fp) * 0.6;
        pt.y += pt.vy + Math.sin(pt.x / 80) * 0.7;
        pt.rot += pt.rs;
        pt.flip = 1 + 1.4 * (0.5 + 0.5 * Math.sin(now * 0.0025 + pt.fp));
        drawPetal(ctx, pt.x, pt.y, pt.s, pt.rot, pt.c,
          pt.o * Math.min(1, (1 - p) * 2.4), pt.flip);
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
