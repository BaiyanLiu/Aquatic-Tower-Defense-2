// node build.mjs outRawDir [all|base|forms] -> raw JSON (pack.mjs input) for the Archerfish tower (ETDModel::Archerfish), its two forms (ArcherfishTwin, ArcherfishDeadeye) and its water-jet shot (ShotArcherfish)
// Built in three.js with y up, written in UE space (x forward, y right, z up), unreal units. Prints the fish's mouth: the Muzzle pivot.
import * as THREE from 'three'; import fs from 'fs';
import { mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
const out = process.argv[2]; fs.mkdirSync(out, { recursive: true });
let seed = 7; const R = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const C = h => new THREE.Color(h);
const lerp = THREE.MathUtils.lerp, sstep = THREE.MathUtils.smoothstep, clamp = THREE.MathUtils.clamp;
// value noise
const hash = (x, y, z) => { let h = (x * 374761393 + y * 668265263 + z * 2147483647) | 0; h = (h ^ (h >>> 13)) * 1274126177 | 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967295; };
function noise(x, y, z) {
  const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z), fx = x - X, fy = y - Y, fz = z - Z;
  const s = t => t * t * (3 - 2 * t), u = s(fx), v = s(fy), w = s(fz);
  const L = (a, b, t) => a + (b - a) * t;
  return L(L(L(hash(X, Y, Z), hash(X + 1, Y, Z), u), L(hash(X, Y + 1, Z), hash(X + 1, Y + 1, Z), u), v),
           L(L(hash(X, Y, Z + 1), hash(X + 1, Y, Z + 1), u), L(hash(X, Y + 1, Z + 1), hash(X + 1, Y + 1, Z + 1), u), v), w) * 2 - 1;
}
const fbm = (x, y, z, o = 3) => { let a = 0, f = 1, s = 0.5; for (let i = 0; i < o; i++) { a += noise(x * f, y * f, z * f) * s; f *= 2.1; s *= 0.5; } return a; };

