import {MeshoptSimplifier as S} from 'meshoptimizer';import fs from 'fs';await S.ready;
const rd=(f,T)=>{const b=fs.readFileSync(f);return new T(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))};
const P=rd('sp.bin',Float32Array),U=rd('su.bin',Float32Array),I=rd('si.bin',Uint32Array);
const [r,e]=S.simplifyWithAttributes(I,P,3,U,2,[2,2],null,+process.argv[2]*3,1.0,[]);fs.writeFileSync('so.bin',new Uint32Array(r));console.log(r.length/3,e)
