/* HOLO DECK — webcam hand-gesture panel demo
   MediaPipe HandLandmarker (self-hosted wasm + model) with a custom gesture layer. */

const app = document.getElementById('app');
const video = document.getElementById('cam');
const stage = document.getElementById('stage');
const fx = document.getElementById('fx');
const ctx = fx.getContext('2d');

const statTrack = document.getElementById('stat-track');
const statFps = document.getElementById('stat-fps');
const statRes = document.getElementById('stat-res');

const overlayStart = document.getElementById('overlay-start');
const overlayHelp = document.getElementById('overlay-help');
const overlayError = document.getElementById('overlay-error');
const btnStart = document.getElementById('btn-start');
const btnRetry = document.getElementById('btn-retry');
const startNote = document.getElementById('start-note');

/* ------------------------------------------------------------------ */
/* utilities                                                           */
/* ------------------------------------------------------------------ */

const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const lerp = (a, b, t) => a + (b - a) * t;
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);

/** One Euro filter — smooth pointer with little lag. */
class LowPass {
  constructor(a) { this.a = a; this.v = 0; this.init = false; }
  next(v) {
    if (!this.init) { this.v = v; this.init = true; return v; }
    this.v += this.a * (v - this.v);
    return this.v;
  }
}
class OneEuro {
  constructor({ minCutoff = 1.9, beta = 0.28, dCutoff = 1.0 } = {}) {
    this.minCutoff = minCutoff;
    this.beta = beta;
    this.dCutoff = dCutoff;
    this.xf = new LowPass(1);
    this.dxf = new LowPass(1);
    this.prev = null;
    this.t = 0;
  }
  alpha(cutoff, dt) {
    const tau = 1 / (2 * Math.PI * cutoff);
    return 1 / (1 + tau / dt);
  }
  filter(v, t) {
    if (this.prev === null) { this.prev = v; this.t = t; return v; }
    const dt = Math.max(1e-3, (t - this.t) / 1000);
    this.t = t;
    const dv = (v - this.prev) / dt;
    this.prev = v;
    const edv = this.dxf.next(dv);
    const cutoff = this.minCutoff + this.beta * Math.abs(edv);
    this.xf.a = this.alpha(cutoff, dt);
    return this.xf.next(v);
  }
}

/* ------------------------------------------------------------------ */
/* panels                                                              */
/* ------------------------------------------------------------------ */

const LAYOUT = [
  { fx: 0.06, fy: 0.17 },
  { fx: 0.68, fy: 0.12 },
  { fx: 0.10, fy: 0.57 },
  { fx: 0.66, fy: 0.56 },
];

const PANELS = [...document.querySelectorAll('.panel')].map((el, i) => {
  el.style.animationDelay = `${0.1 + i * 0.08}s`;
  return {
    i, el,
    x: 0, y: 0, w: el.offsetWidth, h: el.offsetHeight,
    tx: 0, ty: 0,
    scale: 1, rot: 0,
    z: Number(el.dataset.z) || 1,
    near: false,
    dwell: 0,
  };
});

let zTop = 10;

function measurePanels() {
  for (const p of PANELS) {
    p.w = p.el.offsetWidth;
    p.h = p.el.offsetHeight;
  }
}

function transformOf(p) {
  return `translate3d(${p.x.toFixed(2)}px, ${p.y.toFixed(2)}px, 0) scale(${p.scale.toFixed(3)}) rotate(${p.rot.toFixed(2)}deg)`;
}

function applyPanel(p) {
  p.el.style.transform = transformOf(p);
}

function layoutPanels() {
  const W = stage.clientWidth;
  const H = stage.clientHeight;
  zTop = 10;
  measurePanels();
  PANELS.forEach((p, i) => {
    const L = LAYOUT[i] || { fx: 0.1, fy: 0.2 };
    p.scale = 1;
    p.rot = 0;
    p.x = clamp(L.fx * W, 10, Math.max(10, W - p.w - 10));
    p.y = clamp(L.fy * H, 86, Math.max(86, H - p.h - 72));
    p.tx = p.x;
    p.ty = p.y;
    p.z = Number(p.el.dataset.z) || 1;
    p.el.style.zIndex = p.z;
    p.el.style.transform = transformOf(p);
  });
}

