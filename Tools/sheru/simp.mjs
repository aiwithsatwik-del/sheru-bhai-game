import {MeshoptSimplifier as S} from 'meshoptimizer';import fs from 'fs';await S.ready;
const [,,p,i,o,t]=process.argv;const rd=(f,T)=>{const b=fs.readFileSync(f);return new T(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))};
const P=rd(p,Float32Array),I=rd(i,Uint32Array);const [r,e]=S.simplify(I,P,3,(+t)*3,0.01);
const [rm,u]=S.compactMesh(r);const Q=new Float32Array(u*3);for(let k=0;k<rm.length;k++)if(rm[k]!==0xffffffff)Q.set(P.subarray(k*3,k*3+3),rm[k]*3);
fs.writeFileSync(o+'_p.bin',Q);fs.writeFileSync(o+'_i.bin',new Uint32Array(r));console.log('tris',r.length/3,'verts',u,'err',e)