function part(list, geo, color, pos = [0, 0, 0], scl = 1, rot = [0, 0, 0], colorFn) {
  const m = new THREE.Matrix4().compose(new THREE.Vector3(...pos), new THREE.Quaternion().setFromEuler(new THREE.Euler(...rot)), new THREE.Vector3(...(Array.isArray(scl) ? scl : [scl, scl, scl])));
  list.push({ geo, color, m, colorFn }); return m;
}
const partM = (list, geo, color, m, colorFn) => list.push({ geo, color, m, colorFn });
const sph = (s = 32) => new THREE.SphereGeometry(1, s, Math.round(s * 0.75));
// displace a unit-ish geometry along its normals by fn(p) (in local space); returns indexed geometry
function displace(geo, fn) {
  const g = geo.index ? geo : mergeVertices(geo); g.computeVertexNormals(); const p = g.attributes.position, n = g.attributes.normal;
  for (let i = 0; i < p.count; i++) { const d = fn(p.getX(i), p.getY(i), p.getZ(i)); p.setXYZ(i, p.getX(i) + n.getX(i) * d, p.getY(i) + n.getY(i) * d, p.getZ(i) + n.getZ(i) * d); }
  g.computeVertexNormals(); return g;
}
function tubeGeo(pts, r0, r1 = r0, seg = 32, rad = 12, rfn) {
  const c = new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))); const g = new THREE.TubeGeometry(c, seg, 1, rad, false);
  const p = g.attributes.position; const N = rad + 1;
  for (let i = 0; i <= seg; i++) { const t = i / seg, ctr = c.getPointAt(t);
    for (let j = 0; j < N; j++) { const k = i * N + j; const a = j / rad * Math.PI * 2; const r = (r0 + (r1 - r0) * t) * (rfn ? rfn(t, a) : 1);
      const v = new THREE.Vector3().fromBufferAttribute(p, k).sub(ctr).normalize().multiplyScalar(r).add(ctr); p.setXYZ(k, v.x, v.y, v.z); } }
  g.computeVertexNormals(); return { g, c };
}
function tube(list, pts, r0, r1, color, opts = {}) {
  const { g, c } = tubeGeo(pts, r0, r1, opts.seg ?? 32, opts.rad ?? 12, opts.rfn);
  part(list, g, color, [0, 0, 0], 1, [0, 0, 0], opts.colorFn ? (v, x, y, z) => opts.colorFn(v, x, y, z, g) : undefined);
  if (opts.caps !== false) { part(list, sph(12), opts.capColor ?? color ?? C(0x5e3e28), c.getPointAt(0).toArray(), r0); part(list, sph(12), opts.capColor ?? color ?? C(0x5e3e28), c.getPointAt(1).toArray(), r1); }
  return c;
}
function finGeo(pts, thick, wave = 0) {
  const s = new THREE.Shape(); s.moveTo(pts[0][0], pts[0][1]); s.splineThru(pts.slice(1).concat([pts[0]]).map(p => new THREE.Vector2(p[0], p[1])));
  let g = new THREE.ExtrudeGeometry(s, { depth: thick, bevelEnabled: true, bevelThickness: thick * 0.4, bevelSize: thick * 0.4, bevelSegments: 2, curveSegments: 24 }); g.translate(0, 0, -thick / 2);
  g = mergeVertices(g);
  if (wave) { const p = g.attributes.position; for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i); p.setZ(i, p.getZ(i) + Math.sin(Math.atan2(y, x) * 9) * wave * Math.min(1, Math.hypot(x, y) / 10)); } g.computeVertexNormals(); }
  return g;
}
// a fin: a membrane shading from Base at the root to Edge at the rim, with raised rays from the root to each outline point
function fin(list, root, pts, base, edge, rayC, pos, rot, thick = 1.4, nRays = 0) {
  const m = new THREE.Matrix4().compose(new THREE.Vector3(...pos), new THREE.Quaternion().setFromEuler(new THREE.Euler(...rot)), new THREE.Vector3(1, 1, 1));
  const g = finGeo(pts, thick, 0.5); const reach = Math.max(...pts.map(p => Math.hypot(p[0] - root[0], p[1] - root[1])));
  partM(list, g, null, m, (v, x, y, z) => { const t = clamp(Math.hypot(x - root[0], y - root[1]) / reach, 0, 1); const band = 0.5 + 0.5 * Math.sin(Math.atan2(y - root[1], x - root[0]) * 40); return base.clone().multiplyScalar(0.9 + 0.12 * band).lerp(edge, sstep(t, 0.6, 0.95) * 0.85); });
  // rays: along the outline, evenly
  const s = new THREE.Shape(); s.moveTo(pts[0][0], pts[0][1]); s.splineThru(pts.slice(1).concat([pts[0]]).map(p => new THREE.Vector2(p[0], p[1])));
  const outline = s.getSpacedPoints(120); const n = nRays || 7;
  const lo = Math.floor(outline.length * 0.05), hi = Math.floor(outline.length * 0.8);
  for (let k = 0; k < n; k++) { const o = outline[Math.round(lo + (hi - lo) * k / (n - 1))]; const tip = new THREE.Vector2(o.x, o.y);
    const mid = new THREE.Vector2(lerp(root[0], tip.x, 0.5), lerp(root[1], tip.y, 0.5));
    for (const side of [-1, 1]) { const { g: rg } = tubeGeo([[root[0], root[1], side * (thick * 0.9 + 0.3)], [mid.x, mid.y, side * (thick * 0.9 + 0.25)], [tip.x * 0.95 + root[0] * 0.05, tip.y * 0.95 + root[1] * 0.05, side * (thick * 0.9)]], 0.5, 0.22, 12, 6);
      partM(list, rg, rayC, m); } }
  return m;
}
// merge parts into UE space
function bake(list) {
  const P = [], N = [], Cc = [], I = [];
  for (const { geo, color, m, colorFn } of list) {
    let g = geo.index ? geo : mergeVertices(geo); const pre = g; g = g.clone(); g.applyMatrix4(m); if (!g.attributes.normal) g.computeVertexNormals();
    const base = P.length / 3, p = g.attributes.position, n = g.attributes.normal, lp = pre.attributes.position;
    for (let v = 0; v < p.count; v++) {
      const x = p.getX(v), y = p.getY(v), z = p.getZ(v); P.push(x, z, y); N.push(n.getX(v), n.getZ(v), n.getY(v));
      const c = colorFn ? colorFn(v, lp.getX(v), lp.getY(v), lp.getZ(v), x, y, z) : color; Cc.push(c.r, c.g, c.b);
    }
    const idx = g.index.array; for (let t = 0; t < idx.length; t += 3) I.push(base + idx[t], base + idx[t + 2], base + idx[t + 1]);
  }
  return { P, N, Cc, I };
}
const B64 = (a, T) => Buffer.from(new T(a).buffer).toString('base64');
function raw(pivot, list, looks, lookOf, solid = 1) {
  const b = bake(list); const look = new Uint16Array(b.I.length / 3);
  if (lookOf) { let t = 0; list.forEach((it, k) => { const g = it.geo.index ? it.geo : mergeVertices(it.geo); for (let i = 0; i < g.index.count / 3; i++) look[t++] = lookOf(k); }); }
  return { pivot, solid, looks, pos: B64(b.P, Float32Array), nrm: B64(b.N, Float32Array), col: B64(b.Cc, Float32Array), idx: B64(b.I, Uint32Array), look: Buffer.from(look.buffer).toString('base64') };
}
const VC = [{ c: [1, 1, 1], a: 1, M: 0, F: 0, vc: 1 }];