function raisePanel(p) {
  p.z = ++zTop;
  p.el.style.zIndex = p.z;
}

function panelRect(p) {
  return { x: p.x, y: p.y, w: p.w * p.scale, h: p.h * p.scale };
}

function hitPanel(x, y) {
  let best = null;
  for (const p of PANELS) {
    const r = panelRect(p);
    const pad = 16; // forgiving target for a jittery hand
    if (x > r.x - pad && x < r.x + r.w + pad && y > r.y - pad && y < r.y + r.h + pad) {
      if (!best || p.z > best.z) best = p;
    }
  }
  return best;
}

/* mouse / touch fallback drag — keeps the page usable without a camera */
let mouseDrag = null;
for (const p of PANELS) {
  p.el.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    raisePanel(p);
    p.el.classList.add('is-grabbed');
    mouseDrag = { p, dx: e.clientX - p.x, dy: e.clientY - p.y };
    try { p.el.setPointerCapture(e.pointerId); } catch (_) {}
    wakeCursor(e.clientX, e.clientY);
  });
  p.el.addEventListener('pointermove', (e) => {
    if (!mouseDrag || mouseDrag.p !== p) return;
    p.x = clamp(e.clientX - mouseDrag.dx, 6, stage.clientWidth - p.w * p.scale - 6);
    p.y = clamp(e.clientY - mouseDrag.dy, 74, stage.clientHeight - p.h * p.scale - 66);
    p.tx = p.x;
    p.ty = p.y;
    applyPanel(p);
  });
  const end = (e) => {
    if (!mouseDrag || mouseDrag.p !== p) return;
    p.el.classList.remove('is-grabbed');
    p.tx = p.x;
    p.ty = p.y;
    mouseDrag = null;
    try { p.el.releasePointerCapture(e.pointerId); } catch (_) {}
  };
  p.el.addEventListener('pointerup', end);
  p.el.addEventListener('pointercancel', end);
}

/* ------------------------------------------------------------------ */
/* canvas                                                              */
/* ------------------------------------------------------------------ */

let vw = window.innerWidth;
let vh = window.innerHeight;

function resizeCanvas() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  vw = window.innerWidth;
  vh = window.innerHeight;
  fx.width = Math.round(vw * dpr);
  fx.height = Math.round(vh * dpr);
  fx.style.width = vw + 'px';
  fx.style.height = vh + 'px';
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}

window.addEventListener('resize', () => {
  const oldW = stage.clientWidth;
  const oldH = stage.clientHeight;
  resizeCanvas();
  const W = stage.clientWidth;
  const H = stage.clientHeight;
  if (oldW > 0 && oldH > 0) {
    const sx = W / oldW;
    const sy = H / oldH;
    for (const p of PANELS) {
      p.x = clamp(p.x * sx, 6, Math.max(6, W - p.w - 6));
      p.y = clamp(p.y * sy, 74, Math.max(74, H - p.h - 66));
      p.tx = p.x;
      p.ty = p.y;
      applyPanel(p);
    }
  }
});

resizeCanvas();
layoutPanels();

/* video (object-fit: cover, mirrored) → screen coordinates */
function toScreen(px, py) {
  const w = video.videoWidth || 640;
  const h = video.videoHeight || 480;
  const s = Math.max(vw / w, vh / h);
  const dw = w * s;
  const dh = h * s;
  const ox = (vw - dw) / 2;
  const oy = (vh - dh) / 2;
  return { x: vw - (ox + px * s), y: oy + py * s };
}

/* ------------------------------------------------------------------ */
/* hand analysis                                                       */
/* ------------------------------------------------------------------ */

const FINGERS = [
  { name: 'index', pip: 6, tip: 8 },
  { name: 'middle', pip: 10, tip: 12 },
  { name: 'ring', pip: 14, tip: 16 },
  { name: 'pinky', pip: 18, tip: 20 },
];

