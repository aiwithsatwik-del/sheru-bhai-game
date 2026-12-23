// Deterministic periodic materials. No environment lighting in color maps.
const sharp=require('sharp'),fs=require('fs')
const N=1024,size=N*N,wrap=(x,y)=>(x&1023)+((y&1023)<<10),tau=Math.PI*2
let seed=26841
function rand(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296}
const smooth=t=>t*t*(3-2*t),lerp=(a,b,t)=>a+(b-a)*t,clamp=x=>Math.max(0,Math.min(1,x))
function noise(nx,ny=nx){
 const v=Float32Array.from({length:nx*ny},()=>rand()*2-1)
 function cell(i,j){return v[((j%ny+ny)%ny)*nx+(i%nx+nx)%nx]}
 return (x,y)=>{
  const a=Math.floor(x*=nx),b=Math.floor(y*=ny),u=smooth(x-a),w=smooth(y-b)
  return lerp(lerp(cell(a,b),cell(a+1,b),u),lerp(cell(a,b+1),cell(a+1,b+1),u),w)
 }
}
const ns=[3,6,12,24,48,96,192,384,768].map(n=>noise(n)),nm=noise(9,512),scratch=noise(42,1024)
function fb(x,y,k=0){return ns[k](x,y)*.51+ns[k+1](x,y)*.26+ns[k+2](x,y)*.133+ns[k+3](x,y)*.067+ns[k+4](x,y)*.03}
const specs={cream_stone:[.48,0,.42],black_marble_gold:[.24,0,.11],polished_gold:[.19,1,.036],road:[.81,0,.81],grass:[.86,0,.85],sand:[.84,0,.41]}
async function build(name){
 const dir='Art/Textures/'+name
 fs.mkdirSync(dir,{recursive:true})
 let [rough,metal,strength]=specs[name],height=new Float32Array(size)
 let maps={basecolor:Buffer.alloc(3*size),normal:Buffer.alloc(3*size),roughness:Buffer.alloc(size),metallic:Buffer.alloc(size),ao:Buffer.alloc(size)}
 const rgb=maps.basecolor,cap=a=>Math.min(255,Math.max(0,Math.round(a)))
 for(let j=0,i=0;j<N;j++)for(let k=0;k<N;k++,i++){
  let x=k/N,y=j/N,lo=fb(x,y),mid=fb(x,y,3),grain=rand()-.5,hi=ns[8](x,y),h=0,a=0,r=rough,m=metal,b=[0,0,0]
  switch(name){
   case 'cream_stone':{
    let line=fb(x+.058*mid,y+.36*lo,2),pore=clamp((hi+.43*mid-.69)*3.8)
    a=lo*24+mid*22+line*15+grain*9-24*pore+6*Math.cos(tau*(x+3*y+lo*.86+mid*.16))
    b=[226+a,203+a*1.08,173+a*1.16];h=.46*mid+.22*hi-.44*pore+.12*grain;r+=.11*mid+.18*pore
    break
   }
   case 'black_marble_gold':{
    let u=x+.22*lo+.046*mid+.005*hi,v=y+.21*fb(y+.2,x+.1)+.036*mid
    let fault=Math.abs(fb(u,v)-.063+.018*mid)
    let cross=Math.abs(fb(v+.4,u+.3,1)-.01)
    let foil=clamp((.014-fault)*105)*clamp(.92+.89*mid+.65*lo)+clamp((.008-cross)*163)*clamp(1-fault*6)*.87
    m=clamp(foil);let smoke=fb(u,v,2)
    a=18+13*smoke+14*lo+6*mid+grain*5+21*Math.exp(-fault*32)+17*Math.exp(-cross*42)
    b=[lerp(a,232+27*mid,m),lerp(a+2,165+46*mid,m),lerp(a+7,66+46*mid,m)]
    h=.06*mid+.07*hi-.11*m;r+=.038*mid-.059*m
    break
   }
   case 'polished_gold':{
    let brush=nm(x,y)*.7+scratch(x,y)*.3
    a=brush*6+grain*3+lo*5;b=[252+a*.4,198+a,91+a];r+=brush*.052+.026*grain;h=brush*.48+.11*grain
    break
   }
   case 'road':{
    let aggregate=ns[6](x,y)+.38*hi
    let chip=clamp((aggregate-.56)*2.1),pit=clamp((-aggregate-.52)*2)
    a=68+lo*20+mid*13+grain*34+hi*18+chip*37-pit*22
    b=[a,a+1,a+4];h=mid*.28+grain*.3+hi*.28+chip*.21-pit*.42;r+=.13*pit-.13*chip+.065*grain;break
   }
   case 'grass':{
    a=mid*24+lo*31+grain*24+hi*12
    b=[53+a*.78,98+a,29+a*.41];h=.53*mid+.31*grain;r+=.095*mid;break
   }
   case 'sand':{
    let ridge=Math.cos(tau*(y*12+lo*1.12+mid*.046)),shell=clamp((hi-.82)*7)
    a=lo*17+mid*12+grain*39+hi*11+shell*18+ridge*3
    b=[215+a,177+a,124+a*1.04];h=.45*ridge+.21*mid+.52*grain+.19*hi+shell*.34;r+=.06*grain+.046*mid
   }
  }
  for(let c=0;c<3;c++)rgb[3*i+c]=cap(b[c])
  height[i]=h;maps.metallic[i]=cap(m*255);maps.roughness[i]=cap(r*255)
 }
 if(name==='grass')for(let i=0;i<122000;i++){
  let x=rand()*N,y=rand()*N,angle=rand()*5+ns[1](x/N,y/N)*2,l=4+rand()*15,w=rand()*1.25+.48
  let dx=Math.cos(angle),dy=Math.sin(angle),q=rand(),tint=ns[2](x/N,y/N)*18,base=[32+74*q+tint,74+78*q+tint,19+28*q],h=rand()*.48
  for(let j=0;j<l;j+=.7){
   let t=j/l,s=w*(1-t*.84),curve=l*.17*t*t
   for(let e=-s;e<=s;e+=.64){
    let p=wrap(Math.round(x+j*dx-(e+curve)*dy),Math.round(y+j*dy+(e+curve)*dx))
    height[p]=h+.12*t+.075*(1-Math.abs(e)/s)
    for(let c=0;c<3;c++)rgb[3*p+c]=cap(base[c]+(t-.5)*12)
   }
  }
 }
 for(let y=0,i=0;y<N;y++)for(let x=0;x<N;x++,i++){
  let dx=(height[wrap(x-1,y)]-height[wrap(x+1,y)])*strength,dy=(height[wrap(x,y+1)]-height[wrap(x,y-1)])*strength
  let t=127.5/Math.hypot(dx,dy,1)
  maps.normal[3*i]=cap(127.5+dx*t);maps.normal[3*i+1]=cap(127.5+dy*t);maps.normal[3*i+2]=cap(127.5+t)
  let occ=0
  for(let k of [1,3,8])occ+=Math.max(0,(height[wrap(x-k,y)]+height[wrap(x+k,y)]+height[wrap(x,y-k)]+height[wrap(x,y+k)])*.25-height[i])
  maps.ao[i]=cap(255-43*strength*occ)
 }
 let ratio=0
 for(let [key,data] of Object.entries(maps)){
  let channels=data.length/size,im=sharp(data,{raw:{width:N,height:N,channels}})
  if(channels===1)im=im.toColourspace('b-w')
  await im.png().toFile(dir+'/tex_'+name+'_'+key+'.png')
  let edge=0,avg=0
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){
   let v=data[wrap(x,y)*channels],a=Math.abs(v-data[wrap(x-1,y)*channels]),b=Math.abs(v-data[wrap(x,y-1)*channels])
   if(!x)edge+=a;if(!y)edge+=b;avg+=a+b
  }
  if(avg)ratio=Math.max(ratio,edge*N/avg)
 }
 console.log(name,'peak edge to interior ratio',ratio.toFixed(2))
}
;(async()=>{for(const k in specs)await build(k)})()
