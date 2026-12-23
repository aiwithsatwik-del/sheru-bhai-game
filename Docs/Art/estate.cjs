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
const specs={stone:[.61,0,.49],marble:[.186,0,.11],gold:[.185,1,.046],wood:[.34,0,.32],black_metal:[.28,.78,.13],hedge:[.82,0,.96],glass:[.13,0,.012]}
const fibres=noise(280,12),flake=noise(114,80)
async function build(name){
 const dir='Art/Textures'
 fs.mkdirSync(dir,{recursive:true})
 let [rough,metal,strength]=specs[name],height=new Float32Array(size)
 let maps={basecolor:Buffer.alloc(3*size),normal:Buffer.alloc(3*size),roughness:Buffer.alloc(size),metallic:Buffer.alloc(size),ao:Buffer.alloc(size)}
 const rgb=maps.basecolor,cap=a=>Math.min(255,Math.max(0,Math.round(a)))
 for(let j=0,i=0;j<N;j++)for(let k=0;k<N;k++,i++){
  let x=k/N,y=j/N,lo=fb(x,y),mid=fb(x,y,3),grain=rand()-.5,hi=ns[8](x,y),h=0,a=0,r=rough,m=metal,b=[0,0,0]
  switch(name){
   case 'stone':{
    let line=fb(x+.058*mid,y+.36*lo,2),pore=clamp((hi+.43*mid-.69)*3.8)
    a=lo*24+mid*22+line*15+grain*9-24*pore+6*Math.cos(tau*(x+3*y+lo*.86+mid*.16))
    b=[226+a,203+a*1.08,173+a*1.16];h=.46*mid+.22*hi-.44*pore+.12*grain;r+=.11*mid+.18*pore
    let row=Math.floor(y*6),u=x*3+.5*(row%2),v=y*6
    let d=Math.min(Math.abs((u-Math.round(u))*N/3),Math.abs((v-Math.round(v))*N/6))
    let nick=clamp(.5+mid+hi*.4+grain*.23),groove=1-smooth(clamp((d-1-nick*.9)/(1.85+nick*3.1)))
    let wear=(1-smooth(clamp(d/9)))*nick*(1-groove),tone=6*Math.cos(tau*(Math.floor(u)/3+row/6))
    b=b.map((a,c)=>lerp(a+tone+wear*37,[152,131,111][c]+hi*7,groove))
    h=h*.47-1.34*groove-.34*wear;r+=.22*groove+.12*wear
    break
   }
   case 'marble':{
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
   case 'gold':{
    let brush=nm(x,y)*.7+scratch(x,y)*.3
    a=brush*6+grain*3+lo*5;b=[252+a*.4,198+a,91+a];r+=brush*.052+.026*grain;h=brush*.48+.11*grain
    break
   }
   case 'wood':{
    let u=x+.026*lo+.009*mid+.004*Math.sin(tau*y)
    let ring=Math.sin(tau*(u*42+.33*fb(x,y,2))),strand=fibres(u,y)
    let grainline=clamp((ring-.63)*3)
    a=lo*31+mid*16+ring*8+strand*18-grainline*22+grain*7
    // Carved rosewood rosettes, a fine relief detail in the door grain.
    let dx=(x*2%1)-.5,dy=(y*2%1)-.5,d=Math.hypot(dx,dy),th=Math.atan2(dy,dx)
    let arc=Math.abs(d-(.231+.079*Math.cos(8*th))),band=Math.abs(d-.369)
    let carve=clamp(1-Math.min(arc,band,Math.abs(d-.095))/.019)
    let raised=clamp((.22+.064*Math.cos(8*th)-d)*12)
    a+=5*raised-13*carve
    b=[94+a,39+a*.63,18+a*.38];h=.13*strand+.057*ring-.17*grainline-.58*carve+.3*raised
    r+=.07*strand+.04*grainline+.064*carve;break
   }
   case 'glass':{
    let haze=fb(x+.01*mid,y)*4+5*Math.cos(tau*y)
    b=[20+haze,39+haze,58+haze];h=0;r+=.02*mid+.008*grain;break
   }
   case 'black_metal':{
    let brush=nm(x,y)*.72+scratch(x,y)*.28
    let scuff=clamp((scratch(x,y)+.6*mid-.93)*5)
    a=22+lo*7+brush*5+grain*4+scuff*48;b=[a,a+2,a+7];r+=.061*brush+.05*mid+.09*scuff;m+=.2*scuff;h=hi*.11-.25*scuff;break
   }
   case 'hedge':{
    a=mid*24+lo*28+grain*18;b=[22+a*.58,52+a,19+a*.32];h=.33*mid;break
   }
  }
  if(name==='gold'||name==='black_metal'){
    let border=Math.abs(fb(x+.13*mid,y)-.18)*245,wear=clamp((4+2*mid-border)/3)*clamp(.4+.72*flake(x,y)+.4*hi)
    b=b.map((v,c)=>lerp(v,[191,177,149][c],wear*.71));h-=.51*wear;r+=wear*.2
  }
  for(let c=0;c<3;c++)rgb[3*i+c]=cap(b[c])
  height[i]=h;maps.metallic[i]=cap((name==="marble"?0:m)*255);maps.roughness[i]=cap(r*255)
 }
 if(name==='hedge')for(let i=0;i<25600;i++){
  let x=rand()*N,y=rand()*N,ang=rand()*tau,dx=Math.cos(ang),dy=Math.sin(ang),l=6+rand()*12,w=l*(.31+rand()*.23)
  let q=rand(),v=32*ns[2](x/N,y/N),b=[29+48*q+v*.57,66+65*q+v,17+22*q+v*.29]
  for(let j=-l;j<l;j+=.63){
   let t=j/l,ww=w*(1-t*t)
   for(let e=-ww;e<=ww;e+=.6){
    let k=wrap(Math.round(x+j*dx-e*dy),Math.round(y+j*dy+e*dx)),vein=+ (Math.abs(e)<.54),rib=Math.cos(2.6*(j-.8*Math.abs(e)))
    height[k]=.28+.3*q+.14*(1-t*t)-.18*Math.abs(e)/w+.045*vein+.023*rib
    for(let c=0;c<3;c++)rgb[3*k+c]=cap(b[c]+vein*17+rib*3+7*t)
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
  if(['stone_roughness','marble_metallic','marble_roughness','wood_normal','wood_basecolor','wood_roughness','wood_ao'].includes(name+'_'+key)||!fs.existsSync(dir+'/tex_'+name+'_'+key+'.png'))await im.png().toFile(dir+'/tex_'+name+'_'+key+'.png')
  let edge=0,avg=0
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){
   let v=data[wrap(x,y)*channels],a=Math.abs(v-data[wrap(x-1,y)*channels]),b=Math.abs(v-data[wrap(x,y-1)*channels])
   if(!x)edge+=a;if(!y)edge+=b;avg+=a+b
  }
  if(avg>size*.06)ratio=Math.max(ratio,edge*N/avg)
 }
 console.log(name,'peak edge to interior ratio',ratio.toFixed(2))
}
;(async()=>{for(const k in specs)await build(k)})()
