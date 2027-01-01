// Pose channels, locomotion (stance feet are planted, so no foot-skate), and keyframed action clips.
const PI = Math.PI;
export const REST = { y: -.012, hpx: 0, hpz: 0, hx: 0, hy: 0, hz: 0, sx: .03, sy: 0, sz: 0, nx: 0, ny: 0, nz: 0,
  lS: .06, lR: .16, lT: 0, lE: .3, lH: 0, lW: 0, rS: .06, rR: .16, rT: 0, rE: .3, rH: 0, rW: 0,
  lhw: 0, lhx: .2, lhy: 0, lhz: .2, lpx: .6, lpy: -.6, lpz: -.5, lC: .45, rC: .45, rhw: 0, rhx: .2, rhy: 0, rhz: .2, rpx: .6, rpy: -.6, rpz: -.5,
  lfx: .115, lfy: 0, lfz: .02, lfp: 0, lfw: .16, lk: .12, rfx: -.115, rfy: 0, rfz: -.02, rfp: 0, rfw: -.16, rk: .12 };
const CH = Object.keys(REST);
export const mix = (a, b, w) => { const o = {}; for (const k of CH) o[k] = a[k] + (b[k] - a[k]) * w; return o; };
const sst = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
// shape-preserving cubic through keys (no overshoot, smooth velocity)
export function curve(ts, vs, t) {
  const n = ts.length; if (t <= ts[0]) return vs[0]; if (t >= ts[n - 1]) return vs[n - 1]; let i = 0; while (t > ts[i + 1]) i++;
  const s = j => (vs[j + 1] - vs[j]) / (ts[j + 1] - ts[j]), m = j => { if (j === 0 || j === n - 1) return 0; const a = s(j - 1), b = s(j); return a * b <= 0 ? 0 : 2 * a * b / (a + b); };
  const h = ts[i + 1] - ts[i], u = (t - ts[i]) / h, u2 = u * u, u3 = u2 * u; return (2 * u3 - 3 * u2 + 1) * vs[i] + (u3 - 2 * u2 + u) * h * m(i) + (-2 * u3 + 3 * u2) * vs[i + 1] + (u3 - u2) * h * m(i + 1);
}
export const gait = v => { const k = sst(1.6, 5.2, v); return { T: 1.08 - .3 * sst(.6, 2.4, v) - .2 * k, duty: .62 - .27 * sst(1.6, 3.4, v) - .13 * sst(3.4, 7.2, v), k }; };
// phase in cycles; v in m/s
export function locomotion(ph, v, t) {
  const g0 = gait(v), { T, k } = g0, duty = Math.min(g0.duty, .76 / (v * T)), S = v * T * duty, M = v * T * (1 - duty), P = { ...REST }; const frac = x => x - Math.floor(x);
  const foot = p => { p = frac(p); if (p < duty) { const u = p / duty; return [S / 2 - S * u, 0, u > .6 ? sst(.6, 1, u) * (.35 + .5 * k) : -.28 * (1 - sst(0, .25, u))]; }
    const u = (p - duty) / (1 - duty); const hz = S / 2; const heel = .1 + .46 * k, kn = .06 + .32 * k;
    const plant = -M * u * (1 - sst(0, .2, u)) * .8 + M * (1 - u) * sst(.8, 1, u); // match ground speed at lift-off and touchdown
    return [curve([0, .22, .5, .76, 1], [-hz, -hz * .95 - .06 * k, .02 + .05 * k, hz * .9 + .06 * k, hz], u) + plant, curve([0, .25, .5, .76, 1], [0, heel, .07 + .36 * k, kn, 0], u), curve([0, .25, .5, .8, 1], [.35 + .5 * k, .75 + .75 * k, .3 + .5 * k, -.1, -.28], u)]; };
  const L = foot(ph), R = foot(ph + .5), a = ph * 2 * PI; const w = .1 - .055 * k;
  P.lfx = w; P.rfx = -w; P.lfw = .1; P.rfw = -.1; [P.lfz, P.lfy, P.lfp] = L; [P.rfz, P.rfy, P.rfp] = R; P.lk = P.rk = .06;
  const mid = (duty / 2) * 2 * PI; // both contacts
  P.y = -.03 - .05 * k + (.016 + .03 * k) * -Math.cos(2 * (a - mid)) * (k > .3 ? 1 : -1); // running: lowest at mid-stance
  const sw = Math.cos(a - .25); // left leg forward at ph~0
  P.hx = .03 + .17 * k; P.hy = -.14 * sw * (.6 + .6 * k); P.hz = .05 * Math.cos(a - mid); P.sx = .05 + .14 * k; P.sy = .32 * sw * (.5 + .7 * k); P.sz = -.05 * Math.cos(a - mid); P.nx = -.12 * k; P.ny = -.14 * sw * k;
  const am = .42 + .68 * k; P.lS = -.08 - .1 * k - am * sw; P.rS = -.08 - .1 * k + am * sw; P.lE = .3 + 1.15 * k + .3 * k * -sw; P.rE = .3 + 1.15 * k + .3 * k * sw; P.lR = P.rR = .13 + .1 * k; P.lT = P.rT = .25 * k; P.hpz = 0; P.lC = P.rC = .45 + .75 * k;
  return P;
}
export function idle(t, seed = 0) { const P = { ...REST }, a = t * 1.7 + seed * 7; P.y += .006 * Math.sin(a * 1.3); P.sx += .02 * Math.sin(a * 1.3 + .5); P.hpx = .018 * Math.sin(a * .55); P.hz = .025 * Math.sin(a * .55); P.sz = -.03 * Math.sin(a * .55); P.sy = .04 * Math.sin(a * .4); P.lS += .04 * Math.sin(a * 1.3); P.rS += .04 * Math.sin(a * 1.3 + .4); P.nx = .02 * Math.sin(a * .9); return P; }
const ready = t => ({ y: -.14 + .02 * Math.sin(t * 7), sx: .28, hx: .1, nx: -.3, lfx: .27, rfx: -.27, lfw: .35, rfw: -.35, lS: .55, rS: .55, lR: .5, rR: .5, lE: 1.0, rE: 1.0 });
// clips: dur, keys [[t,{partial}]], loop?, mask? ('upper'), fn(t)
export const CLIPS = {
  ready: { fn: t => ready(t), dur: 1e9 },
  // right-foot volley; contact at t=.42
  volley: { dur: 1.15, contact: .42, keys: [
    [0, {}],
    [.2, { y: -.07, hx: -.05, hy: -.55, sx: .1, sy: .5, lfx: .1, lfz: .12, rfx: -.2, rfy: .42, rfz: -.5, rfp: 1.35, lS: .5, lR: 1.15, lE: .5, rS: -.5, rR: .5, rE: .6, nx: .25, rk: .6 }],
    [.33, { y: -.06, hx: -.16, hy: -.2, sx: .18, sy: .3, lfx: .1, lfz: .12, rfx: -.18, rfy: .36, rfz: -.1, rfp: 1.1, lS: .6, lR: 1.25, lE: .4, rS: -.6, rR: .6, rE: .5, nx: .3, rk: .45 }],
    [.42, { y: -.03, hx: -.24, hy: .18, sx: .24, sy: -.1, lfx: .1, lfz: .1, rfx: -.06, rfy: .36, rfz: .52, rfp: .55, lS: .3, lR: 1.35, lE: .3, rS: -.5, rR: .75, rE: .4, nx: .22, rk: .15 }],
    [.56, { y: .05, hx: -.36, hy: .5, sx: .32, sy: -.45, lfx: .09, lfy: .03, lfz: .06, lfp: .45, rfx: .14, rfy: .88, rfz: .72, rfp: -.25, lS: -.5, lR: 1.1, lE: .5, rS: .3, rR: .9, rE: .5, nx: .05, rk: 0 }],
    [.8, { y: -.05, hx: -.05, hy: .35, sx: .2, sy: -.2, lfx: .09, lfz: .0, rfx: .0, rfy: .2, rfz: .4, rfp: 0, lS: -.1, lR: .7, lE: .7, rS: .4, rR: .5, rE: .7 }],
    [1.15, {}]] },
  // side-foot/instep strike for corner & pass; contact at .4
  kick: { dur: 1.05, contact: .4, keys: [
    [0, {}], [.18, { y: -.06, hx: .0, hy: -.45, sx: .08, sy: .4, lfz: .08, rfx: -.16, rfy: .3, rfz: -.55, rfp: 1.1, lS: .5, lR: .9, lE: .4, rS: -.4, rR: .4, rE: .5, nx: .3 }],
    [.4, { y: -.05, hx: -.12, hy: .12, sx: .2, sy: -.05, lfz: .06, rfx: -.05, rfy: .05, rfz: .26, rfp: .5, rfw: -.5, lS: .2, lR: 1.1, lE: .3, rS: -.5, rR: .5, rE: .4, nx: .32 }],
    [.55, { y: .0, hx: -.25, hy: .42, sx: .25, sy: -.35, lfz: .05, lfp: .3, rfx: .12, rfy: .55, rfz: .68, rfp: -.1, lS: -.45, lR: .9, lE: .5, rS: .3, rR: .7, rE: .5, nx: -.05 }], [1.05, {}]] },
  // standing-jump header; contact at .5
  header: { dur: 1.15, contact: .5, keys: [
    [0, {}], [.2, { y: -.26, sx: .4, hx: .15, lS: -.9, rS: -.9, lE: .4, rE: .4, lR: .35, rR: .35, nx: -.5, lfz: .05, rfz: -.12 }],
    [.38, { y: .42, sx: -.35, hx: -.1, lS: .9, rS: .9, lR: 1.0, rR: 1.0, lE: 1.0, rE: 1.0, nx: -.25, lfy: .38, rfy: .42, lfz: -.16, rfz: -.3, lfp: .9, rfp: 1 }],
    [.5, { y: .52, sx: .35, hx: .12, lS: -.3, rS: -.3, lR: 1.1, rR: 1.1, lE: 1.2, rE: 1.2, nx: .28, lfy: .5, rfy: .5, lfz: -.02, rfz: -.1, lfp: .8, rfp: .8 }],
    [.68, { y: .3, sx: .4, hx: .15, lS: -.1, rS: -.1, lR: .9, rR: .9, lE: .8, rE: .8, nx: .1, lfy: .27, rfy: .25, lfp: .5, rfp: .5 }],
    [.84, { y: -.2, sx: .35, hx: .15, lS: .4, rS: .4, lR: .6, rR: .6, lE: .6, rE: .6, lfx: .17, rfx: -.17 }], [1.15, {}]] },
  // keeper dive to own left (+x local); parry at .42
  dive: { dur: 1.9, contact: .42, keys: [
    [0, ready(0)], [.16, { y: -.3, hpx: .12, hz: -.25, sz: -.15, sx: .3, lS: .6, rS: .6, lR: .8, rR: .6, lE: .8, rE: .8, lfx: .3, rfx: -.3 }],
    [.42, { lC: -.1, rC: -.1, y: -.02, hpx: .78, hz: -1.18, sz: -.25, sx: .05, lS: 2.75, rS: 2.5, lR: .1, rR: -.15, lE: .12, rE: .25, nx: -.3, lfx: .05, lfy: .5, lfz: -.1, lfp: .8, rfx: -.2, rfy: .9, rfz: -.1, rfp: .8 }],
    [.72, { y: -.62, hpx: 1.25, hz: -1.45, sz: -.1, lS: 2.7, rS: 2.4, lR: .2, rR: 0, lE: .2, rE: .3, lfx: .55, lfy: .08, lfz: -.05, lfp: .9, rfx: .45, rfy: .36, rfz: .15, rfp: .9 }],
    [1.2, { y: -.7, hpx: 1.42, hz: -1.5, lS: 2.4, rS: 1.9, lR: .3, rR: 0, lE: .6, rE: .7, nz: .3, lfx: .7, lfy: .04, lfz: .1, lfp: .9, rfx: .68, rfy: .25, rfz: .25, rfp: .9 }],
    [1.9, { y: -.68, hpx: 1.42, hz: -1.4, sz: .15, lS: 2.0, rS: 1.2, lR: .3, rR: 0, lE: 1.1, rE: 1.0, nz: .45, lfx: .75, lfy: .04, lfz: .15, lfp: .9, rfx: .75, rfy: .24, rfz: .3, rfp: .9 }]], hold: true },
  tackle: { dur: 1.4, contact: .35, keys: [[0, {}], [.22, { y: -.5, hx: -.6, sx: .4, lfz: .6, lfy: .1, rfz: .1, rfy: .1, lS: -.8, rS: -.8, rR: .8 }], [.5, { y: -.72, hx: -.95, sx: .6, lfz: .85, lfy: .08, lfp: -.5, rfz: .35, rfy: .05, rS: -1.1, rR: .6, lS: .6, lR: .9 }], [1, { y: -.72, hx: -.8, sx: .7, lfz: .8, lfy: .06, lfp: -.4, rfz: .3, rS: -1, rR: .5, lS: .8, lR: .6 }], [1.4, {}]] },
  handsOnHead: { dur: 1.2, mask: 'upper', hold: true, keys: [[0, {}], [.35, { sx: -.06, nx: -.12, lhw: 1, rhw: 1, lhx: .15, rhx: .15, lhy: .55, rhy: .55, lhz: .02, rhz: .02, lpx: 1, lpy: .1, lpz: .25, rpx: 1, rpy: .1, rpz: .25, lH: .3, rH: .3 }], [1.2, { sx: .1, nx: .1, lhw: 1, rhw: 1, lhx: .15, rhx: .15, lhy: .55, rhy: .55, lhz: .02, rhz: .02, lpx: 1, lpy: .1, lpz: .3, rpx: 1, rpy: .1, rpz: .3, lH: .3, rH: .3 }]], sway: 1 },
  dejected: { dur: 1, mask: 'upper', hold: true, keys: [[0, {}], [1, { y: -.04, sx: .38, nx: .45, lS: .1, rS: .1, lE: .1, rE: .1, lR: .08, rR: .08, hx: .04 }]], sway: 1 },
  kneel: { dur: .9, hold: true, keys: [[0, {}], [.45, { y: -.35, sx: .3, lfz: .2, rfz: -.25, rfp: .8 }], [.9, { y: -.5, sx: .45, nx: .5, hx: .05, lfx: .13, rfx: -.13, lfz: -.36, rfz: -.36, lfp: 1.5, rfp: 1.5, lfy: .0, rfy: .0, lhw: 1, rhw: 1, lhx: .07, rhx: .07, lhy: .4, rhy: .4, lhz: .24, rhz: .24, lpx: .5, rpx: .5, lpy: -1, rpy: -1, lpz: .1, rpz: .1 }]], sway: 1 },
  laugh: { dur: 1e9, fn: (t, s) => { const b = Math.sin(t * 15 + s * 5), r = .5 + .5 * Math.sin(t * 1.9 + s * 3); return { y: -.05 + .012 * b, sx: .34 - .42 * r + .03 * b, nx: -.3 * r + .03 * b, sz: .05 * Math.sin(t * 2.3 + s), lhw: 1, rhw: 1, lhx: .04, lhy: -.2, lhz: .2, rhx: .06, rhy: -.14, rhz: .21, lpx: 1, lpy: -.5, lpz: -.2, rpx: 1, rpy: -.5, rpz: -.2, lS: .2, rS: .2 }; } },
  peer: { dur: 1.2, mask: 'upper', hold: true, keys: [[0, {}], [.35, { y: -.03, sx: .2, nx: -.08, rhw: 1, rhx: .13, rhy: .57, rhz: .17, rpx: 1, rpy: .1, rpz: .2, rC: -.1 }], [1.2, { y: -.03, sx: .26, nx: -.12, rhw: 1, rhx: .13, rhy: .57, rhz: .17, rpx: 1, rpy: .1, rpz: .2, rC: -.1 }]], sway: 1 },
  wave: { dur: 1e9, mask: 'upper', fn: t => ({ rS: .2, rR: 2.55, rE: .5 + .35 * Math.sin(t * 9), rT: -.9, sz: -.06, rC: -.1 }) },
  point: { dur: .9, mask: 'upper', hold: true, keys: [[0, {}], [.2, { rS: .7, rE: 1.7, rR: .2, sy: -.15 }], [.38, { rS: 1.5, rE: .05, rR: .1, sy: .25, sx: .12 }], [.9, { rS: 1.45, rE: .1, rR: .1, sy: .2, sx: .08 }]] },
  fist: { dur: 1, keys: [[0, {}], [.2, { rC: 1.7, lC: 1.7, y: -.16, sx: .25, rS: 1.1, rE: 2.1, lS: .6, lE: 1.6 }], [.36, { rC: 1.7, lC: 1.7, y: .02, sx: -.1, rS: 2.6, rE: .7, rR: .2, lS: .2, lE: 1.5, nx: -.15 }], [.6, { rC: 1.7, lC: 1.7, y: -.08, sx: .12, rS: 1.2, rE: 1.9, lS: .7, lE: 1.7 }], [1, {}]] },
  cheer: { dur: 1e9, fn: (t, s) => { const a = (t * 2.15 + s) % 1, j = a < .55 ? Math.sin(a / .55 * PI) : 0, c = a >= .55 ? Math.sin((a - .55) / .45 * PI) : 0, w = Math.sin(t * 13 + s * 9); return { y: .3 * j - .15 * c, lfy: .3 * j, rfy: .27 * j, lfp: .7 * j, rfp: .7 * j, lfx: .14, rfx: -.14, lS: .3 + .5 * c, rS: .3 + .5 * c, lR: 2.62 + .16 * w - .5 * c, rR: 2.62 - .16 * w - .5 * c, lE: .35 + .5 * c, rE: .35 + .5 * c, sx: -.1 + .2 * c, nx: -.25, sz: .07 * w, lC: -.15, rC: -.15 }; } },
  armsWide: { dur: 1e9, mask: 'upper', fn: t => ({ lS: .25, rS: .25, lR: 1.45 + .09 * Math.sin(t * 11), rR: 1.45 - .09 * Math.sin(t * 11), lE: .2, rE: .2, sx: -.1, nx: -.22, lC: -.1, rC: -.1 }) },
  kneeSlide: { dur: 1.3, hold: true, keys: [[0, {}], [.2, { y: -.3, hx: -.1, sx: -.1, lfz: -.15, rfz: -.3, lfp: .9, rfp: 1 }], [.4, { y: -.5, hx: -.18, sx: -.25, nx: -.35, lfx: .18, rfx: -.18, lfz: -.36, rfz: -.36, lfp: 1.5, rfp: 1.5, lR: 1.5, rR: 1.5, lS: .4, rS: .4, lE: .5, rE: .5 }], [1.3, { y: -.5, hx: -.1, sx: -.35, nx: -.45, lfx: .18, rfx: -.18, lfz: -.36, rfz: -.36, lfp: 1.5, rfp: 1.5, lR: 2.45, rR: 2.45, lS: .4, rS: .4, lE: .4, rE: .4 }]], sway: 1 },
  glovesOn: { dur: 1.6, mask: 'upper', hold: true, keys: [[0, {}], [.3, { nx: .3, sx: .12, lhw: 1, rhw: 1, lhx: .03, lhy: -.02, lhz: .36, rhx: .03, rhy: .05, rhz: .3 }], [.55, { nx: .3, sx: .12, lhw: 1, rhw: 1, lhx: .03, lhy: -.0, lhz: .38, rhx: .1, rhy: -.06, rhz: .22 }], [.8, { nx: .3, sx: .12, lhw: 1, rhw: 1, lhx: .03, lhy: .05, lhz: .33, rhx: .03, rhy: .0, rhz: .36 }], [1.05, { nx: .12, lhw: 1, rhw: 1, lhx: .2, lhy: .08, lhz: .28, rhx: .2, rhy: .08, rhz: .28 }], [1.2, { nx: -.02, lhw: 1, rhw: 1, lhx: .0, lhy: .08, lhz: .33, rhx: .0, rhy: .08, rhz: .33 }], [1.35, { nx: -.02, lhw: 1, rhw: 1, lhx: .07, lhy: .08, lhz: .32, rhx: .07, rhy: .08, rhz: .32 }], [1.6, { nx: -.05, lhw: 1, rhw: 1, lhx: .0, lhy: .07, lhz: .33, rhx: .0, rhy: .07, rhz: .33 }]] },
  whistle: { dur: .9, mask: 'upper', hold: true, keys: [[0, {}], [.25, { rhw: 1, rhx: .02, rhy: .34, rhz: .25, lS: 2.6, lE: .1, lR: .2, nx: -.05 }], [.9, { rhw: 1, rhx: .02, rhy: .34, rhz: .25, lS: 2.7, lE: .1, lR: .2, nx: -.1 }]] },
  carryBag: { dur: 1e9, mask: 'upper', fn: t => ({ rR: .28, rE: .15, rS: 0, sz: .06 }) },
  flinch: { dur: .9, keys: [[0, {}], [.15, { sx: -.25, nx: -.25, lS: 1.0, rS: 1.0, lR: .6, rR: .6, lE: 1.7, rE: 1.7, y: -.06, hpz: -.05 }], [.9, {}]] },
  // conversational gestures for the host: deterministic beat gestures with both hands
  talk: { dur: 1e9, mask: 'upper', fn: (t, s) => { const b = (f, p) => .5 + .5 * Math.sin(t * f + p + s), e = b(2.3, 0), g = b(3.1, 1.7), q = b(1.3, .6); return { lhw: 1, rhw: 1, lhx: .2 + .12 * q, lhy: -.12 + .22 * e, lhz: .24 + .08 * g, rhx: .2 + .14 * g, rhy: -.12 + .24 * b(2.7, 2.6), rhz: .24 + .08 * e, sy: .1 * Math.sin(t * 1.7 + s), sz: .04 * Math.sin(t * 2.1), sx: .05 + .03 * Math.sin(t * 3), nz: .07 * Math.sin(t * 2.4 + 1), nx: .05 * Math.sin(t * 4.2), ny: .09 * Math.sin(t * 1.5), lH: -.5 + .5 * e, rH: -.5 + .5 * g, lC: .1 + .45 * b(1.9, .4), rC: .1 + .45 * b(2.2, 2), hpx: .02 * Math.sin(t * 1.2) }; } },
  shrug: { dur: 1.2, mask: 'upper', keys: [[0, {}], [.25, { lS: .35, rS: .35, lR: .75, rR: .75, lE: 1.9, rE: 1.9, lT: -1, rT: -1, nz: .14, sx: -.04 }], [.8, { lS: .35, rS: .35, lR: .8, rR: .8, lE: 1.9, rE: 1.9, lT: -1, rT: -1, nz: .16, sx: -.04 }], [1.2, {}]] },
};
const UP = new Set(['sx', 'sy', 'sz', 'nx', 'ny', 'nz', ...CH.filter(k => /^[lr](S|R|T|E|H|W|C|hw|hx|hy|hz|px|py|pz)$/.test(k))]);
export function clipPose(name, t, base, seed = 0) {
  const c = CLIPS[name]; if (!c) throw new Error('unknown clip ' + name); const o = { ...base };
  const src = c.mask === 'upper' ? base : REST; // full clips are authored against REST
  if (!c.mask) Object.assign(o, REST);
  if (c.fn) Object.assign(o, c.fn(t, seed)); else { const ts = c.keys.map(k => k[0]); const used = new Set(c.keys.flatMap(k => Object.keys(k[1]))); for (const k of used) o[k] = curve(ts, c.keys.map(q => q[1][k] ?? src[k]), t); }
  if (c.sway) { o.sz += .035 * Math.sin(t * 2.1 + seed); o.nz += .04 * Math.sin(t * 1.6 + seed); o.y += .008 * Math.sin(t * 4); }
  if (c.mask) for (const k of CH) if (!UP.has(k) && k !== 'hpx' && k !== 'hpz') o[k] = base[k];
  return o;
}