function analyzeHand(lm) {
  const w = video.videoWidth || 640;
  const h = video.videoHeight || 480;
  const p = (i) => ({ x: lm[i].x * w, y: lm[i].y * h });

  const wrist = p(0);
  const palm = Math.max(1, dist(wrist, p(9)));

  const fingers = {};
  for (const f of FINGERS) {
    fingers[f.name] = dist(p(f.tip), wrist) > dist(p(f.pip), wrist) * 1.08;
  }

  const thumb = p(4);
  const indexTip = p(8);
  const pinchNorm = dist(thumb, indexTip) / palm;

  const pinchPoint = { x: (thumb.x + indexTip.x) / 2, y: (thumb.y + indexTip.y) / 2 };
  const palmPoint = {
    x: (p(0).x + p(5).x + p(9).x * 2 + p(13).x + p(17).x) / 6,
    y: (p(0).y + p(5).y + p(9).y * 2 + p(13).y + p(17).y) / 6,
  };

  return {
    fingers,
    palm,
    pinchNorm,
    pinchPoint,
    palmPoint,
    pointing: fingers.index && !fingers.middle && !fingers.ring && !fingers.pinky,
    fist: !fingers.index && !fingers.middle && !fingers.ring && !fingers.pinky,
    screen: lm.map((q) => toScreen(q.x * w, q.y * h)),
  };
}

/* ------------------------------------------------------------------ */
/* state                                                               */
/* ------------------------------------------------------------------ */

const S = {
  live: false,
  landmarker: null,
  stream: null,
  tracks: [],
  grab: null,      // { panel, dx, dy, offCx, offCy }
  two: null,       // two-hand transform baseline
  lastVideoTime: -1,
  lastTs: 0,
  fps: 0,
  infer: 0,
  delegate: '',
  detection: { landmarks: [] },
};

const CURSOR = { x: 0, y: 0, active: false, alpha: 0, mode: 'none', trail: [], lastSeen: 0 };
const filt = {
  x: new OneEuro({ minCutoff: 2.0, beta: 0.3 }),
  y: new OneEuro({ minCutoff: 2.0, beta: 0.3 }),
};

function wakeCursor(x, y) {
  if (!CURSOR.active) {
    CURSOR.x = x; CURSOR.y = y;
    filt.x.prev = x; filt.y.prev = y;
  }
  CURSOR.active = true;
  CURSOR.lastSeen = performance.now();
}

const PINCH_ON = 0.52;
const PINCH_OFF = 0.74;

/* ------------------------------------------------------------------ */
/* loop                                                                */
/* ------------------------------------------------------------------ */

const FPS_WINDOW = [];
let lastHud = 0;
let nextGrabEdgeGuard = 0;

function frame(now) {
  requestAnimationFrame(frame);
  if (!S.live || !S.landmarker) return;

  detect(now);
  updateGesture(now);
  render(now);
  updateHud(now);
}

function detect(now) {
  if (video.readyState < 2 || !video.videoWidth) return;
  if (video.currentTime === S.lastVideoTime) return;
  S.lastVideoTime = video.currentTime;

  const ts = Math.max(now, S.lastTs + 1);
  S.lastTs = ts;

  const t0 = performance.now();
  try {
    S.detection = S.landmarker.detectForVideo(video, ts) || { landmarks: [] };
  } catch (err) {
    console.warn('detectForVideo failed', err);
    return;
  }
  S.infer = lerp(S.infer || 0, performance.now() - t0, 0.2);

  FPS_WINDOW.push(now);
  while (FPS_WINDOW.length && now - FPS_WINDOW[0] > 1000) FPS_WINDOW.shift();
  S.fps = FPS_WINDOW.length;
}

/* ------------------------------------------------------------------ */
/* gestures                                                            */
/* ------------------------------------------------------------------ */

function pinchPointOf(t) {
  return toScreen(t.pinchPoint.x, t.pinchPoint.y);
}

