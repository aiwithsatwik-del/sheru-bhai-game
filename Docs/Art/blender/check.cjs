// Independent check of exported glTF triangles and their UV interiors.
const fs=require('fs')
for(const file of process.argv.slice(2)){
 const b=fs.readFileSync(file),len=b.readUInt32LE(12),j=JSON.parse(b.toString('utf8',20,20+len)),offset=28+len
 function read(k,n=1){
  const a=j.accessors[k],v=j.bufferViews[a.bufferView],t=a.componentType,sz=t===5123?2:t===5121?1:4
  const base=offset+(v.byteOffset||0)+(a.byteOffset||0)
  return Array.from({length:a.count},(_,i)=>Array.from({length:n},(_,h)=>{
   const p=base+(v.byteStride||n*sz)*i+h*sz
   return t===5126?b.readFloatLE(p):b.readUIntLE(p,sz)
  }))
 }
 let triangles=[],bad=0
 for(const mesh of j.meshes)for(const p of mesh.primitives){
  const uv=read(p.attributes.TEXCOORD_0,2),ix=read(p.indices).flat()
  if(!('COLOR_0' in p.attributes)||uv.some(v=>v.some(x=>!Number.isFinite(x)||x<-.00001||x>1.00001)))bad++
  for(let k=0;k<ix.length;k+=3){
   let pts=ix.slice(k,k+3).map(i=>uv[i]),xs=pts.map(q=>q[0]),ys=pts.map(q=>q[1])
   triangles.push({pts,x:Math.min(...xs),X:Math.max(...xs),y:Math.min(...ys),Y:Math.max(...ys),mesh:mesh.name})
  }
 }
 function separate(a,b){
  return a.some(([x,y],i)=>{
   let [u,v]=a[(i+1)%3],dist=([p,q])=>(p-x)*(v-y)-(q-y)*(u-x)
   let side=Math.sign(dist(a[(i+2)%3]))
   return b.every(pt=>dist(pt)*side<=1e-12)
  })
 }
 triangles.sort((a,b)=>a.x-b.x)
 let overlaps=0,pairs={}
 for(let i=0;i<triangles.length;i++){
  let a=triangles[i]
  for(let k=i+1;k<triangles.length&&triangles[k].x<a.X;k++){
   let c=triangles[k]
   if(c.Y<=a.y||c.y>=a.Y||separate(a.pts,c.pts)||separate(c.pts,a.pts))continue
   overlaps++;let key=a.mesh+' / '+c.mesh;pairs[key]=(pairs[key]||0)+1
  }
 }
 const r=JSON.parse(fs.readFileSync(file.replace('.glb','.json')))
 console.log(file,triangles.length,'triangles',j.materials.length,'materials',bad,'invalid attributes',overlaps,'UV overlaps',pairs)
 if(overlaps||bad||triangles.length>r.limit||j.materials.length>3||Object.values(r.objects).some(x=>x.degenerate||x.degenerate_uv||x.open_or_inconsistent_edges))process.exitCode=1
}
