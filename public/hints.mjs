// Pure helpers for the camera screen hints (kept free of DOM so they can be unit tested in Node).
// p = 21 MediaPipe landmarks in 0..1 image coordinates, AR = video width / height.
export function handHint(p, AR = 4 / 3) {
  if (!p || p.length < 21) return 'nohand';
  let x0 = 1, x1 = 0, y0 = 1, y1 = 0;
  for (const q of p) { if (q.x < x0) x0 = q.x; if (q.x > x1) x1 = q.x; if (q.y < y0) y0 = q.y; if (q.y > y1) y1 = q.y; }
  const size = Math.max((x1 - x0) * AR, y1 - y0); // hand size relative to the frame height
  const edge = 0.025;
  if (x0 < edge || x1 > 1 - edge || y0 < edge || y1 > 1 - edge) return size > 0.7 ? 'farther' : 'center';
  if (size < 0.2) return 'closer';
  if (size > 0.85) return 'farther';
  return 'ok';
}
// mean brightness 0..255 of a tiny downscaled frame
export function lightHint(luma) {
  if (luma == null || Number.isNaN(luma)) return 'ok';
  if (luma < 45) return 'dark';
  if (luma > 225) return 'bright';
  return 'ok';
}
export function meanLuma(rgba) {
  let s = 0, n = 0;
  for (let i = 0; i + 2 < rgba.length; i += 4) { s += 0.2126 * rgba[i] + 0.7152 * rgba[i + 1] + 0.0722 * rgba[i + 2]; n++; }
  return n ? s / n : NaN;
}