// ---------------- decor pieces ----------------
// a lumpy stone with pits, colour mottling and optional moss on top
function stone(L, pos, scl, rot, col, s, mossy = 0) {
  const g = displace(sph(28), (x, y, z) => fbm(x * 2.2 + s, y * 2.2, z * 2.2 + s * 0.3) * 0.12 + Math.max(0, noise(x * 6 + s, y * 6, z * 6) - 0.55) * -0.12);
  const base = C(col);
  part(L, g, null, pos, scl, rot, (v, x, y, z) => {
    let c = base.clone().multiplyScalar(0.88 + 0.22 * fbm(x * 4 + s, y * 4, z * 4 + 3));
    if (noise(x * 9 + s, y * 9 + 1, z * 9) > 0.62) c.multiplyScalar(0.6);                       // pits
    if (mossy && y > 0.75 - mossy * 0.25 + fbm(x * 3, y * 3, z * 3 + s) * 0.35) c = C(0x4f6e34).lerp(C(0x7a9450), (fbm(x * 8, y * 8, z * 8) + 1) / 2).multiplyScalar(0.85 + 0.3 * noise(x * 14, y * 14, z * 14));
    return c; });
}
function urchin(L, p, r, col, spine) {
  part(L, sph(20), C(col), p, [r, r * 0.8, r]);
  for (let i = 0; i < 46; i++) { const u = R() * 2 - 1, a = R() * 6.283, d = new THREE.Vector3(Math.sqrt(1 - u * u) * Math.cos(a), Math.abs(u) * 0.9 + 0.1, Math.sqrt(1 - u * u) * Math.sin(a)).normalize();
    const len = r * (1.4 + R() * 0.8); const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d);
    const m = new THREE.Matrix4().compose(new THREE.Vector3(...p).addScaledVector(d, r * 0.8 + len / 2), q, new THREE.Vector3(1, 1, 1));
    partM(L, new THREE.ConeGeometry(r * 0.09, len, 6), C(spine), m); }
}
function tubeCoral(L, p, col, n = 5) {
  for (let i = 0; i < n; i++) { const a = R() * 6.28, d = R() * 3.2, h = 6 + R() * 8, x = p[0] + Math.cos(a) * d, z = p[2] + Math.sin(a) * d, lean = (R() - 0.5) * 3;
    tube(L, [[x, p[1], z], [x + lean * 0.5, p[1] + h * 0.6, z], [x + lean, p[1] + h, z]], 1.5, 1.7, C(col), { caps: false, rad: 10 });
    part(L, new THREE.TorusGeometry(1.5, 0.45, 8, 16), C(col).multiplyScalar(1.25), [x + lean, p[1] + h, z], 1, [Math.PI / 2, 0, 0]);
    part(L, new THREE.CircleGeometry(1.3, 12), C(0x2a1410), [x + lean, p[1] + h - 0.3, z], 1, [-Math.PI / 2, 0, 0]); }
}
function anemone(L, p, col, tip) {
  tube(L, [[p[0], p[1], p[2]], [p[0], p[1] + 3, p[2]], [p[0], p[1] + 5, p[2]]], 3.2, 2.6, C(col).multiplyScalar(0.7), { caps: false });
  part(L, new THREE.CircleGeometry(2.6, 16), C(col).multiplyScalar(0.5), [p[0], p[1] + 5, p[2]], 1, [-Math.PI / 2, 0, 0]);
  for (let i = 0; i < 22; i++) { const a = i / 22 * 6.283, r0 = 1.4 + (i % 2) * 0.9, ln = 4 + R() * 3, dx = Math.cos(a), dz = Math.sin(a);
    tube(L, [[p[0] + dx * r0, p[1] + 5, p[2] + dz * r0], [p[0] + dx * (r0 + ln * 0.4), p[1] + 5 + ln * 0.7, p[2] + dz * (r0 + ln * 0.4)], [p[0] + dx * (r0 + ln * 0.9), p[1] + 5 + ln * 0.8, p[2] + dz * (r0 + ln * 0.9)]], 0.55, 0.3, C(col), { capColor: C(tip), seg: 10, rad: 6 }); }
}
function starfish(L, p, r, col, yaw) {
  part(L, sph(16), C(col), p, [r * 0.35, r * 0.15, r * 0.35]);
  for (let k = 0; k < 5; k++) { const a = yaw + k / 5 * 6.283, dx = Math.cos(a), dz = Math.sin(a);
    tube(L, [[p[0], p[1], p[2]], [p[0] + dx * r * 0.5, p[1] + 0.3, p[2] + dz * r * 0.5], [p[0] + dx * r, p[1] - 0.2, p[2] + dz * r]], r * 0.2, r * 0.06, C(col), { seg: 12, rad: 8 });
    for (let j = 1; j < 4; j++) part(L, sph(6), C(col).multiplyScalar(1.3), [p[0] + dx * r * j * 0.24, p[1] + r * 0.14, p[2] + dz * r * j * 0.24], r * 0.05); }
}
function spiralShell(L, p, r, yaw, col) {
  for (let k = 0; k < 7; k++) { const t = k / 6, rr = r * (1 - t * 0.75);
    part(L, sph(14), C(col).multiplyScalar(k % 2 ? 0.8 : 1.05), [p[0] + Math.cos(yaw) * t * r * 0.3, p[1] + rr * 0.5 + t * r * 1.1, p[2] + Math.sin(yaw) * t * r * 0.3], [rr, rr * 0.55, rr], [0.3, yaw + k, 0]); }
}
function barnacles(L, pts) {
  for (const p of pts) { const s = 0.9 + R() * 0.9;
    part(L, new THREE.CylinderGeometry(s * 0.5, s, s * 1.1, 8), C(0xd8d0c0), p, 1, [(R() - 0.5) * 0.6, 0, (R() - 0.5) * 0.6]);
    part(L, new THREE.CircleGeometry(s * 0.42, 8), C(0x3a3028), [p[0], p[1] + s * 0.56, p[2]], 1, [-Math.PI / 2, 0, 0]); }
}
function seagrass(L, p, h, col, bend) {
  const pts = [[p[0], p[1], p[2]], [p[0] + bend * 0.3, p[1] + h * 0.5, p[2] + bend * 0.2], [p[0] + bend, p[1] + h, p[2] + bend * 0.5]];
  tube(L, pts, 1.1, 0.25, C(col), { seg: 14, rad: 4, rfn: (t, a) => 0.35 + 0.65 * Math.abs(Math.cos(a)) });
}

