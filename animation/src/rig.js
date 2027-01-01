// Skeletal character rig: procedural skinned body, leg/arm IK, 2D-drawn face on a curved 3D patch.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { drawFace } from './face.js';

export const D = { hipY: .92, thigh: .43, shin: .42, ankle: .075, hipX: .092, spine: .15, chest: .15, neck: .27, head: .07, shX: .205, shY: .2, uarm: .265, farm: .25, R: .19 };
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const C = c => new THREE.Color(c);

let grad;
export function toonRamp() {
  if (grad) return grad;
  const d = new Uint8Array([92, 92, 168, 232, 255, 255]);
  grad = new THREE.DataTexture(d, 6, 1, THREE.RedFormat); grad.minFilter = grad.magFilter = THREE.LinearFilter; grad.needsUpdate = true; return grad;
}
const DEFORM = `#include <begin_vertex>
  if (fi.w > 0.) { float a = -fi.z * (fi.z > 0. ? uCurl.x : uCurl.y) * fi.w; vec2 q = transformed.xy - fi.xy; transformed.xy = fi.xy + vec2(q.x * cos(a) - q.y * sin(a), q.x * sin(a) + q.y * cos(a)); }
  if (cl > 0.) { float r = sin(position.y * 46. + position.x * 17. - uWave.w * 9.) * .5 + sin(position.y * 23. - position.z * 31. + uWave.w * 13.) * .5; transformed += uWave.xyz * cl + normal * (r * uRip * cl); }`;
const DHEAD = 'attribute float cl; attribute vec4 fi; uniform vec4 uWave; uniform vec2 uCurl; uniform float uRip;\n';
const bindDeform = (s, d) => { s.uniforms.uWave = d.wave; s.uniforms.uCurl = d.curl; s.uniforms.uRip = d.rip; s.vertexShader = DHEAD + s.vertexShader.replace('#include <begin_vertex>', DEFORM); };
export function toon(opts = {}, rim = .35, deform = null) {
  const m = new THREE.MeshToonMaterial({ gradientMap: toonRamp(), ...opts });
  if (rim) m.onBeforeCompile = s => { if (deform) bindDeform(s, deform);
    s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>',
      `float rimF = pow(1.0 - clamp(dot(normalize(vViewPosition), normal),0.,1.), 3.2);
       outgoingLight += vec3(1.0,.86,.62) * smoothstep(.35,.6,rimF) * ${rim.toFixed(2)} * clamp(normal.y*.6+.55,0.,1.);
       #include <opaque_fragment>`);
  };
  return m;
}
export function outlineMat(u, color = '#171326', own = false, deform = null) {
  const m = new THREE.MeshBasicMaterial({ color, side: THREE.BackSide });
  m.onBeforeCompile = s => { s.uniforms.uT = u; if (deform) bindDeform(s, deform); const at = deform ? DEFORM : '#include <begin_vertex>';
    s.vertexShader = 'uniform float uT;\n' + (own ? 'attribute float ow;\n' : '') + s.vertexShader.replace(at, at + '\n transformed += normalize(normal)*uT' + (own ? '*ow' : '') + ';'); };
  return m;
}

