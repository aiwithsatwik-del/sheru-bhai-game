// Lighter versions. In: raw floats x y z nx ny nz u v slice u2 v2 per corner (triangle soup), out: the same for each level.
import { MeshoptSimplifier as S } from 'meshoptimizer'; import fs from 'fs';
await S.ready; S.useExperimentalFeatures = true;
const jobs = JSON.parse(fs.readFileSync(process.argv[2]));
for (const j of jobs) {
  const F = 11, b = fs.readFileSync(j.in), a = new Float32Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)), n = a.length / F;
  const map = new Map(), I = new Uint32Array(n); const V = [];
  for (let i = 0; i < n; i++) {
    const r = a.subarray(i * F, i * F + F), k = [Math.round(r[0] * 2000), Math.round(r[1] * 2000), Math.round(r[2] * 2000), Math.round(r[3] * 50), Math.round(r[4] * 50), Math.round(r[5] * 50), Math.round(r[6] * 500), Math.round(r[7] * 500), r[8], Math.round(r[9] * 4000), Math.round(r[10] * 4000)].join();
    let v = map.get(k); if (v === undefined) { v = V.length; map.set(k, v); V.push(r); } I[i] = v;
  }
  const m = V.length, P = new Float32Array(m * 3), A = new Float32Array(m * 8), out = [];
  // one place for corners that lie on each other
  const place = new Map();
  for (let i = 0; i < m; i++) { const r = V[i], k = [0, 1, 2].map(c => Math.round(r[c] * 1000)).join(); if (!place.has(k)) place.set(k, [r[0], r[1], r[2]]); P.set(place.get(k), i * 3);
    A.set([r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10]], i * 8); }
  let idx = I.filter((_, i) => true);
  { const t = []; for (let i = 0; i < idx.length; i += 3) if (idx[i] !== idx[i + 1] && idx[i] !== idx[i + 2] && idx[i + 1] !== idx[i + 2]) t.push(idx[i], idx[i + 1], idx[i + 2]); idx = new Uint32Array(t); }
  for (const L of j.levels) {
    const flags = ['ErrorAbsolute', ...(L.flags || [])], w = [L.nw, L.nw, L.nw, L.uw, L.uw, 100, L.lw || 0, L.lw || 0];
    let [r, e] = !idx.length ? [idx, 0] : S.simplifyWithAttributes(idx, P, 3, A, 8, w, null, Math.min(idx.length, 3 * Math.max(4, L.target)), L.error, flags);
    if (L.prune && r.length) r = S.simplifyPrune(r, P, 3, L.prune);
    const o = new Float32Array(r.length * F);
    let bad = 0;
    for (let t = 0; t < r.length; t += 3) {
      const s = [0, 1, 2].map(c => A[r[t + c] * 8 + 5]); const sl = s[0] === s[1] || s[0] === s[2] ? s[0] : s[1]; if (s[0] !== s[1] || s[1] !== s[2]) bad++;
      for (let c = 0; c < 3; c++) { const v = r[t + c], q = (t + c) * F; o.set(P.subarray(v * 3, v * 3 + 3), q); o.set(A.subarray(v * 8, v * 8 + 8), q + 3); o[q + 8] = sl; }
    }
    fs.writeFileSync(L.out, Buffer.from(o.buffer)); out.push(`${r.length / 3}(e${e.toFixed(3)}${bad ? ' bad' + bad : ''})`);
  }
  console.log(j.name, idx.length / 3, '->', out.join(' '));
}