// ---------------- base (pivot 0) ----------------
function buildBase() {
  const L = []; seed = 11;
  // sand: rippled, speckled, with a ragged rim
  const sandG = displace(new THREE.CylinderGeometry(40, 42, 4, 96, 4), (x, y, z) => (y > 1.5 ? Math.sin(x * 0.45 + Math.sin(z * 0.2) * 2) * 0.35 : 0) + fbm(x * 0.15, 0, z * 0.15) * 0.8);
  part(L, sandG, null, [0, 2, 0], 1, [0, 0, 0], (v, x, y, z) => { let c = C(0xe0cfa8).multiplyScalar(0.9 + 0.15 * fbm(x * 0.3, y, z * 0.3)); if (hash(Math.round(x * 3), Math.round(z * 3), 1) > 0.93) c = C(0x8c7a60); return c; });
  const greys = [0xa59a92, 0x8f8780, 0xb7ada2, 0x9a8f86];
  for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2 + R() * 0.35, r = 30 + R() * 6, s = 7 + R() * 5;
    stone(L, [Math.cos(a) * r, 3 + s * 0.35, Math.sin(a) * r], [s * 1.3, s * 0.75, s * 1.05], [0, R() * 3, 0], greys[i % 4], i * 3.1, i % 3 === 0 ? 0.6 : 0); }
  // pedestal stones to about z 44
  stone(L, [0, 11, 0], [24, 13, 22], [0, 0.4, 0], 0x9d938a, 1.7, 0.3);
  stone(L, [-9, 9, 13], [12, 9, 11], [0, 1.1, 0], 0x8f8780, 4.2);
  stone(L, [11, 8, -12], [13, 8, 11], [0, 2.1, 0], 0xa9a097, 7.7, 0.5);
  stone(L, [1, 27, -1], [16, 10, 15], [0, 0.9, 0], 0x8a7d6c, 9.3, 0.4);
  stone(L, [0, 36, 0], [12, 8, 11], [0, 0.2, 0], 0x7c705f, 2.9, 1.0);
  // mangrove prop roots: bark ridges, knees, and oysters and barnacles clinging to them
  const bark = (v, x, y, z, g) => C(0x6e4a30).multiplyScalar(0.75 + 0.35 * (0.5 + 0.5 * Math.sin(Math.atan2(z, x) * 0 + (x + z) * 1.3 + y * 0.4 + fbm(x * 0.3, y * 0.3, z * 0.3) * 4)));
  const ridges = (t, a) => 1 + 0.12 * Math.sin(a * 7 + t * 5) + 0.06 * Math.sin(t * 40);
  for (const [a, h, r1, k] of [[0.6, 37, 34, 1.0], [2.2, 33, 37, 0.8], [3.6, 36, 31, 1.1], [5.0, 30, 36, 0.9]]) { const ca = Math.cos(a), sa = Math.sin(a), wob = (R() - 0.5) * 6;
    const c = tube(L, [[ca * 8, 30, sa * 8], [ca * 17 + wob * sa, h, sa * 17 - wob * ca], [ca * 26, h - 8 * k, sa * 26], [ca * r1, 12, sa * r1 + wob * 0.3], [ca * (r1 + 2), 2, sa * (r1 + 2)]], 3.8, 2.2, null, { colorFn: bark, rfn: ridges, rad: 14, seg: 48, capColor: C(0x5e3e28) });
    stone(L, [ca * (r1 + 2), 2.5, sa * (r1 + 2)], [5, 2.4, 5], [0, a, 0], 0x5e3e28, a);
    // little side root
    const p0 = c.getPointAt(0.55); tube(L, [p0.toArray(), [p0.x + sa * 5, p0.y - 6, p0.z - ca * 5], [p0.x + sa * 7, 2, p0.z - ca * 7]], 1.6, 1.1, null, { colorFn: bark, seg: 16 });
    // barnacles and an oyster near the waterline
    const bs = []; for (let j = 0; j < 4; j++) { const q = c.getPointAt(0.68 + j * 0.06); bs.push([q.x + (R() - 0.5) * 2, q.y + 2.4, q.z + (R() - 0.5) * 2]); } barnacles(L, bs);
    const o = c.getPointAt(0.5); part(L, displace(sph(16), (x, y, z) => Math.sin(Math.atan2(z, x) * 9) * 0.06), C(0xb8b0a0), [o.x, o.y + 2.8, o.z], [3.2, 1.2, 2.4], [0.2, a, 0.3]); }
  // life around the foot
  urchin(L, [-20, 6, 24], 3.2, 0x3a1e4a, 0x5a2e6e);
  urchin(L, [26, 5, -20], 2.6, 0x1e1a2a, 0x2e2a40);
  tubeCoral(L, [-27, 3, -18], 0xe0782e, 5);
  tubeCoral(L, [18, 3, 26], 0x9a4ac8, 4);
  anemone(L, [30, 3, 8], 0xe86a8a, 0xffd0e0);
  starfish(L, [-30, 4.6, 6], 5.5, 0xe2603a, 0.4);
  spiralShell(L, [8, 3, 33], 3.2, 0.7, 0xf0dcc0);
  spiralShell(L, [-14, 3, -32], 2.6, 2.1, 0xe9b9a0);
  for (let i = 0; i < 14; i++) { const a = R() * 6.28, r = 14 + R() * 22, h = 9 + R() * 10; seagrass(L, [Math.cos(a) * r, 3, Math.sin(a) * r], h, i % 2 ? 0x5f9a48 : 0x78b45a, (R() - 0.5) * 6); }
  for (let i = 0; i < 16; i++) { const a = R() * 6.28, r = 12 + R() * 26; part(L, sph(10), C([0xf2e6d8, 0xe9b9a0, 0x6b6460, 0xd9c6a5][i % 4]), [Math.cos(a) * r, 4, Math.sin(a) * r], [1.4 + R(), 0.9, 1.2 + R()], [0, R() * 3, 0]); }
  return L;
}

