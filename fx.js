/* MUSIC-AI 3D / motion layer (fx.js)
   - Pseudo-3D field of floating music notes on a fixed canvas
   - Cursor parallax on the hero and 3D tilt on cards
   - Scroll progress bar
   No libraries. Pauses when the tab is hidden. Skips motion when the user prefers reduced motion. */
(function () {
  "use strict";

  var root = document.documentElement;
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var finePointer = window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  /* ── Scroll progress bar ─────────────────────────────── */
  var bar = document.createElement("div");
  bar.id = "fxProgress";
  bar.setAttribute("aria-hidden", "true");
  bar.style.position = "fixed";
  document.body.appendChild(bar);
  var progressQueued = false;
  function updateProgress() {
    progressQueued = false;
    var doc = document.documentElement;
    var max = Math.max(1, doc.scrollHeight - window.innerHeight);
    var p = Math.min(1, Math.max(0, window.scrollY / max));
    bar.style.setProperty("--fxp", p.toFixed(4));
  }
  window.addEventListener("scroll", function () {
    if (!progressQueued) { progressQueued = true; requestAnimationFrame(updateProgress); }
  }, { passive: true });
  updateProgress();

  root.classList.add("fx-on");
  /* Reduced motion: draw the 3D scene as a still frame (no loop), keep pointer-driven tilt.
     All continuous animations are turned off in fx.css for this setting. */

  /* ── 3D floating music-note field ────────────────────── */
  var canvas = document.createElement("canvas");
  canvas.id = "fxScene";
  canvas.setAttribute("aria-hidden", "true");
  document.body.appendChild(canvas);
  var ctx = canvas.getContext("2d");
  var dpr = Math.min(window.devicePixelRatio || 1, 2);
  var W = 0, H = 0;
  var pointer = { x: 0, y: 0, tx: 0, ty: 0 }; /* camera offset, smoothed */
  var scrollY = 0, scrollSmooth = 0;

  var GLYPHS = ["\u266A", "\u266B", "\u266C", "\u2669", "\u266D", "\u266F"];
  var COLORS = [
    [56, 189, 248],   /* sky */
    [52, 211, 153],   /* mint */
    [251, 191, 36],   /* gold */
    [251, 113, 133],  /* coral */
    [125, 211, 252]   /* light sky */
  ];
  var FOV = 700;
  var DEPTH = 1500;
  var RANGE_X = 1250;
  var RANGE_Y = 760;
  var notes = [];
  var noteCount = 0;

  function makeNote(initial) {
    var roll = Math.random();
    return {
      x: (Math.random() * 2 - 1) * RANGE_X,
      y: (Math.random() * 2 - 1) * RANGE_Y,
      z: initial ? Math.random() * DEPTH : DEPTH * (0.75 + Math.random() * 0.25),
      size: 7 + Math.random() * 15,
      glyph: roll < 0.16 ? GLYPHS[(Math.random() * GLYPHS.length) | 0] : null,
      color: COLORS[(Math.random() * COLORS.length) | 0],
      alpha: 0.25 + Math.random() * 0.5,
      rot: Math.random() * Math.PI * 2,
      spin: (Math.random() - 0.5) * 0.006,
      driftX: (Math.random() - 0.5) * 0.25,
      phase: Math.random() * Math.PI * 2,
      ring: roll > 0.86
    };
  }

  function resize() {
    W = window.innerWidth;
    H = window.innerHeight;
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.floor(W * dpr);
    canvas.height = Math.floor(H * dpr);
    canvas.style.width = W + "px";
    canvas.style.height = H + "px";
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    noteCount = W < 700 ? 34 : (W < 1100 ? 52 : 72);
    notes = [];
    for (var i = 0; i < noteCount; i++) notes.push(makeNote(true));
  }
  resize();
  window.addEventListener("resize", resize, { passive: true });

  function onPointer(e) {
    pointer.tx = (e.clientX / Math.max(1, W) - 0.5) * 2;
    pointer.ty = (e.clientY / Math.max(1, H) - 0.5) * 2;
    /* Hero parallax values (used by fx.css). */
    var visual = document.querySelector(".hero-visual");
    if (visual) {
      visual.style.transform =
        "rotateY(" + (pointer.tx * -4).toFixed(2) + "deg) rotateX(" + (pointer.ty * 3).toFixed(2) + "deg)";
    }
    var glowA = document.querySelector(".hero-glow-a");
    var glowB = document.querySelector(".hero-glow-b");
    if (glowA) glowA.style.transform = "translate3d(" + (pointer.tx * 22).toFixed(1) + "px," + (pointer.ty * 16).toFixed(1) + "px,0)";
    if (glowB) glowB.style.transform = "translate3d(" + (pointer.tx * -26).toFixed(1) + "px," + (pointer.ty * -18).toFixed(1) + "px,0)";
    if (reduce && !pointerQueued) {
      pointerQueued = true;
      requestAnimationFrame(function () { pointerQueued = false; drawOnce(); });
    }
  }
  var pointerQueued = false;
  window.addEventListener("pointermove", onPointer, { passive: true });

  window.addEventListener("scroll", function () {
    scrollY = window.scrollY;
    if (reduce) drawOnce();
  }, { passive: true });

  var running = true;
  if (!reduce) {
    document.addEventListener("visibilitychange", function () {
      running = !document.hidden;
      if (running) { last = performance.now(); requestAnimationFrame(frame); }
    });
  }

  var last = performance.now();
  var time = 0;

  function frame(now) {
    if (!running) return;
    var dt = reduce ? 0 : Math.min(48, now - last);
    if (!reduce) last = now;
    time += dt;

    pointer.x += (pointer.tx - pointer.x) * 0.05;
    pointer.y += (pointer.ty - pointer.y) * 0.05;
    scrollSmooth += (scrollY - scrollSmooth) * 0.06;

    ctx.clearRect(0, 0, W, H);

    var cx = W * 0.5 + pointer.x * 46;
    var cy = H * 0.46 + pointer.y * 30 - (scrollSmooth * 0.06 % 120);
    var speed = dt * 0.045;

    for (var i = 0; i < notes.length; i++) {
      var n = notes[i];
      n.z -= speed;
      n.x += n.driftX + Math.sin(time * 0.0004 + n.phase) * 0.25;
      n.rot += n.spin;
      if (n.z < -120) { notes[i] = makeNote(false); continue; }
      if (n.z > DEPTH) { n.z = DEPTH; }

      var scale = FOV / (FOV + n.z);
      var sx = cx + n.x * scale;
      var sy = cy + n.y * scale;
      if (sx < -80 || sx > W + 80 || sy < -80 || sy > H + 80) continue;

      var size = n.size * scale;
      var fade = Math.max(0, Math.min(1, (DEPTH - n.z) / 520)) * Math.min(1, n.z / 220 + 0.35);
      var a = n.alpha * fade;
      if (a <= 0.01) continue;
      var c = n.color;
      var rgb = c[0] + "," + c[1] + "," + c[2];

      if (n.glyph) {
        ctx.save();
        ctx.translate(sx, sy);
        ctx.rotate(n.rot);
        ctx.font = (size * 1.7).toFixed(1) + "px 'Segoe UI Symbol', 'Noto Sans Symbols', system-ui, sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.shadowColor = "rgba(" + rgb + ",0.9)";
        ctx.shadowBlur = 14 * scale;
        ctx.fillStyle = "rgba(" + rgb + "," + a.toFixed(3) + ")";
        ctx.fillText(n.glyph, 0, 0);
        ctx.restore();
      } else if (n.ring) {
        ctx.beginPath();
        ctx.strokeStyle = "rgba(" + rgb + "," + (a * 0.8).toFixed(3) + ")";
        ctx.lineWidth = Math.max(0.6, 1.4 * scale);
        ctx.arc(sx, sy, size * 1.5, 0, Math.PI * 2);
        ctx.stroke();
      } else {
        var r = Math.max(0.7, size * 0.42);
        var g = ctx.createRadialGradient(sx, sy, 0, sx, sy, r * 4.2);
        g.addColorStop(0, "rgba(" + rgb + "," + a.toFixed(3) + ")");
        g.addColorStop(0.35, "rgba(" + rgb + "," + (a * 0.35).toFixed(3) + ")");
        g.addColorStop(1, "rgba(" + rgb + ",0)");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(sx, sy, r * 4.2, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = "rgba(255,255,255," + (a * 0.75).toFixed(3) + ")";
        ctx.beginPath();
        ctx.arc(sx, sy, r * 0.55, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    if (!reduce) requestAnimationFrame(frame);
  }

  function drawOnce() {
    pointer.x = pointer.tx;
    pointer.y = pointer.ty;
    scrollSmooth = scrollY;
    frame(performance.now());
  }

  if (reduce) {
    drawOnce();
    window.addEventListener("resize", function () { drawOnce(); });
  } else {
    requestAnimationFrame(frame);
  }

  /* ── 3D tilt + glare on cards ────────────────────────── */
  if (!finePointer) return;

  var tiltSelector = ".card, .scope-card, .glass, .objective, .journey-panel, .cap-block, " +
    ".links-panel, .mood-demo, .arch, .insight, .gap-banner, .service-grid, " +
    ".pipeline, .info-card, .cta-inner, .studio-card, .rec-item";
  var MAX_TILT = 6;
  var MAX_TILT_WIDTH = 720; /* wide panels and tables stay flat for easy reading */

  function bindTilt(el) {
    if (el.dataset.fxTilt === "1") return;
    el.dataset.fxTilt = "1";
    el.classList.add("fx-tilt");
    el.addEventListener("pointermove", function (e) {
      if (e.pointerType === "touch") return;
      /* Never tilt a card that is still hidden for its scroll reveal. */
      if (el.classList.contains("reveal") && !el.classList.contains("visible")) return;
      var r = el.getBoundingClientRect();
      /* Small cards and panels only: wide blocks and tables stay flat. */
      if (r.width > MAX_TILT_WIDTH) return;
      var px = (e.clientX - r.left) / Math.max(1, r.width);
      var py = (e.clientY - r.top) / Math.max(1, r.height);
      var rx = (0.5 - py) * MAX_TILT * 2;
      var ry = (px - 0.5) * MAX_TILT * 2;
      el.style.transform =
        "perspective(900px) rotateX(" + rx.toFixed(2) + "deg) rotateY(" + ry.toFixed(2) + "deg) translateZ(6px)";
      el.style.setProperty("--gx", (px * 100).toFixed(1) + "%");
      el.style.setProperty("--gy", (py * 100).toFixed(1) + "%");
      el.classList.add("fx-tilting");
    });
    el.addEventListener("pointerleave", function () {
      el.style.transform = "";
      el.classList.remove("fx-tilting");
    });
  }

  function scanTilt() {
    var els = document.querySelectorAll(tiltSelector);
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      /* Skip tables and any panel that contains a table. */
      if (el.matches("table, .table-wrap, .eval-table, .lit-table") || el.querySelector("table")) continue;
      bindTilt(el);
    }
  }
  scanTilt();

  /* New nodes (journey panels, mood results) get tilt as they appear. */
  if ("MutationObserver" in window) {
    var mo = new MutationObserver(function () { scanTilt(); });
    mo.observe(document.body, { childList: true, subtree: true });
  }

  /* ── Magnetic buttons ────────────────────────────────── */
  var magnets = document.querySelectorAll(".btn-primary, .btn-small, .nav-studio");
  for (var m = 0; m < magnets.length; m++) {
    (function (el) {
      el.addEventListener("pointermove", function (e) {
        if (e.pointerType === "touch") return;
        var r = el.getBoundingClientRect();
        var dx = (e.clientX - (r.left + r.width / 2)) / Math.max(1, r.width);
        var dy = (e.clientY - (r.top + r.height / 2)) / Math.max(1, r.height);
        el.style.transform = "translate3d(" + (dx * 5).toFixed(1) + "px," + (dy * 4 - 2).toFixed(1) + "px,0)";
      });
      el.addEventListener("pointerleave", function () { el.style.transform = ""; });
    })(magnets[m]);
  }
})();