function updateGesture(now) {
  const hands = (S.detection.landmarks || []).map(analyzeHand);

  /* match detections to tracks so pinch state survives between frames */
  const pool = S.tracks.slice();
  const next = [];
  for (const hd of hands) {
    let bestI = -1;
    let bestD = 220 * 220;
    for (let i = 0; i < pool.length; i++) {
      const t = pool[i];
      const d = (t.palmPoint.x - hd.palmPoint.x) ** 2 + (t.palmPoint.y - hd.palmPoint.y) ** 2;
      if (d < bestD) { bestD = d; bestI = i; }
    }
    let track;
    if (bestI >= 0) {
      track = pool.splice(bestI, 1)[0];
      Object.assign(track, hd);
    } else {
      track = { ...hd, pinching: false, fistT: 0, edge: false };
    }
    track.seen = now;

    const wasPinching = track.pinching;
    if (!track.pinching && track.pinchNorm < PINCH_ON) track.pinching = true;
    else if (track.pinching && track.pinchNorm > PINCH_OFF) track.pinching = false;
    track.edge = track.pinching && !wasPinching;

    track.fistT = track.fist ? track.fistT + 16 : 0;
    next.push(track);
  }
  S.tracks = next;

  const alive = S.tracks.filter((t) => now - t.seen < 240);
  const pinching = alive.filter((t) => t.pinching && !t.fistT);
  const pointing = alive.filter((t) => t.pointing);

  /* ---- cursor source ---- */
  let src = null;
  let mode = 'none';
  if (pinching.length) {
    src = pinchPointOf(pinching[0]);
    mode = 'pinch';
  } else if (pointing.length) {
    src = pointing[0].screen[8];
    mode = 'point';
  } else if (alive.length) {
    src = toScreen(alive[0].palmPoint.x, alive[0].palmPoint.y);
    mode = 'palm';
  }

  if (src) {
    CURSOR.x = filt.x.filter(src.x, now);
    CURSOR.y = filt.y.filter(src.y, now);
    CURSOR.active = true;
    CURSOR.mode = mode;
    CURSOR.lastSeen = now;
    CURSOR.trail.push({ x: CURSOR.x, y: CURSOR.y, t: now });
    if (CURSOR.trail.length > 8) CURSOR.trail.shift();
  } else {
    CURSOR.active = false;
    CURSOR.mode = 'none';
    CURSOR.trail.length = 0;
  }
  const visible = CURSOR.active && now - CURSOR.lastSeen < 350;
  CURSOR.alpha = lerp(CURSOR.alpha, visible ? 1 : 0, 0.2);

  /* ---- grab, drag, two-hand transform ---- */
  const primary = pinching[0] || null;
  const twoHands = pinching.length >= 2 ? pinching.slice(0, 2) : null;

  if (S.grab) {
    if (!primary || primary.fistT > 150) {
      dropPanel();
    } else if (twoHands) {
      if (!S.two) startTwoHand(twoHands, S.grab.panel);
      else applyTwoHand(twoHands);
    } else {
      if (S.two) stopTwoHand();
      const p = S.grab.panel;
      p.tx = clamp(CURSOR.x - S.grab.dx, 4, stage.clientWidth - p.w * p.scale - 4);
      p.ty = clamp(CURSOR.y - S.grab.dy, 72, stage.clientHeight - p.h * p.scale - 62);
    }
  } else if (primary && primary.edge && CURSOR.active && now > nextGrabEdgeGuard) {
    const hit = hitPanel(CURSOR.x, CURSOR.y);
    if (hit) {
      grabPanel(hit);
      nextGrabEdgeGuard = now + 180;
    }
    primary.edge = false;
  }

  /* ---- hover / point focus ---- */
  const hovered = CURSOR.active ? hitPanel(CURSOR.x, CURSOR.y) : null;
  for (const p of PANELS) {
    const near = hovered === p;
    if (near !== p.near) {
      p.near = near;
      p.el.classList.toggle('is-near', near);
      p.el.classList.toggle('is-focus', near && (CURSOR.mode === 'point' || CURSOR.mode === 'pinch'));
    } else if (near) {
      p.el.classList.toggle('is-focus', CURSOR.mode === 'point' || CURSOR.mode === 'pinch');
    }
    if (near) {
      const r = p.el.getBoundingClientRect();
      p.el.style.setProperty('--mx', `${((CURSOR.x - r.left) / r.width) * 100}%`);
      p.el.style.setProperty('--my', `${((CURSOR.y - r.top) / r.height) * 100}%`);
      if (!S.grab && CURSOR.mode === 'point') {
        p.dwell += 16;
        if (p.dwell > 480) { raisePanel(p); p.dwell = 0; }
      } else {
        p.dwell = 0;
      }
    } else {
      p.dwell = 0;
    }
  }

  /* ---- smooth panel motion ---- */
  for (const p of PANELS) {
    if (S.grab && S.grab.panel === p) {
      p.x = lerp(p.x, p.tx, 0.45);
      p.y = lerp(p.y, p.ty, 0.45);
    } else {
      p.x = lerp(p.x, p.tx, 0.3);
      p.y = lerp(p.y, p.ty, 0.3);
    }
    applyPanel(p);
  }
}