// ---- geometry helpers: every part is authored in bind pose, root space ----
let CL = null, FI = null; // cloth weight fn(x,y,z) and finger data for the part being built
function finish(g, color, skinFn, ow = 1) {
  { const p = g.attributes.position, c = new Float32Array(p.count), f = new Float32Array(p.count * 4); for (let i = 0; i < p.count; i++) { if (CL) c[i] = CL(p.getX(i), p.getY(i), p.getZ(i)); if (FI) f.set([FI.x, FI.y, FI.s, ss(FI.y + .01, FI.y - FI.l * 1.9, p.getY(i))], i * 4); } g.setAttribute('cl', new THREE.BufferAttribute(c, 1)); g.setAttribute('fi', new THREE.BufferAttribute(f, 4)); }
  const owA = new Float32Array(g.attributes.position.count); for (let i = 0; i < owA.length; i++) owA[i] = typeof ow === 'function' ? ow(g.attributes.position.getX(i), g.attributes.position.getY(i)) : ow; g.setAttribute('ow', new THREE.BufferAttribute(owA, 1));
  const p = g.attributes.position, n = p.count;
  if (!g.attributes.color) { const c = new Float32Array(n * 3); const k = C(color); for (let i = 0; i < n; i++) c.set([k.r, k.g, k.b], i * 3); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); }
  const si = new Uint16Array(n * 4), sw = new Float32Array(n * 4);
  for (let i = 0; i < n; i++) { const w = skinFn(p.getX(i), p.getY(i), p.getZ(i)); w.forEach(([b, v], j) => { si[i * 4 + j] = b; sw[i * 4 + j] = v; }); }
  g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4));
  g.deleteAttribute('uv'); return g;
}
// rings: [{c:[x,y,z], a, b, col}] ; axis 'y' (ellipse in xz) or 'z' (ellipse in xy)
function tube(rings, seg, axis, skinFn, ow = 1) {
  const pos = [], col = [], idx = [];
  rings.forEach(r => { const k = C(r.col); for (let j = 0; j < seg; j++) { const t = j / seg * Math.PI * 2, ex = r.e || 1, sp = q => Math.sign(q) * Math.pow(Math.abs(q), ex), x = sp(Math.cos(t)) * r.a, w = sp(Math.sin(t)) * r.b;
    pos.push(r.c[0] + x, r.c[1] + (axis === 'z' ? w : 0), r.c[2] + (axis === 'z' ? 0 : w)); col.push(k.r, k.g, k.b); } });
  for (let i = 0; i < rings.length - 1; i++) for (let j = 0; j < seg; j++) { const a = i * seg + j, b = i * seg + (j + 1) % seg, c = a + seg, d = b + seg; idx.push(a, b, c, b, d, c); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx);
  // orient outward
  const cx = rings.reduce((s, r) => s.add(V(...r.c)), V(0, 0, 0)).multiplyScalar(1 / rings.length);
  g.computeVertexNormals(); const m = Math.floor(rings.length / 2) * seg, n = g.attributes.normal; const rc = V(...rings[Math.floor(rings.length / 2)].c);
  const out = V(pos[m * 3], pos[m * 3 + 1], pos[m * 3 + 2]).sub(rc);
  if (out.dot(V(n.getX(m), n.getY(m), n.getZ(m))) < 0) { const I = g.index.array; for (let i = 0; i < I.length; i += 3) { const t = I[i]; I[i] = I[i + 1]; I[i + 1] = t; } g.computeVertexNormals(); }
  return finish(g, null, skinFn, ow);
}
function ell(x, y, z, a, b, c, color, bone, seg = 16, rot, ow = 1) {
  const g = new THREE.SphereGeometry(1, seg, Math.round(seg * .7)); g.scale(a, b, c); if (rot) g.applyMatrix4(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...rot))); g.translate(x, y, z);
  return finish(g, color, () => [[bone, 1]], ow);
}
const lerp = (a, b, t) => a + (b - a) * t, cl = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ss = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x); };

const B = { hips: 0, spine: 1, chest: 2, neck: 3, head: 4, Lsh: 5, Lel: 6, Lhd: 7, Rsh: 8, Rel: 9, Rhd: 10, Lhip: 11, Lkn: 12, Lan: 13, Rhip: 14, Rkn: 15, Ran: 16 };

