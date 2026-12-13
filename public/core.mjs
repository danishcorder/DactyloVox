// Pure vision/ML helpers, shared by the app and the Node parity test (must match tools/synth.py).
export const FINGERS = [[1,2,3,4],[5,6,7,8],[9,10,11,12],[13,14,15,16],[17,18,19,20]];
export const COLORS = ['#ffb347','#4fd1ff','#5cf2a0','#a78bfa','#ff7ab6'];
export const PALM = [[0,1],[0,5],[5,9],[9,13],[13,17],[0,17]];

// wrist-centred, palm-scaled, roll-normalised (wrist->middle-MCP points up); AR = video width/height
export function feat(p, AR = 4/3) {
  const w = p[0], m = p[9], vx = (m.x-w.x)*AR, vy = m.y-w.y, s = Math.hypot(vx, vy) || 1;
  const a = Math.atan2(vx, -vy), c = Math.cos(a), sn = Math.sin(a), o = [];
  for (const q of p) { const x=(q.x-w.x)*AR, y=q.y-w.y, z=(q.z-w.z)*AR; o.push((x*c+y*sn)/s, (-x*sn+y*c)/s, z/s); }
  return o;
}
export function dist(a, b) { let s = 0; for (let i = 0; i < a.length; i++) { const t = a[i]-b[i]; s += t*t; } return Math.sqrt(s); }

// few-shot k-NN; samples = [{l, f, s?}] (s = synthetic seed; your own samples count more)
export function knn(f, S, k = 5, thr = 3.2) {
  if (!S.length) return null;
  const n = S.map(x => ({ l: x.l, d: dist(x.f, f) * (x.s ? 1 : .7) })).sort((a, b) => a.d - b.d).slice(0, k);
  if (n[0].d > thr) return null;
  const v = {}; let tot = 0;
  for (const x of n) { const w = 1/(x.d+.05); v[x.l] = (v[x.l]||0)+w; tot += w; }
  const [l, sc] = Object.entries(v).sort((a, b) => b[1]-a[1])[0];
  return { l, conf: sc/tot, d: n[0].d };
}

// rule-based fallback from finger extension
export function rules(p, AR = 4/3) {
  const d2 = (a, b) => Math.hypot((p[a].x-p[b].x)*AR, p[a].y-p[b].y);
  const ext = [8,12,16,20].map(t => d2(t,0) > d2(t-2,0)*1.15), th = d2(4,17) > d2(3,17)*1.1;
  const [i,m,r,k] = ext, n = ext.filter(Boolean).length; let l = null;
  if (n === 4) l = 'Hello'; else if (n === 0) l = th ? 'Good' : 'Yes';
  else if (i && !m && !r && !k) l = 'I'; else if (i && m && !r && !k) l = 'Peace'; else if (i && m && r && !k) l = 'Please';
  if (i && !m && !r && k && th) l = 'I love you';
  return l ? { l, conf: .6 } : null;
}

// representative drawing of a gesture: the most central sample, flipped so the thumb base is on the left
export function medoid(arr) {
  const m = arr.slice(0, 40); let best = 0, bs = 1e18;
  m.forEach((a, i) => { let s = 0; m.forEach(b => s += dist(a, b)); if (s < bs) { bs = s; best = i; } });
  const f = m[best].slice(); if (f[3] > 0) for (let i = 0; i < 63; i += 3) f[i] = -f[i];
  return f;
}
export function fitPts(f, w, h, pad = .12) {
  const xs = [], ys = []; for (let i = 0; i < 21; i++) { xs.push(f[i*3]); ys.push(f[i*3+1]); }
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const s = Math.min(w*(1-2*pad)/(x1-x0||1), h*(1-2*pad)/(y1-y0||1)), cx = (x0+x1)/2, cy = (y0+y1)/2;
  return xs.map((x, i) => [w/2 + (x-cx)*s, h/2 + (ys[i]-cy)*s]);
}
export function drawHand(ctx, pts, { lw = 3, glow = 12, alpha = 1, dots = true } = {}) {
  ctx.save(); ctx.globalAlpha = alpha; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  ctx.shadowBlur = glow; ctx.lineWidth = lw;
  ctx.strokeStyle = 'rgba(255,255,255,.35)'; ctx.shadowColor = '#8b9cff';
  for (const [a, b] of PALM) { ctx.beginPath(); ctx.moveTo(...pts[a]); ctx.lineTo(...pts[b]); ctx.stroke(); }
  FINGERS.forEach((ch, fi) => {
    ctx.strokeStyle = ctx.shadowColor = COLORS[fi]; ctx.beginPath();
    const path = fi === 0 ? [0, ...ch] : ch;
    ctx.moveTo(...pts[path[0]]); for (const i of path.slice(1)) ctx.lineTo(...pts[i]); ctx.stroke();
    if (dots) for (const i of ch) { ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(pts[i][0], pts[i][1], lw*1.1, 0, 7); ctx.fill(); }
  });
  ctx.restore();
}