const DEFAULT_PAL = { dark: 0x161616, belly: 0xf4f6f2, lower: 0xd8dcd4, flank: 0xd6c46a, back: 0x8d8a4a, sheen: 0xf0d890, socket: 0x8a8250, iris: 0xd2a028,
  fin: 0xe2cc5c, finEdge: 0x3a3418, ray: 0xa48a30, spine: 0xd8c060, tail: 0xd8c25a, pec: 0xeee2a0, pecEdge: 0xc8b25a, pecRay: 0xc0a84a, pelvicEdge: 0x2a2a2a, ring: 0xf0c860, pattern: 'bars' };
// a largescale archerfish: bronze back, brassy flank, big dark spots, ember eye and dusky fins
const DEADEYE_PAL = { dark: 0x120d0a, belly: 0xf2ead8, lower: 0xdccfb0, flank: 0xc89a3c, back: 0x5a4422, sheen: 0xffd27a, socket: 0x6a4a28, iris: 0xe0481c,
  fin: 0xc8862c, finEdge: 0x1a120a, ray: 0x7a4a1a, spine: 0xc07a28, tail: 0xb87428, pec: 0xf0d8a0, pecEdge: 0xc0802c, pecRay: 0xa86a28, pelvicEdge: 0x1a120a, ring: 0xffd070, pattern: 'spots' };
