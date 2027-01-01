// Expressive 2D face drawn per frame; parameters are fully interpolatable.
export const EXPR = {
  neutral:   { open: 1, squint: 0, brow: 0, bang: 0, smile: .15, mo: 0, mw: .5, pup: 1 },
  determined:{ open: .8, squint: .25, brow: -.55, bang: .75, smile: -.15, mo: .0, mw: .5, pup: .95 },
  effort:    { open: .7, squint: .45, brow: -.6, bang: .8, smile: -.2, mo: .35, mw: .75, pup: .9, teeth: 1 },
  worried:   { open: 1.08, squint: 0, brow: .5, bang: -.7, smile: -.5, mo: .12, mw: .42, pup: .85 },
  shocked:   { open: 1.3, squint: 0, brow: 1, bang: -.15, smile: -.1, mo: .85, mw: .42, pup: .62 },
  joy:       { open: .75, squint: .55, brow: .6, bang: -.1, smile: 1, mo: .9, mw: .95, pup: 1.1 },
  smile:     { open: .95, squint: .22, brow: .3, bang: 0, smile: .85, mo: .0, mw: .7, pup: 1.05 },
  sad:       { open: .72, squint: 0, brow: .25, bang: -1, smile: -.9, mo: .0, mw: .45, pup: .95 },
  smirk:     { open: .82, squint: .2, brow: .2, bang: .2, smile: .6, mo: .0, mw: .5, pup: 1, skew: 1 },
  shout:     { open: 1.05, squint: .15, brow: .1, bang: .5, smile: .1, mo: 1, mw: .8, pup: .9 },
};
// Rhubarb mouth shapes -> mouth params
export const VIS = { A: [0, .5, 0], B: [.18, .68, 1], C: [.45, .68, 1], D: [.85, .72, 1], E: [.5, .42, 0], F: [.24, .2, 0], G: [.2, .6, 2], H: [.5, .58, 3], X: [0, .5, 0] };
export function drawFace(cv, f, ch) {
  const c = cv.getContext('2d'), W = cv.width, H = cv.height; c.clearRect(0, 0, W, H); c.lineCap = 'round'; c.lineJoin = 'round';
  const ey = H * .48, dx = W * .2, ew = W * (ch.fem ? .152 : .14), eh = H * (ch.fem ? .158 : .146), ink = '#1d1526';
  if (f.blush || ch.fem) for (const s of [-1, 1]) { const g = c.createRadialGradient(W / 2 + s * W * .29, H * .63, 2, W / 2 + s * W * .29, H * .63, W * .1); g.addColorStop(0, `rgba(235,80,70,${.16 + (f.blush || 0) * .25})`); g.addColorStop(1, 'rgba(235,80,70,0)'); c.fillStyle = g; c.fillRect(0, 0, W, H); }
  for (const s of [-1, 1]) {
    const x = W / 2 + s * dx, op = Math.max(0, f.open * (1 - f.blink)), h = eh * Math.min(1.22, op), sq = f.squint * eh * .75;
    if (h < eh * .14) { c.strokeStyle = ink; c.lineWidth = 11; c.beginPath(); c.moveTo(x - ew, ey + 6); c.quadraticCurveTo(x, ey + (f.smile > .5 ? -16 : 20), x + ew, ey + 6); c.stroke(); }
    else {
      c.save(); c.beginPath(); c.ellipse(x, ey, ew, h, 0, 0, 7); c.fillStyle = '#fffdf8'; c.fill(); c.clip();
      const r = ew * .66 * f.pup, px = x + f.gx * ew * .42, py = ey + f.gy * eh * .4 + 4;
      c.fillStyle = ch.eye || '#5a3a22'; c.beginPath(); c.ellipse(px, py, r, r * 1.14, 0, 0, 7); c.fill(); c.fillStyle = '#120c18'; c.beginPath(); c.ellipse(px, py, r * .6, r * .7, 0, 0, 7); c.fill();
      c.fillStyle = '#fff'; c.beginPath(); c.ellipse(px - r * .32, py - r * .42, r * .27, r * .3, 0, 0, 7); c.fill(); c.beginPath(); c.arc(px + r * .36, py + r * .36, r * .13, 0, 7); c.fill();
      c.fillStyle = 'rgba(40,20,60,.22)'; c.fillRect(x - ew, ey - h, ew * 2, h * .3);
      if (sq > 1) { c.fillStyle = ch.skin; c.beginPath(); c.ellipse(x, ey + h + eh * .9 - sq, ew * 1.4, eh, 0, 0, 7); c.fill(); }
      c.restore();
      c.strokeStyle = ink; c.lineWidth = ch.fem ? 14 : 11; c.beginPath(); c.ellipse(x, ey, ew, h, 0, Math.PI * 1.04, Math.PI * 1.96); c.stroke();
      if (ch.fem) { c.lineWidth = 9; for (const k of [0, 1]) { const a = s > 0 ? -.35 - k * .32 : Math.PI + .35 + k * .32; c.beginPath(); c.moveTo(x + Math.cos(a) * ew, ey + Math.sin(a) * h); c.lineTo(x + Math.cos(a) * ew * 1.28, ey + Math.sin(a) * h * 1.3 - 4); c.stroke(); } }
    }
    const by = ey - eh * 1.26 - f.brow * H * .038, ang = f.bang * H * .036; c.strokeStyle = ch.browColor || ch.hairColor; c.lineWidth = ch.fem ? 16 : 24; c.beginPath();
    c.moveTo(x - s * ew * .92, by + ang); c.quadraticCurveTo(x + s * ew * .15, by - H * .024 - ang * .25, x + s * ew * 1.02, by - ang * .55 + 5); c.stroke();
  }
  // mouth
  const mx = W / 2 + (f.skew || 0) * W * .03, my = H * .76, w = W * (.08 + .19 * f.mw), o = H * .14 * f.mo, sm = f.smile * H * .035;
  if (o < 5) { c.strokeStyle = ink; c.lineWidth = 10; c.beginPath(); c.moveTo(mx - w, my - sm * (f.skew ? .2 : 1)); c.quadraticCurveTo(mx, my + sm * 1.2, mx + w, my - sm); c.stroke(); }
  else {
    const p = new Path2D(); const l = mx - w, r = mx + w, cy = my - sm; p.moveTo(l, cy); p.bezierCurveTo(l + w * .4, cy - o * .28 + sm * .9, r - w * .4, cy - o * .28 + sm * .9, r, cy); p.bezierCurveTo(r - w * .05, cy + o * 1.15 + sm * .8, l + w * .05, cy + o * 1.15 + sm * .8, l, cy);
    c.fillStyle = '#4a1322'; c.fill(p); c.save(); c.clip(p); c.fillStyle = '#e8616a'; c.beginPath(); c.ellipse(mx, cy + o * 1.05 + sm * .7, w * .62, o * .42, 0, 0, 7); c.fill();
    c.fillStyle = '#fffaf2'; if (f.teeth === 1) { c.fillRect(l, cy - o * .4, w * 2, o * .4 + o * .22 + sm * .6); } c.restore(); c.strokeStyle = ink; c.lineWidth = 8; c.stroke(p);
  }
  if (f.sweat) { c.fillStyle = 'rgba(190,235,255,.95)'; c.strokeStyle = 'rgba(40,90,140,.8)'; c.lineWidth = 4; for (const [x, y, r] of [[.17, .36, 13], [.84, .45, 11], [.8, .3, 9]]) { const Y = y * H + ((f.time * 40 + x * 90) % 46); c.beginPath(); c.moveTo(x * W, Y - r * 2); c.quadraticCurveTo(x * W + r * 1.3, Y, x * W, Y + r * .6); c.quadraticCurveTo(x * W - r * 1.3, Y, x * W, Y - r * 2); c.fill(); c.stroke(); } }
}