function grabPanel(p) {
  raisePanel(p);
  S.grab = { panel: p, dx: CURSOR.x - p.x, dy: CURSOR.y - p.y };
  p.el.classList.add('is-grabbed');
}

function dropPanel() {
  if (S.grab) {
    const p = S.grab.panel;
    p.el.classList.remove('is-grabbed');
    p.tx = p.x;
    p.ty = p.y;
  }
  S.grab = null;
  S.two = null;
}

function startTwoHand(two, p) {
  const [a, b] = two;
  const pa = pinchPointOf(a);
  const pb = pinchPointOf(b);
  const d = Math.max(20, dist(pa, pb));
  const ang = (Math.atan2(pb.y - pa.y, pb.x - pa.x) * 180) / Math.PI;
  const mid = { x: (pa.x + pb.x) / 2, y: (pa.y + pb.y) / 2 };
  S.two = {
    panel: p,
    baseD: d,
    baseAngle: ang,
    baseScale: p.scale,
    baseRot: p.rot,
    offCx: p.x + (p.w * p.scale) / 2 - mid.x,
    offCy: p.y + (p.h * p.scale) / 2 - mid.y,
  };
}

function stopTwoHand() {
  if (!S.two) return;
  const p = S.two.panel;
  p.tx = p.x;
  p.ty = p.y;
  S.two = null;
}

function applyTwoHand(two) {
  const t = S.two;
  if (!t || !S.grab || t.panel !== S.grab.panel) return;
  const [a, b] = two;
  const pa = pinchPointOf(a);
  const pb = pinchPointOf(b);
  const d = Math.max(20, dist(pa, pb));
  let dAng = ((Math.atan2(pb.y - pa.y, pb.x - pa.x) * 180) / Math.PI) - t.baseAngle;
  if (dAng > 180) dAng -= 360;
  if (dAng < -180) dAng += 360;

  const p = t.panel;
  p.scale = clamp(t.baseScale * (d / t.baseD), 0.55, 1.85);
  p.rot = clamp(t.baseRot + dAng, -28, 28);

  const mid = { x: (pa.x + pb.x) / 2, y: (pa.y + pb.y) / 2 };
  p.x = clamp(mid.x + t.offCx - (p.w * p.scale) / 2, 4, stage.clientWidth - p.w * p.scale - 4);
  p.y = clamp(mid.y + t.offCy - (p.h * p.scale) / 2, 70, stage.clientHeight - p.h * p.scale - 58);
  p.tx = p.x;
  p.ty = p.y;
}

/* ------------------------------------------------------------------ */
/* render                                                              */
/* ------------------------------------------------------------------ */

const BONES = [
  [0, 1], [1, 2], [2, 3], [3, 4],
  [0, 5], [5, 6], [6, 7], [7, 8],
  [5, 9], [9, 10], [10, 11], [11, 12],
  [9, 13], [13, 14], [14, 15], [15, 16],
  [13, 17], [17, 18], [18, 19], [19, 20],
  [0, 17],
];
const TIPS = new Set([4, 8, 12, 16, 20]);