// spot centres: (t from snout 0 to tail 1, height on the body -1 belly to 1 back)
const SPOTS = [[0.22, 0.22], [0.34, 0.45], [0.4, 0.0], [0.5, 0.3], [0.58, -0.12], [0.66, 0.16], [0.78, 0.02]];
// ---------------- the archerfish (pivot 1, turns to aim; +x forward) ----------------
const FISH = { at: [2, 24, 0], tilt: 0.16, len: 54, h: 21, w: 11 };
let PAL = null;
function buildFish(cfg = {}) {
  const L = []; seed = cfg.seed ?? 23; const P = Object.assign({}, DEFAULT_PAL, cfg.pal || {}); const dark = C(P.dark);
  const rot = [0, 0, FISH.tilt];
  const M = new THREE.Matrix4().compose(new THREE.Vector3(...FISH.at), new THREE.Quaternion().setFromEuler(new THREE.Euler(...rot)), new THREE.Vector3(1, 1, 1));
  const at = (x, y, z) => new THREE.Vector3(x, y, z).applyMatrix4(M).toArray();
  const fr = (a, b, c) => [a, b, c + FISH.tilt];
  // body: shaped sphere; scales, gill cover, lateral line and bars are relief and vertex colour
  const shape = g => { const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const front = Math.max(0, x);
    y *= 1 - 0.42 * front * front; z *= 1 - 0.4 * front * front; if (y > 0) y *= 0.88 + 0.12 * (1 - front);
    y += 0.16 * front * front * front;
    if (x > 0.8 && y < 0.02) x += (x - 0.8) * 0.18 * sstep(y, 0.02, -0.12);   // the lower jaw just reaches past the upper
    const back = Math.max(0, -x); y *= 1 - 0.35 * back * back * back; z *= 1 - 0.3 * back * back;
    p.setXYZ(i, x * FISH.len, y * FISH.h, z * FISH.w);
  }
  g.computeVertexNormals(); return g; };
  const body = shape(sph(180)); const p = body.attributes.position;
  const n = body.attributes.normal; const cols = [];
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i) / FISH.len, y = p.getY(i) / FISH.h, z = p.getZ(i) / FISH.w;
    const ang = Math.atan2(y, Math.abs(z) + 1e-4);   // around the body, -pi/2 belly .. pi/2 back
    let d = 0; let shade = 1;
    // scales: offset rows of rounded plates, on the trunk only
    const trunk = sstep(x, 0.36, 0.24) * sstep(x, -0.92, -0.8);
    const su = (0.5 - x) * 17, sv = ang * 4.6 + (Math.floor(su) % 2) * 0.5;
    const fu = su - Math.floor(su), fv = sv - Math.floor(sv);
    const dome = Math.max(0, 1 - Math.hypot((fu - 0.35) * 1.3, (fv - 0.5) * 1.0) * 1.6);
    d += trunk * dome * 0.55; shade *= 1 - trunk * (1 - sstep(fu, 0.75, 0.95)) * 0 - trunk * sstep(fu, 0.8, 0.98) * 0.22;
    // gill cover: a raised plate with a dark seam behind it
    const gill = Math.hypot((x - 0.62) * 2.2, y * 1.0) ; const seam = Math.abs(gill - 0.55);
    if (x < 0.75) { d += 0.45 * (1 - sstep(gill, 0.48, 0.56)) - 0.35 * (1 - sstep(seam, 0.0, 0.035)); shade *= 1 - 0.4 * (1 - sstep(seam, 0.01, 0.04)); }
    // lateral line
    const ll = Math.abs(ang - (0.45 - x * 0.15)); if (trunk > 0.5 && ll < 0.05 && (fu < 0.4)) shade *= 0.72;
    // mouth groove
    if (x > 0.86 && Math.abs(y - 0.02 - (x - 0.86) * 0.5) < 0.035 && Math.abs(z) > 0.05) { d -= 0.5; shade *= 0.5; }
    p.setXYZ(i, p.getX(i) + n.getX(i) * d, p.getY(i) + n.getY(i) * d, p.getZ(i) + n.getZ(i) * d);
    // colour: pearly belly, silver flank with a gold sheen, olive back, 4 black bars plus spots near the back
    let c = C(P.belly).lerp(C(P.lower), sstep(y, -0.6, 0.0)).lerp(C(P.flank), sstep(y, 0.0, 0.45)).lerp(C(P.back), sstep(y, 0.5, 0.95));
    c.lerp(C(P.sheen), 0.25 * Math.max(0, Math.sin(ang * 3 + x * 4)) * trunk);
    const t = (1 - x) / 2;
    if (P.pattern === 'bars') {
    for (const [bx, lo, w] of [[0.2, -0.35, 0.05], [0.4, -0.1, 0.045], [0.59, 0.05, 0.04], [0.77, 0.18, 0.035]]) {
      const edge = fbm(x * 18, y * 18, z * 3) * 0.012; const dd = Math.abs(t - bx + 0.06 * y + edge);
      const k = (1 - sstep(dd, w * 0.7, w)) * sstep(y, lo - 0.06, lo + 0.06); c.lerp(dark, k * 0.95); }
    if (y > 0.35 && t > 0.15 && t < 0.85 && noise(x * 40, y * 40, z * 5) > 0.55) c.lerp(dark, 0.6);
    } else {
      // big round blotches along the upper flank (a largescale archerfish's spots), with a gold ring round each
      for (const [sx, sy] of SPOTS) { const dd = Math.hypot((t - sx) * 2.3, (y - sy) * 1.0) + fbm(x * 14, y * 14, z * 2) * 0.02;
        c.lerp(C(P.ring), (1 - sstep(dd, 0.14, 0.18)) * sstep(dd, 0.09, 0.12) * 0.7 * trunk); c.lerp(dark, (1 - sstep(dd, 0.085, 0.115)) * 0.95); }
      if (y > 0.55 && noise(x * 30, y * 30, z * 5) > 0.6) c.lerp(dark, 0.35);
    }
    c.multiplyScalar(shade * (0.95 + 0.08 * dome * trunk));
    cols.push(c);
  }
  body.computeVertexNormals();
  part(L, body, null, FISH.at, 1, rot, v => cols[v]);
  // eyes: gold iris ring, deep pupil, a socket rim and two catch lights
  for (const s of [-1, 1]) {
    const e = (dx, dy, dz) => at(36 + dx, 4 + dy, s * (6.0 + dz));
    const q = fr(0, s * -0.25, 0);
    part(L, new THREE.TorusGeometry(5.2, 0.9, 10, 32), C(P.socket), e(0, 0, 0.2), 1, [0, s > 0 ? -0.25 : 0.25, FISH.tilt]);
    part(L, sph(28), C(0xf4e6b0), e(0, 0, 0), [5.0, 5.0, 3.0], q);
    part(L, sph(24), C(P.iris), e(0.6, 0.2, 1.4), [3.6, 3.6, 2.0], q);
    part(L, sph(20), C(0x050505), e(0.9, 0.3, 2.2), [2.4, 2.4, 1.6], q);
    part(L, sph(10), C(0xffffff), e(0.2, 1.6, 3.4), 0.75); L[L.length - 1].glow = true;   // catch lights glow, so the eye reads in dark water
    part(L, sph(8), C(0xffffff), e(1.9, -0.6, 3.3), 0.4); L[L.length - 1].glow = true;
  }
  // the lower jaw juts out past the snout: an archerfish's spout
  // nostrils
  for (const s of [-1, 1]) part(L, sph(8), C(0x2a2a2a), at(45, 6.5, s * 3.5), 0.6);
  // fins with rays: dorsal and anal set far back, forked tail, pectorals and pelvics
  const yel = C(P.fin), edgeDk = C(P.finEdge), ray = C(P.ray);
  fin(L, [0, 0], [[0, 0], [5, 9], [10, 15], [20, 13], [27, 2], [13, -2]], yel, edgeDk, ray, at(-24, 16, 0), fr(0, Math.PI, -0.08), 1.4, 8);
  for (let k = 0; k < 4; k++) part(L, new THREE.ConeGeometry(0.7, 6, 6), C(P.spine), at(-22 + k * 4, 19 + k * 0.5, 0), 1, fr(0, 0, 0.35 - k * 0.05));   // stout spines leading the dorsal
  fin(L, [0, 0], [[0, 0], [5, -9], [10, -14], [21, -12], [26, -1], [12, 2]], yel, edgeDk, ray, at(-22, -15, 0), fr(0, Math.PI, 0.06), 1.4, 8);
  // the tail and the pectoral fins are their own parts (pivots Tail and Tentacle), so the game can wag and paddle them
  const T = [], F = [[], []];
  fin(T, [0, 0], [[0, 0], [12, 10], [21, 19], [18, 5], [17, 0], [18, -5], [22, -18], [12, -9]], C(P.tail), edgeDk, ray, at(-50, 0, 0), fr(0, Math.PI, 0), 1.6, 11);
  for (const s of [-1, 1]) {
    fin(F[s > 0 ? 1 : 0], [0, 0], [[0, 0], [7, 5], [13, 4], [12, -4], [6, -4]], C(P.pec), C(P.pecEdge), C(P.pecRay), at(22, -6, s * 9.5), fr(0, s > 0 ? Math.PI + 0.5 : Math.PI - 0.5, 0.4), 1.0, 6);
    fin(L, [0, 0], [[0, 0], [4, -6], [9, -8], [9, -3]], C(P.pec), C(P.pelvicEdge), C(P.pecRay), at(14, -17, s * 4.5), fr(0, s > 0 ? Math.PI + 0.3 : Math.PI - 0.3, -0.2), 0.9, 5);
  }
  // place the whole fish: scale and turn about its own centre, then move it
  const c0 = new THREE.Vector3(...FISH.at);
  const X = new THREE.Matrix4().makeTranslation(...(cfg.offset || [0, 0, 0])).multiply(new THREE.Matrix4().makeTranslation(c0.x, c0.y, c0.z))
    .multiply(new THREE.Matrix4().makeRotationY(cfg.yaw || 0)).multiply(new THREE.Matrix4().makeScale(cfg.scale || 1, cfg.scale || 1, cfg.scale || 1)).multiply(new THREE.Matrix4().makeTranslation(-c0.x, -c0.y, -c0.z));
  // wet sheen: a thin see-through skin just over the body
  const S = []; part(S, shape(sph(72)), C(0xffffff), FISH.at, 1.03, rot);
  S[0].m = new THREE.Matrix4().makeTranslation(...FISH.at).multiply(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...rot))).multiply(new THREE.Matrix4().makeScale(1.025, 1.04, 1.06));
  for (const it of [...L, ...T, ...F[0], ...F[1], ...S]) it.m = X.clone().multiply(it.m);
  const pt = v => new THREE.Vector3(...v).applyMatrix4(X);
  return { L, T, F, S, tailAt: pt(at(-47, 0, 0)), finAt: [pt(at(22, -6, -9.5)), pt(at(22, -6, 9.5))], mouth: pt(at(58, 2.5, 0)).toArray() };
}

