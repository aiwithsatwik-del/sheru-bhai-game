// Makes the medium and far version of a finished character, keeping its UVs, so all three share one texture.
//   node Tools/lods.mjs IN.glb OUT_DIR MEDIUM_TRIANGLES FAR_TRIANGLES     -> OUT_DIR/lod1.glb, lod2.glb
// Set FACE=height,depth to keep the face of the medium version as fine as the close one, so that it can talk:
// everything higher than height and further forward than depth (metres) stays.
// Only triangles are removed. The vertices that stay are the original ones, so skin weights can be copied exactly.
// Needs: npm install @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { weld, prune, compactPrimitive } from '@gltf-transform/functions';
import { MeshoptSimplifier as S } from 'meshoptimizer';
import path from 'path';
import { mkdirSync } from 'fs';

const [input, out, ...targets] = process.argv.slice(2);
await S.ready;
mkdirSync(out, { recursive: true });
const face = process.env.FACE?.split(',').map(Number);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
for (const [level, target] of targets.entries()) {
  const doc = await io.read(input);
  await doc.transform(weld());
  const prims = doc.getRoot().listMeshes().flatMap(m => m.listPrimitives());
  const total = prims.reduce((n, p) => n + p.getIndices().getCount() / 3, 0);
  let sum = 0;
  for (const p of prims) {
    const pos = p.getAttribute('POSITION'), uv = p.getAttribute('TEXCOORD_0'), nor = p.getAttribute('NORMAL'), n = pos.getCount();
    const P = new Float32Array(n * 3), A = new Float32Array(n * 5), I = new Uint32Array(p.getIndices().getArray());
    for (let i = 0; i < n; i++) { P.set(pos.getElement(i, []), i * 3); A.set(uv.getElement(i, []), i * 5); A.set(nor.getElement(i, []), i * 5 + 2); }
    const lock = face && level === 0 ? new Uint8Array(n).map((_, i) => +(P[i * 3 + 1] > face[0] && P[i * 3 + 2] > face[1])) : null;
    const want = Math.max(8, Math.round(I.length / 3 * target / total));
    const [r, error] = S.simplifyWithAttributes(I, P, 3, A, 5, [2, 2, .1, .1, .1], lock, want * 3, 1, []);
    p.setIndices(doc.createAccessor().setType('SCALAR').setArray(r).setBuffer(doc.getRoot().listBuffers()[0]));
    compactPrimitive(p);
    sum += r.length / 3;
    console.log(`lod${level + 1}`, I.length / 3, '->', r.length / 3, 'error', error.toFixed(4));
  }
  await doc.transform(prune({ keepAttributes: true }));       // or it drops the UVs, because the file has no pictures yet
  await io.write(path.join(out, `lod${level + 1}.glb`), doc);
  console.log(`lod${level + 1} total`, sum);
}