function render(now) {
  ctx.clearRect(0, 0, vw, vh);

  for (const t of S.tracks) {
    if (!t.screen || now - t.seen > 280) continue;
    const fresh = clamp(1 - (now - t.seen) / 280, 0, 1);
    const alpha = 0.22 + 0.5 * fresh;

    ctx.lineCap = 'round';
    ctx.shadowColor = 'rgba(91,225,255,.6)';
    ctx.shadowBlur = 9;
    ctx.strokeStyle = `rgba(120,232,255,${alpha})`;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    for (const [a, b] of BONES) {
      const pa = t.screen[a];
      const pb = t.screen[b];
      ctx.moveTo(pa.x, pa.y);
      ctx.lineTo(pb.x, pb.y);
    }
    ctx.stroke();

    ctx.shadowBlur = 5;
    for (let i = 0; i < 21; i++) {
      const pt = t.screen[i];
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, TIPS.has(i) ? 2.6 : 1.5, 0, Math.PI * 2);
      ctx.fillStyle = TIPS.has(i) ? `rgba(160,246,255,${alpha + 0.16})` : `rgba(120,230,255,${alpha})`;
      ctx.fill();
    }
    ctx.shadowBlur = 0;
  }

  const a = CURSOR.alpha;
  if (a < 0.02) return;

  if (CURSOR.trail.length > 1) {
    ctx.beginPath();
    CURSOR.trail.forEach((pt, i) => (i ? ctx.lineTo(pt.x, pt.y) : ctx.moveTo(pt.x, pt.y)));
    ctx.strokeStyle = `rgba(91,225,255,${0.1 * a})`;
    ctx.lineWidth = 2;
    ctx.stroke();
  }

  const x = CURSOR.x;
  const y = CURSOR.y;
  const pinching = CURSOR.mode === 'pinch';
  const pointing = CURSOR.mode === 'point';

  ctx.save();
  ctx.globalAlpha = a;
  ctx.shadowColor = 'rgba(91,225,255,.85)';

  if (pinching) {
    ctx.shadowBlur = 16;
    ctx.strokeStyle = 'rgba(170,246,255,.95)';
    ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.arc(x, y, 8, 0, Math.PI * 2); ctx.stroke();
    ctx.beginPath(); ctx.arc(x, y, 3.2, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(214,252,255,.95)'; ctx.fill();
    ctx.strokeStyle = 'rgba(170,246,255,.5)';
    ctx.lineWidth = 1;
    for (let i = 0; i < 4; i++) {
      const ang = (Math.PI / 2) * i + Math.PI / 4;
      ctx.beginPath();
      ctx.moveTo(x + Math.cos(ang) * 11, y + Math.sin(ang) * 11);
      ctx.lineTo(x + Math.cos(ang) * 15, y + Math.sin(ang) * 15);
      ctx.stroke();
    }
  } else {
    const r = pointing ? 13 : 16;
    ctx.shadowBlur = 14;
    ctx.strokeStyle = pointing ? 'rgba(205,250,255,.9)' : 'rgba(140,230,255,.72)';
    ctx.lineWidth = 1.3;
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.stroke();

    ctx.strokeStyle = 'rgba(140,230,255,.3)';
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.arc(x, y, r + 5, 0, Math.PI * 2); ctx.stroke();

    ctx.beginPath(); ctx.arc(x, y, 2.2, 0, Math.PI * 2);
    ctx.fillStyle = 'rgba(222,252,255,.92)'; ctx.fill();

    if (pointing) {
      ctx.strokeStyle = 'rgba(205,250,255,.42)';
      ctx.beginPath();
      ctx.moveTo(x - r - 9, y); ctx.lineTo(x - r - 3, y);
      ctx.moveTo(x + r + 3, y); ctx.lineTo(x + r + 9, y);
      ctx.moveTo(x, y - r - 9); ctx.lineTo(x, y - r - 3);
      ctx.moveTo(x, y + r + 3); ctx.lineTo(x, y + r + 9);
      ctx.stroke();
    }
  }
  ctx.restore();
  ctx.shadowBlur = 0;
}