function headShape(dir, k) { // dir unit -> surface point relative head centre
  const R = D.R; let { x, y, z } = dir; let jw = y < 0 ? 1 - .24 * Math.pow(-y, 1.4) : 1 - .05 * y;
  return V(x * R * .98 * jw, y * R * 1.13, z * R * 1.02 * (y < 0 ? 1 - .1 * Math.pow(-y, 2) : 1) + (y < 0 ? .012 * -y : 0)).multiplyScalar(k);
}
function headGeo(seg, kfn) {
  const g = new THREE.SphereGeometry(1, seg, Math.round(seg * .75)), p = g.attributes.position, d = V(0, 0, 0);
  for (let i = 0; i < p.count; i++) { d.set(p.getX(i), p.getY(i), p.getZ(i)); const q = headShape(d, kfn(d)); p.setXYZ(i, q.x, q.y, q.z); }
  g.computeVertexNormals(); // fix seam normals
  const n = g.attributes.normal, W = seg + 1, H = Math.round(seg * .75) + 1;
  for (let r = 0; r < H; r++) { const a = r * W, b = a + W - 1; const s = V(n.getX(a) + n.getX(b), n.getY(a) + n.getY(b), n.getZ(a) + n.getZ(b)).normalize(); n.setXYZ(a, s.x, s.y, s.z); n.setXYZ(b, s.x, s.y, s.z); }
  return g;
}
const sm = (a, b, x) => ss(a, b, x);
function hairParts(style, color, hy) {
  const parts = [], add = (g) => { g.translate(0, hy, 0); parts.push(finish(g, color, () => [[B.head, 1]])); };
  const blob = (x, y, z, r, sq = 1) => parts.push(ell(x, hy + y, z, r, r * sq, r, color, B.head, 12));
  if (style === 'bald') return parts;
  const line = (d, front, side) => { // 1 where hair grows
    const f = d.z > 0 ? sm(front - .05, front + .05, d.y + .18 * Math.abs(d.x)) : 1; const s = d.z > -.25 ? sm(side - .06, side + .06, d.y) : sm(-.55, -.42, d.y);
    return Math.min(f, d.z > .35 ? 1 : s); };
  const shell = (front, side, kf) => add(headGeo(56, d => { const m = line(d, front, side); return m < .5 ? .9 : kf(d); }));
  const wav = (d, f) => Math.sin(Math.atan2(d.x, d.z) * f);
  if (style === 'crop') shell(.5, .05, d => 1.06 + .04 * Math.max(0, d.y));
  if (style === 'quiff') shell(.46, .02, d => 1.07 + .05 * d.y + .36 * sm(.25, .85, d.y) * sm(-.5, .7, d.z) + .05 * sm(.3,.7,d.y) * d.x + .025 * wav(d, 9) * d.y);
  if (style === 'flat') shell(.5, .1, d => d.y > .45 ? Math.min(1.42, 1.17 / Math.max(d.y, .6)) : 1.06);
  if (style === 'messy') { shell(.45, -.05, d => 1.1 + .07 * Math.sin(d.x * 17) * Math.cos(d.z * 15) * d.y); [[-.1, .2, .1], [0, .225, .12], [.1, .2, .1], [.05, .24, 0], [-.07, .235, -.02], [.13, .17, -.03], [-.14, .16, -.03]].forEach(a => blob(...a, .058)); }
  if (style === 'curly' || style === 'buns') {
    shell(.5, -.02, d => 1.08);
    const n = style === 'curly' ? 70 : 34; for (let i = 0; i < n; i++) { const y = 1 - (i + .5) / n * 1.15, r = Math.sqrt(Math.max(0, 1 - y * y)), a = i * 2.39996; const d = V(Math.cos(a) * r, y, Math.sin(a) * r);
      if (line(d, .46, .05) < .6) continue; const q = headShape(d, style === 'curly' ? 1.12 : 1.04); blob(q.x, q.y, q.z, style === 'curly' ? .05 : .036); }
    if (style === 'buns') for (const s of [-1, 1]) for (let i = 0; i < 26; i++) { const y = 1 - (i + .5) / 13 , r = Math.sqrt(Math.max(0, 1 - y * y)), a = i * 2.39996; blob(s * .145 + Math.cos(a) * r * .062, .235 + y * .062, -.02 + Math.sin(a) * r * .062, .042); }
  }
  if (style === 'pony') { shell(.48, .0, d => 1.07 + .03 * d.y); for (let i = 0; i < 9; i++) blob(0, .1 - i * i * .0045, -.2 - .035 * Math.sin(i / 8 * 2.4) * 2, .055 - i * .003); }
  return parts;
}
export function buildBody(ch) {
  const g = [], k = ch.kit, sk = ch.skin, bulk = ch.bulk || 1;
  const hY = D.hipY, spY = hY + .06, chY = spY + D.spine, nkY = chY + D.neck, hdY = nkY + D.head, shY = chY + D.shY;
  // torso
  const T = (y, a, b, col, oz = 0) => ({ c: [0, y, oz], a: a * bulk, b: b * bulk, col, e: y < chY + .2 ? .74 : 1 });
  const sh = k.shirt, yk = k.yoke || sh, hem = hY - .1;
  const coat = !!k.coat; const hemY = coat ? hY - .34 : hem;
  const tors = [T(hemY, .001, .001, sh), T(hemY + .02, .15, .1, '#14121f'), T(hemY, coat ? .225 : .208, coat ? .175 : .165, k.hem || sh), T(hemY + .025, coat ? .22 : .206, coat ? .172 : .163, k.hem || sh), T(hemY + .025, coat ? .22 : .206, coat ? .172 : .163, sh), T(hY + .04, .172, .128, sh), T(hY + .14, .158, .114, sh), T(hY + .24, .172, .12, sh), T(chY + .1, .19, .127, sh), T(chY + .1, .19, .127, yk), T(chY + .165, .196, .122, yk), T(chY + .215, .183, .108, yk), T(chY + .25, .135, .09, yk), T(chY + .268, .088, .078, yk), T(chY + .268, .086, .078, k.collar || k.trim || '#fff'), T(chY + .292, .074, .07, k.collar || k.trim || '#fff', .004), T(chY + .292, .05, .05, sk, .004)];
  const tw = (x, y) => { const a = ss(hY, spY + .05, y), b = ss(spY + .06, chY + .08, y); return [[B.hips, 1 - a], [B.spine, a * (1 - b)], [B.chest, a * b]]; };
  CL = (x, y) => ss(chY + .05, hemY, y); g.push(tube(tors, 28, 'y', tw)); CL = null;
  g.push(tube([{ c: [0, nkY - .07, 0], a: .057, b: .057, col: sk }, { c: [0, nkY + .03, 0], a: .053, b: .055, col: sk }, { c: [0, nkY + .09, .0], a: .05, b: .05, col: sk }], 14, 'y', (x, y) => { const a = ss(nkY - .04, nkY + .06, y); return [[B.chest, 1 - a], [B.neck, a]]; }));
  // pelvis
  if (!coat) g.push(ell(0, hY - .06, 0, .155 * bulk, .1, .12 * bulk, k.shorts, B.hips, 20));
  for (const s of [1, -1]) {
    const L = s > 0, bh = L ? B.Lhip : B.Rhip, bk = L ? B.Lkn : B.Rkn, ba = L ? B.Lan : B.Ran, x = s * D.hipX, kY = hY - D.thigh, aY = kY - D.shin;
    const lw = (X, y) => { const a = ss(kY + .07, kY - .07, y) , c = ss(hY + .02, hY - .1, y); return [[B.hips, (1 - a) * (1 - c) * .5], [bh, (1 - a) * (1 - (1 - c) * .5)], [bk, a]]; };
    const pants = k.pants; const th = pants || sk, sc = k.socks || pants || '#fff', r = (y, a, b, col, oz = 0) => ({ c: [x, y, oz], a: a * bulk, b: b * bulk, col });
    if (pants) g.push(tube([r(hY - .02, .05, .07, pants), r(hY - .08, .074, .086, pants), r(hY - .14, .086, .094, pants), r(hY - .2, .09, .096, pants), r(kY + .03, .078, .082, pants), r(kY - .05, .074, .078, pants), r(kY - .2, .072, .078, pants, -.006), r(aY + .1, .066, .072, pants), r(aY + .03, .07, .078, pants), r(aY + .028, .05, .055, k.hem || pants), r(aY - .0, .045, .05, pants)], 18, 'y', lw));
    else {
      g.push(tube([r(hY - .02, .07, .08, k.shorts), r(hY - .12, .083, .09, k.shorts), r(hY - .175, .08, .087, k.shorts), r(hY - .175, .08, .087, th), r(hY - .26, .074, .082, th), r(kY + .06, .06, .066, th), r(kY, .056, .063, th, .004), r(kY - .045, .054, .058, th), r(kY - .045, .058, .062, sc), r(kY - .075, .061, .066, k.sockTop || sc, -.004), r(kY - .1, .061, .068, k.sockTop || sc, -.007), r(kY - .1, .061, .068, sc, -.007), r(kY - .15, .063, .074, sc, -.013), r(kY - .24, .053, .06, sc, -.009), r(aY + .07, .04, .044, sc), r(aY, .04, .046, sc)], 18, 'y', lw));
      const sw = (X, y) => { const c = ss(hY + .03, hY - .1, y); return [[B.hips, 1 - c * .85], [bh, c * .85]]; };
      CL = (q, y) => .22 * ss(hY - .12, hY - .24, y); g.push(tube([r(hY + .0, .03, .06, k.shorts), r(hY - .05, .066, .086, k.shorts), r(hY - .11, .084, .1, k.shorts), r(hY - .15, .1, .115, k.shorts), r(hY - .215, .11, .122, k.shorts), r(hY - .215, .11, .122, k.trim || k.shorts), r(hY - .238, .112, .124, k.trim || k.shorts), r(hY - .236, .09, .1, '#14121f')], 20, 'y', sw)); CL = null;
    }
    const bt = k.boots || '#fff', so = k.sole || '#22202e', fz = (z, y, a, b, col) => ({ c: [x, aY - .02 + y, z], a, b, col });
    g.push(tube([fz(-.088, .0, .001, .001, bt), fz(-.085, -.002, .03, .03, bt), fz(-.05, .008, .046, .05, bt), fz(.0, .012, .051, .056, bt), fz(.06, -.003, .053, .044, bt), fz(.12, -.014, .053, .034, bt), fz(.165, -.02, .044, .027, bt), fz(.19, -.024, .024, .018, bt), fz(.197, -.025, .001, .001, bt)], 16, 'z', () => [[ba, 1]]));
    g.push(tube([fz(-.09, -.045, .001, .001, so), fz(-.088, -.045, .03, .011, so), fz(-.0, -.046, .05, .012, so), fz(.11, -.046, .056, .012, so), fz(.175, -.045, .044, .011, so), fz(.203, -.043, .001, .001, so)], 14, 'z', () => [[ba, 1]]));
    // arm
    const X = s * D.shX * (bulk * .5 + .5), eY = shY - D.uarm, wY = eY - D.farm, b1 = L ? B.Lsh : B.Rsh, b2 = L ? B.Lel : B.Rel, b3 = L ? B.Lhd : B.Rhd;
    const aw = (q, y) => { const a = ss(eY + .055, eY - .055, y); return [[b1, 1 - a], [b2, a]]; }, ar = (y, a, b, col) => ({ c: [X, y, 0], a: a * (bulk * .6 + .4), b: b * (bulk * .6 + .4), col });
    const sl = k.sleeve || sh, full = k.longSleeve, as = full ? sl : sk;
    const rings = [ar(shY + .062, .001, .001, sl), ar(shY + .058, .032, .036, sl), ar(shY + .036, .062, .066, sl), ar(shY + .005, .076, .079, sl), ar(shY - .03, .077, .08, sl), ar(shY - .08, .072, .075, sl)];
    if (full) rings.push(ar(eY + .05, .058, .06, sl), ar(eY, .055, .057, sl), ar(eY - .1, .052, .055, sl), ar(wY + .045, .047, .048, sl), ar(wY + .045, .05, .05, k.cuff || k.trim || sl), ar(wY + .01, .046, .047, k.cuff || k.trim || sl), ar(wY + .01, .03, .03, sk));
    else rings.push(ar(shY - .125, .074, .077, sl), ar(shY - .125, .074, .077, k.trim || sl), ar(shY - .147, .075, .078, k.trim || sl), ar(shY - .145, .05, .05, sk), ar(eY + .05, .047, .048, sk), ar(eY, .043, .045, sk), ar(eY - .07, .046, .048, sk), ar(wY + .04, .034, .037, sk), ar(wY, .03, .033, sk));
    g.push(tube(rings, 16, 'y', aw, (q, y) => .25 + .75 * ss(shY + .05, shY - .09, y)));
    const gl = k.gloves, hc = gl || sk, q = gl ? 1.32 : 1.05, hy = wY - .045 * q;
    if (gl) g.push(tube([ar(wY + .075, .04, .04, k.gloveTrim || '#fff'), ar(wY + .07, .06, .062, k.gloveTrim || '#fff'), ar(wY + .01, .06, .063, k.gloveTrim || '#fff'), ar(wY - .03, .04, .045, gl)], 14, 'y', () => [[b3, .6], [b2, .4]]));
    g.push(ell(X, hy, .002, .026 * q, .05 * q, .042 * q, hc, b3, 14));
    for (let f = 0; f < 4; f++) { FI = { x: X - s * .012, y: hy - .04 * q, s, l: .035 * q }; const fz2 = (f - 1.5) * .021 * q, fl = [.03, .035, .033, .026][f] * (gl ? 1.05 : 1.05); g.push(ell(X - s * .006, hy - .045 * q - fl * .55, fz2, .0145 * q, fl, .0125 * q, hc, b3, 8, [0, 0, -s * .05])); } FI = null;
    g.push(ell(X - s * .008, hy + .0, .045 * q, .0135 * q, .033 * q, .013 * q, hc, b3, 8, [-.7, 0, 0]));
  }
  // head
  const hc = hdY + D.R * .93, hg = headGeo(40, () => 1); hg.translate(0, hc, 0); g.push(finish(hg, sk, () => [[B.head, 1]]));
  const ear = C(sk).multiplyScalar(.93); for (const s of [-1, 1]) g.push(ell(s * D.R * .98, hc - .01, -.005, .022, .045, .032, ear, B.head, 12, [0, s * .35, 0]));
  g.push(ell(0, hc - .022, D.R * 1.03, .021, .027, .026, C(sk).lerp(C('#e2604a'), .16), B.head, 14, undefined, 0));
  hairParts(ch.hair, ch.hairColor, hc).forEach(x => g.push(x));
  if (ch.beard) { const bg = headGeo(56, d => { const ax = Math.abs(d.x); const top = ax > .55 ? -.05 + (ax - .55) * .5 : -.36; const mouth = Math.hypot(d.x / .5, (d.y + .5) / .17) < 1 && d.z > .3; return d.z > -.2 && d.y < top && !mouth ? 1.035 : .9; }); bg.translate(0, hc, 0); g.push(finish(bg, ch.hairColor, () => [[B.head, 1]])); }
  if (ch.headphones) { for (const s of [-1, 1]) g.push(ell(s * .1, nkY - .01, .075, .038, .05, .03, ch.headphones, B.chest, 14, [0, s * .6, 0])); const tg = new THREE.TorusGeometry(.105, .016, 8, 24, Math.PI * 1.25); tg.rotateX(-Math.PI / 2 + .25); tg.rotateY(Math.PI * 1.125 + Math.PI / 2 * 0); tg.translate(0, nkY - .005, .0); g.push(finish(tg, '#f4efe6', () => [[B.chest, 1]])); }
  if (ch.scarf) { const tg = new THREE.TorusGeometry(.082, .036, 10, 24); tg.rotateX(Math.PI / 2); tg.translate(0, nkY - .035, .005); g.push(finish(tg, ch.scarf[0], () => [[B.chest, 1]])); for (const sx of [-1, 1]) { const R2 = [], L = sx > 0 ? 7 : 5; for (let i = 0; i <= L; i++) { const y = nkY - .03 - i * .04, z = .1 + .034 * ss(0, 2, i), w = .036, e2 = { c: [sx * (.05 + .004 * i), y, z], a: w, b: .013 }; if (i) R2.push({ ...e2, col: ch.scarf[(i - 1) % 2] }); R2.push({ ...e2, a: i === 0 || i === L ? .03 : w, col: ch.scarf[i % 2] }); } CL = (x, y) => .5 * ss(nkY - .1, nkY - .3, y); g.push(tube(R2, 12, 'y', () => [[B.chest, 1]], .7)); CL = null; } }
  if (ch.tash) for (const s of [-1, 1]) g.push(ell(s * D.R * .17, hc - D.R * .3, D.R * 1.0, D.R * .2, D.R * .075, D.R * .09, ch.tash, B.head, 12, [0, 0, s * -.28], .6));
  if (ch.flatcap) { const R = D.R, cg = headGeo(40, d => d.y > .36 ? 1.1 : .9); cg.translate(0, hc, 0); g.push(finish(cg, ch.flatcap, () => [[B.head, 1]])); g.push(ell(0, hc + R * .72, R * .12, R * 1.02, R * .42, R * 1.1, ch.flatcap, B.head, 22, [.16, 0, 0])); g.push(ell(0, hc + R * .43, R * .78, R * .72, R * .075, R * .52, C(ch.flatcap).multiplyScalar(.82), B.head, 18, [.2, 0, 0])); }
  if (ch.helmet) { const R = D.R, cg = headGeo(40, d => d.y > .34 ? 1.12 : .9); cg.translate(0, hc, 0); g.push(finish(cg, ch.helmet, () => [[B.head, 1]])); g.push(ell(0, hc + R * .78, -.005, R * .92, R * .95, R * .96, ch.helmet, B.head, 22)); g.push(ell(0, hc + R * .4, .02, R * 1.2, R * .07, R * 1.32, ch.helmet, B.head, 22)); g.push(ell(0, hc + R * 1.72, -.005, R * .12, R * .12, R * .12, '#cfd6e2', B.head, 10)); g.push(ell(0, hc + R * .86, R * .93, R * .26, R * .3, R * .08, '#cfd6e2', B.head, 14)); }
  if (ch.cap) { const cg = headGeo(40, d => d.y > .3 ? 1.12 : .9); cg.translate(0, hc, 0); g.push(finish(cg, ch.cap, () => [[B.head, 1]])); g.push(ell(0, hc + .075, .2, .11, .012, .1, ch.cap, B.head, 14, [.12, 0, 0])); }
  const m = mergeGeometries(g.map(x => x.index ? x : x), false); return { geo: m, headC: hc, dims: { hY, spY, chY, nkY, hdY, shY } };
}
const bodyCache = new Map();
function numberTex(num, color, name) {
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'); x.fillStyle = color; x.textAlign = 'center';
  x.font = '150px Anton'; x.fillText(num, 128, 210); if (name) { x.font = '44px Anton'; x.fillText(name, 128, 50); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
export class Character {
  constructor(ch) {
    this.ch = ch; this.root = new THREE.Group(); const s = ch.height || 1; this.scale = s; this.root.scale.setScalar(s);
    const key = JSON.stringify(ch); if (!bodyCache.has(key)) bodyCache.set(key, buildBody(ch)); const { geo, headC, dims } = bodyCache.get(key); this.dims = dims; this.headC = headC;
    const b = this.b = []; const mk = (i, p, x, y, z) => { b[i] = new THREE.Bone(); b[i].position.set(x, y, z); if (p !== null) b[p].add(b[i]); };
    mk(B.hips, null, 0, D.hipY, 0); mk(B.spine, 0, 0, .06, 0); mk(B.chest, 1, 0, D.spine, 0); mk(B.neck, 2, 0, D.neck, 0); mk(B.head, 3, 0, D.head, 0);
    const bx = D.shX * ((ch.bulk || 1) * .5 + .5); this.bx = bx;
    for (const [s2, a, e, h] of [[1, 5, 6, 7], [-1, 8, 9, 10]]) { mk(a, 2, s2 * bx, D.shY, 0); mk(e, a, 0, -D.uarm, 0); mk(h, e, 0, -D.farm, 0); }
    for (const [s2, a, e, h] of [[1, 11, 12, 13], [-1, 14, 15, 16]]) { mk(a, 0, s2 * D.hipX, 0, 0); mk(e, a, 0, -D.thigh, 0); mk(h, e, 0, -D.shin, 0); }
    this.uT = { value: .006 }; this.def = { wave: { value: new THREE.Vector4() }, curl: { value: new THREE.Vector2(.45, .45) }, rip: { value: .002 } }; const mat = toon({ vertexColors: true }, .35, this.def); const mesh = new THREE.SkinnedMesh(geo, mat), ol = new THREE.SkinnedMesh(geo, outlineMat(this.uT, '#171326', true, this.def));
    // bind in unscaled space
    const tmp = new THREE.Group(); tmp.add(b[0]); tmp.updateMatrixWorld(true); const sk = new THREE.Skeleton(b); this.root.add(b[0]); this.root.add(mesh); this.root.add(ol); mesh.bind(sk, new THREE.Matrix4()); ol.bind(sk, new THREE.Matrix4());
    mesh.castShadow = true; mesh.receiveShadow = true; mesh.frustumCulled = ol.frustumCulled = false; mesh.bindMode = ol.bindMode = 'attached';
    // face patch
    this.cv = document.createElement('canvas'); this.cv.width = 448; this.cv.height = 512; this.ftex = new THREE.CanvasTexture(this.cv); this.ftex.colorSpace = THREE.SRGBColorSpace; this.ftex.generateMipmaps = true; this.ftex.minFilter = THREE.LinearMipmapLinearFilter; this.ftex.anisotropy = 4;
    const pg = new THREE.PlaneGeometry(2, 2, 32, 32), p = pg.attributes.position, uv = pg.attributes.uv; const q = V(0, 0, 0);
    for (let i = 0; i < p.count; i++) { let x = p.getX(i) * .93, y = p.getY(i) * .9; const r2 = Math.min(.985, x * x + y * y); q.set(x, y, Math.sqrt(1 - r2)); if (x * x + y * y > .985) q.normalize(); const o = headShape(q, 1.008); p.setXYZ(i, o.x, o.y, o.z); }
    pg.computeVertexNormals(); this.face = new THREE.Mesh(pg, new THREE.MeshToonMaterial({ gradientMap: toonRamp(), map: this.ftex, transparent: true, alphaTest: .02, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 })); this.face.receiveShadow = false; this.face.renderOrder = 2;
    this.face.position.y = D.R * .93; b[4].add(this.face);
    const patch = (w, h, y0, back, tex, xo = 0) => { const gp = new THREE.PlaneGeometry(w, h, 12, 6), pp = gp.attributes.position, bk = ch.bulk || 1; for (let i = 0; i < pp.count; i++) { const x = pp.getX(i) + xo, yy = pp.getY(i) + y0; const a = .194 * bk, bb = .127 * bk, co = Math.pow(Math.min(1, Math.abs(x) / a), 1 / .74); const z = bb * Math.pow(Math.max(0, 1 - co * co), .37) + .006; pp.setXYZ(i, back ? -x : x, yy, back ? -z : z); } gp.computeVertexNormals(); const me = new THREE.Mesh(gp, new THREE.MeshToonMaterial({ gradientMap: toonRamp(), map: tex, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, side: THREE.DoubleSide })); me.renderOrder = 2; b[B.chest].add(me); };
    if (ch.kit.number) patch(.25, .27, .045, true, numberTex(ch.kit.number, ch.kit.numColor || '#fff', ch.kit.name)); if (ch.kit.front) patch(.085, .085, .13, false, numberTex(ch.kit.front, ch.kit.numColor || '#fff'), .085);
    this.root.traverse(o => { o.userData.char = this; });
  }
  drawFace(f) { drawFace(this.cv, f, this.ch); if (this.ch.metal) { const x = this.cv.getContext('2d'); x.save(); x.globalCompositeOperation = 'source-atop'; x.globalAlpha = .9; x.fillStyle = this.ch.metal; x.fillRect(0, 0, this.cv.width, this.cv.height); x.restore(); } this.ftex.needsUpdate = true; }
  // apply a pose (see pose.js for channels)
  apply(P) {
    const b = this.b, E = (o, x, y, z, or = 'YXZ') => o.quaternion.setFromEuler(new THREE.Euler(x, y, z, or));
    b[0].position.set(P.hpx, D.hipY + P.y, P.hpz); E(b[0], P.hx, P.hy, P.hz); E(b[1], P.sx * .45, P.sy * .4, P.sz * .5); E(b[2], P.sx * .55, P.sy * .6, P.sz * .5); E(b[3], P.nx * .4, P.ny * .4, P.nz * .4); E(b[4], P.nx * .6, P.ny * .6, P.nz * .6);
    this.def.curl.value.set(P.lC, P.rC);
    b[0].updateMatrix(); const hinv = b[0].matrix.clone().invert(), hq = b[0].quaternion.clone();
    for (const [s, a, e, h, c] of [[1, 11, 12, 13, 'l'], [-1, 14, 15, 16, 'r']]) {
      const t = V(P[c + 'fx'], P[c + 'fy'] + D.ankle, P[c + 'fz']).applyMatrix4(hinv).sub(b[a].position); const L1 = D.thigh, L2 = D.shin; let d = t.length(); const mx = L1 + L2 - .004; const dir = t.clone().normalize(); d = cl(d, .2, mx);
      const pole = V(s * P[c + 'k'], 0, 1).applyAxisAngle(V(0, 1, 0), P[c + 'fw'] * .5); const y = dir.clone().negate(), x = new THREE.Vector3().crossVectors(y, pole).normalize(), z = new THREE.Vector3().crossVectors(x, y);
      const A = Math.acos(cl((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1)), K = Math.PI - Math.acos(cl((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2), -1, 1));
      b[a].quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)).multiply(new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), -A)); E(b[e], K, 0, 0);
      const par = hq.clone().multiply(b[a].quaternion).multiply(b[e].quaternion); const want = new THREE.Quaternion().setFromEuler(new THREE.Euler(P[c + 'fp'], P[c + 'fw'], 0, 'YXZ')); const loc = par.invert().multiply(want);
      const lim = new THREE.Euler().setFromQuaternion(loc, 'XYZ'); E(b[h], cl(lim.x, -.75, .95), cl(lim.y, -.7, .7), cl(lim.z, -.45, .45), 'XYZ');
    }
    for (const [s, a, e, h, c] of [[1, 5, 6, 7, 'l'], [-1, 8, 9, 10, 'r']]) {
      const q = new THREE.Quaternion().setFromAxisAngle(V(0, 0, 1), s * P[c + 'R']).multiply(new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), -P[c + 'S'])).multiply(new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), -s * P[c + 'T'])); let el = P[c + 'E'];
      const w = P[c + 'hw']; if (w > .001) { const t = V(s * P[c + 'hx'], P[c + 'hy'], P[c + 'hz']).sub(b[a].position); const L1 = D.uarm, L2 = D.farm; let d = cl(t.length(), .08, L1 + L2 - .003); const dir = t.normalize(), pole = V(s * P[c + 'px'], P[c + 'py'], P[c + 'pz']).normalize();
        const y = dir.clone().negate(), x = new THREE.Vector3().crossVectors(y, pole.clone().negate()).normalize(), z = new THREE.Vector3().crossVectors(x, y); const A = Math.acos(cl((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1)), K = Math.PI - Math.acos(cl((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2), -1, 1));
        const iq = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)).multiply(new THREE.Quaternion().setFromAxisAngle(V(1, 0, 0), A)); q.slerp(iq, w); el = lerp(el, K, w); }
      b[a].quaternion.copy(q); E(b[e], -el, 0, 0); E(b[h], P[c + 'H'], 0, s * P[c + 'W'], 'XYZ');
    }
  }
  headPos(v = new THREE.Vector3()) { return this.b[4].localToWorld(v.set(0, D.R * .93, 0)); }
  jointPos(i, v = new THREE.Vector3()) { return this.b[B[i]].getWorldPosition(v); }
}
export { B };