// ---------------- the shot: a jet of water (pivot 0, +x forward) ----------------
// solid: the water itself; see-through (solid 0): a glassy skin, a glowing core and swirls of light, like the RC/Glass looks the other models use
function buildShot() {
  seed = 5;
  const L = [], lk = [];
  const looks = [{ c: [1, 1, 1], a: 1, M: 0, F: 0, vc: 1 }, { c: [0.5, 0.82, 1.0], a: 1, M: 0, F: 1, vc: 0 }];   // F 1: the head turns gold on crits
  const add = (look, ...args) => { part(L, ...args); lk.push(look); };
  const water = (v, x, y, z) => C(0x2f86c8).lerp(C(0x9fdcff), sstep(y, -0.7, 0.4)).lerp(C(0xffffff), sstep(y, 0.55, 0.95) * 0.8);
  // the head: a smooth, slightly flattened teardrop with a rippled tail
  add(1, displace(sph(56), (x, y, z) => (x < 0 ? x * 0.2 : 0) + (x < -0.2 ? Math.sin(Math.atan2(z, y) * 6 + x * 8) * 0.04 : 0)), C(0xffffff), [31, 0, 0], [14, 6.6, 6.6]);
  // the stream behind it: a twisting, tapering rope of water
  const path = []; for (let i = 0; i <= 30; i++) { const t = i / 30; path.push([20 - 50 * t, Math.sin(t * 9) * 1.2 * t, Math.cos(t * 7) * 1.2 * t]); }
  { const { g } = tubeGeo(path, 5.0, 1.4, 90, 18, (t, a) => 1 + 0.18 * Math.sin(a * 3 + t * 30)); add(0, g, null, [0, 0, 0], 1, [0, 0, 0], (v, x, y, z) => water(v, 0, y / 4, 0)); }
  // drops peeling off the stream and the head
  for (let i = 0; i < 16; i++) { const t = R(), x = 24 - 62 * t, a = R() * 6.283, r0 = 5.5 - 3.5 * t + 1.5 + R() * 2.5, s = 0.9 + (1 - t) * 1.4 * R();
    add(0, sph(12), null, [x, Math.cos(a) * r0, Math.sin(a) * r0], [s * 1.25, s, s], [0, 0, 0], (v, px, py) => C(0x7cc4f0).lerp(C(0xf4fbff), sstep(py, -0.6, 0.8))); }
  // bubbles trailing
  for (let i = 0; i < 10; i++) add(0, sph(10), C(0xf0fbff), [-12 - R() * 40, (R() - 0.5) * 11, (R() - 0.5) * 11], 0.45 + R() * 0.8);
  const solidMesh = raw(0, L, looks, k => lk[k]);

  // see-through layer: glass skin over head and stream, glowing core and twin spirals, a bow-wave ring and sparkles
  const G = [], gk = []; const glass = 0, glow = 1;
  const gl = [{ c: [0.78, 0.93, 1.0], a: 0.35, M: 2, F: 0, vc: 0 }, { c: [0.62, 0.95, 1.0], a: 1, M: 1, F: 0, vc: 0 }];
  const addG = (look, ...args) => { part(G, ...args); gk.push(look); };
  addG(glass, displace(sph(40), (x, y, z) => (x < 0 ? x * 0.15 : 0)), null, [31, 0, 0], [17, 8.8, 8.8]);
  { const { g } = tubeGeo(path, 6.6, 2.2, 60, 14); addG(glass, g, null); }
  { const core = path.slice(0, 22).map(p => [p[0] + 0, p[1] * 0.6, p[2] * 0.6]); core.unshift([38, 0, 0]); const { g } = tubeGeo(core, 1.5, 0.4, 60, 8); addG(glow, g, null); }
  for (const ph of [0, Math.PI]) { const h = []; for (let i = 0; i <= 50; i++) { const t = i / 50, a = ph + t * 6.283 * 2.5, r = 7.5 - 5 * t; h.push([36 - 62 * t, Math.cos(a) * r, Math.sin(a) * r]); }
    const { g } = tubeGeo(h, 0.75, 0.2, 120, 6); addG(glow, g, null); }
  addG(glass, new THREE.TorusGeometry(8.5, 1.4, 10, 40), null, [40, 0, 0], [1, 1, 0.6], [0, Math.PI / 2, 0]);
  for (let i = 0; i < 12; i++) { const a = i / 12 * 6.283; addG(glow, sph(8), null, [41 + R() * 4, Math.cos(a) * (9 + R() * 2), Math.sin(a) * (9 + R() * 2)], 0.6 + R() * 0.5); }
  for (let i = 0; i < 10; i++) addG(glow, sph(8), null, [10 - R() * 40, (R() - 0.5) * 14, (R() - 0.5) * 14], 0.35 + R() * 0.4);
  // non-vertex-colour looks still need a colour per vertex for the packer
  G.forEach(it => { if (!it.color && !it.colorFn) it.color = C(0xffffff); });
  const glassMesh = raw(0, G, gl, k => gk[k], 0);
  return [solidMesh, glassMesh];
}