/* ------------------------------------------------------------------ */
/* HUD                                                                 */
/* ------------------------------------------------------------------ */

function updateHud(now) {
  if (now - lastHud < 380) return;
  lastHud = now;

  const hands = S.tracks.filter((t) => now - t.seen < 260).length;
  const pinching = S.tracks.some((t) => t.pinching);
  statTrack.innerHTML = hands
    ? `<i class="dot"></i>손 ${hands}개 · ${pinching ? '핀치' : '추적 중'}`
    : '<i class="dot"></i>손을 화면에 보여주세요';
  statTrack.classList.toggle('on', hands > 0);

  statFps.textContent = `${S.fps || 0} fps · ${Math.round(S.infer || 0)} ms`;
  const w = video.videoWidth || 0;
  const h = video.videoHeight || 0;
  statRes.textContent = w ? `${w}×${h} · ${S.delegate || 'GPU'}` : '640 × 480';
}

/* ------------------------------------------------------------------ */
/* startup                                                             */
/* ------------------------------------------------------------------ */

function setLoading(text) {
  btnStart.classList.add('loading');
  btnStart.disabled = true;
  startNote.textContent = text;
}

function clearLoading() {
  btnStart.classList.remove('loading');
  btnStart.disabled = false;
}

function showError(title, body, list) {
  document.getElementById('err-title').textContent = title;
  document.getElementById('err-body').textContent = body;
  const ul = document.getElementById('err-list');
  if (list && list.length) {
    ul.innerHTML = list.map((s) => `<li>${s}</li>`).join('');
    ul.hidden = false;
  } else {
    ul.hidden = true;
  }
  overlayStart.classList.add('hidden');
  overlayError.classList.remove('hidden');
  app.classList.remove('live');
  app.classList.add('no-cam');
  clearLoading();
}

function cameraErrorText(err) {
  const n = err && err.name;
  if (n === 'NotAllowedError' || n === 'SecurityError' || n === 'PermissionDeniedError') {
    return ['카메라 권한이 꺼져 있습니다',
      '주소창 왼쪽 자물쇠 아이콘 → 카메라 → "허용"으로 바꾸고 다시 시도하세요.',
      ['Chrome 설정 > 개인정보 및 보안 > 사이트 설정 > 카메라 에서도 차단 여부를 확인하세요.',
        '그래도 안 되면 페이지를 새로 고친 뒤 다시 시도해 보세요.']];
  }
  if (n === 'NotFoundError' || n === 'DevicesNotFoundError' || n === 'OverconstrainedError') {
    return ['카메라를 찾지 못했습니다',
      '웹캠이 연결돼 있는지, Windows 장치 관리자에서 인식되는지 확인하세요.',
      ['노트북 내장 카메라가 덮개에 가려져 있지 않은지 확인하세요.',
        'USB 웹캠이라면 다른 포트에 꽂아 보세요.']];
  }
  if (n === 'NotReadableError' || n === 'TrackStartError' || n === 'AbortError') {
    return ['카메라가 다른 앱에서 사용 중입니다',
      'Zoom·Teams·카메라 앱을 닫고 다시 시도하세요.',
      ['브라우저 탭을 여러 개 열어 두면 장치가 잠길 수 있습니다.']];
  }
  return ['카메라를 열 수 없습니다',
    '브라우저가 카메라를 열지 못했습니다. Chrome 최신 버전에서 다시 시도해 주세요.', []];
}

/* resolve against this module's URL so the page works from a sub-path (GitHub Pages) */
const VENDOR = new URL('../vendor/', import.meta.url).href;

async function initLandmarker() {
  const { FilesetResolver, HandLandmarker } = await import(/* @vite-ignore */ VENDOR + 'vision/vision_bundle.mjs');
  const fileset = await FilesetResolver.forVisionTasks(VENDOR + 'vision/wasm');
  const opts = (delegate) => ({
    baseOptions: { modelAssetPath: VENDOR + 'models/hand_landmarker.task', delegate },
    runningMode: 'VIDEO',
    numHands: 2,
    minHandDetectionConfidence: 0.5,
    minHandPresenceConfidence: 0.5,
    minTrackingConfidence: 0.5,
  });
  try {
    S.landmarker = await HandLandmarker.createFromOptions(fileset, opts('GPU'));
    S.delegate = 'GPU';
  } catch (e) {
    console.warn('GPU delegate unavailable — using CPU', e);
    S.landmarker = await HandLandmarker.createFromOptions(fileset, opts('CPU'));
    S.delegate = 'CPU';
  }
}

async function start() {
  clearLoading();

  if (!window.isSecureContext) {
    showError('HTTPS 주소가 아닙니다',
      '카메라 기능은 HTTPS에서만 열립니다. 주소가 https:// 로 시작하는지 확인하세요.', []);
    return;
  }
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    showError('이 브라우저는 카메라를 지원하지 않습니다',
      'Chrome(최신) 또는 Edge에서 열어 주세요.', []);
    return;
  }

  setLoading('카메라 연결 중…');
  try {
    S.stream = await navigator.mediaDevices.getUserMedia({
      video: {
        width: { ideal: 640 },
        height: { ideal: 480 },
        facingMode: 'user',
        frameRate: { ideal: 30, max: 30 },
      },
      audio: false,
    });
  } catch (err) {
    const [t, b, l] = cameraErrorText(err);
    showError(t, b, l);
    return;
  }

  video.srcObject = S.stream;
  try { await video.play(); } catch (_) {}
  await new Promise((res) => {
    if (video.videoWidth) return res();
    video.onloadedmetadata = () => res();
    setTimeout(res, 3000);
  });

  setLoading('손 추적 모델 불러오는 중… (처음 한 번만, 약 17MB)');
  try {
    await initLandmarker();
  } catch (err) {
    console.error(err);
    showError('손 추적 모델을 불러오지 못했습니다',
      '네트워크 상태를 확인하고 새로 고친 뒤 다시 시도하세요.',
      ['처음 실행 때 모델·엔진 파일(약 17MB)을 내려받습니다.',
        '사내 방화벽이 wasm 다운로드를 막는 경우가 있습니다.']);
    return;
  }

  setLoading('준비 중…');
  try {
    S.lastTs = performance.now();
    S.landmarker.detectForVideo(video, S.lastTs); // warm-up (first inference is slow)
  } catch (_) {}

  S.live = true;
  app.classList.remove('boot', 'no-cam');
  app.classList.add('live');
  overlayStart.classList.add('hidden');
  overlayError.classList.add('hidden');
  clearLoading();
  requestAnimationFrame(frame);
}

btnStart.addEventListener('click', start);
btnRetry.addEventListener('click', () => {
  overlayError.classList.add('hidden');
  overlayStart.classList.remove('hidden');
  start();
});

document.getElementById('btn-reset').addEventListener('click', () => {
  dropPanel();
  layoutPanels();
});

document.getElementById('btn-help').addEventListener('click', () => overlayHelp.classList.remove('hidden'));
document.getElementById('btn-help-close').addEventListener('click', () => overlayHelp.classList.add('hidden'));

window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') overlayHelp.classList.add('hidden');
  if (e.key.toLowerCase() === 'r') { dropPanel(); layoutPanels(); }
});

/* small hook so automated checks can drive the gesture layer without a real hand */
window.holoDebug = { S, CURSOR, PANELS, updateGesture, layoutPanels, hitPanel, dropPanel, toScreen };

/* count-up on first paint */for (const el of document.querySelectorAll('[data-count]')) {
  const target = Number(el.dataset.count);
  const t0 = performance.now() + 650;
  const step = (t) => {
    const k = clamp((t - t0) / 1100, 0, 1);
    const e = 1 - Math.pow(1 - k, 3);
    el.textContent = Math.round(target * e).toLocaleString('ko-KR');
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