const GLOW = { c: [1, 1, 1], a: 1, M: 1, F: 0, vc: 0 }, SHEEN = { c: [0.92, 0.97, 1.0], a: 0.16, M: 2, F: 0, vc: 0 };
// parts placed relative to a pivot at p (three.js space)
const rel = (list, p) => { for (const it of list) it.m = new THREE.Matrix4().makeTranslation(-p.x, -p.y, -p.z).multiply(it.m); return list; };
const uev = p => [p.x, p.z, p.y].map(v => +v.toFixed(1));
// one fish as meshes: body (with glowing catch lights) and sheen on Anim (pivot 1), then its tail and two fins on their own pivots
function fishMeshes(f, tailPivot, finPivots) {
  return [raw(1, f.L, [VC[0], GLOW], k => f.L[k].glow ? 1 : 0), raw(1, f.S, [SHEEN], null, 0),
    raw(tailPivot, rel(f.T, f.tailAt), VC), raw(finPivots[0], rel(f.F[0], f.finAt[0]), VC), raw(finPivots[1], rel(f.F[1], f.finAt[1]), VC)];
}
const pivLog = (name, f) => console.log(`${name} Tail ${uev(f.tailAt).join(', ')} | fins ${uev(f.finAt[0]).join(', ')} / ${uev(f.finAt[1]).join(', ')}`);
const base = buildBase(); const fish = buildFish();
const ue = m => [m[0], m[2], m[1]].map(v => +v.toFixed(1));
const which = process.argv[3] || 'all';
if (which === 'all' || which === 'base') {
  fs.writeFileSync(`${out}/Archerfish.json`, JSON.stringify([raw(0, base, VC), ...fishMeshes(fish, 3, [4, 5])]));
  fs.writeFileSync(`${out}/ShotArcherfish.json`, JSON.stringify(buildShot()));
  console.log('Archerfish mouth (Muzzle):', ue(fish.mouth).join(', ')); pivLog('Archerfish', fish);
}
if (which === 'all' || which === 'forms') {
  // Twin Archers (form 1, two jets at two targets): a pair of smaller archerfish side by side, one a little ahead and higher
  const a = buildFish({ seed: 23, scale: 0.78, offset: [3, 5, -15], yaw: 0.1 });
  const b = buildFish({ seed: 29, scale: 0.74, offset: [-5, -2, 15], yaw: -0.1 });
  fs.writeFileSync(`${out}/ArcherfishTwin.json`, JSON.stringify([raw(0, base, VC), ...fishMeshes(a, 4, [6, 7]), ...fishMeshes(b, 5, [8, 9])]));
  console.log('Twin Archers mouths (Muzzle, Muzzle2):', ue(a.mouth).join(', '), '|', ue(b.mouth).join(', ')); pivLog('Twin front', a); pivLog('Twin back', b);
  // Deadeye Archer (form 2, pierces and ignores armour): one bigger largescale archerfish with spots and an ember eye
  const d = buildFish({ seed: 31, scale: 1.14, offset: [-2, 2, 0], pal: DEADEYE_PAL });
  fs.writeFileSync(`${out}/ArcherfishDeadeye.json`, JSON.stringify([raw(0, base, VC), ...fishMeshes(d, 3, [4, 5])]));
  console.log('Deadeye mouth (Muzzle):', ue(d.mouth).join(', ')); pivLog('Deadeye', d);
}
