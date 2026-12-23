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
const specs={stone:[.683,0,.38],trim:[.61,0,.81],leaf:[.32,0,.42],marble:[.162,0,.08],gold:[.217,1,.036],wood:[.34,0,.32],black_metal:[.28,.78,.13],hedge:[.82,0,.96],glass:[.061,0,.012]}
const fibres=noise(280,12),flake=noise(114,80)
const chisel=noise(55,608),strata=noise(15,132),fissure=noise(8,53)
async function build(name){
 const dir='Art/Textures'
 fs.mkdirSync(dir,{recursive:true})
 let [rough,metal,strength]=specs[name],height=new Float32Array(size)
 let maps={basecolor:Buffer.alloc(3*size),normal:Buffer.alloc(3*size),roughness:Buffer.alloc(size),metallic:Buffer.alloc(size),ao:Buffer.alloc(size)}
 const rgb=maps.basecolor,cap=a=>Math.min(255,Math.max(0,Math.round(a)))
 for(let j=0,i=0;j<N;j++)for(let k=0;k<N;k++,i++){
  let x=k/N,y=j/N,lo=fb(x,y),mid=fb(x,y,3),grain=rand()-.5,hi=ns[8](x,y),h=0,a=0,r=rough,m=metal,b=[0,0,0]
  switch(name){
   case 'trim':{
    // Bedding and sporadic pits are correlated between the normal, AO and roughness.
    let y1=y+.021*fb(x,y,1)+.006*mid
    let band=fissure(x,y1),silt=strata(x,y1+.009*band)
    let fleck=ns[7](x,y),hole=smooth(clamp((fleck+.41*hi+.19*silt-.727)*3.16))
    let chip=smooth(clamp((ns[6](x,y)+.22*mid+.21*hi-.902)*6.1))
    let vein=smooth(clamp((Math.abs(band+.23*silt)-.79)*5.5))*smooth(clamp(.28+.9*mid))
    let marks=chisel(x+y1,y1+.008*lo)*clamp(.44-.75*lo)
    let polish=clamp(.39+.64*lo+.36*mid+.19*silt)
    a=lo*7+mid*6+grain*5+hi*3+band*3+silt*3-16*vein-13*hole-8*chip+2*marks
    b=[237+a,220+a*1.04,195+a*1.08]
    h=.105*mid+.069*hi+.054*grain+.033*silt+.088*marks-.27*hole-.145*chip-.065*vein
    r=Math.min(.85,Math.max(.45,.701-.208*polish+.037*hi+.034*grain+.175*hole+.084*chip+.041*vein))
    break
   }
   case 'leaf':{
    let rib= Math.sin(tau*(x*79+3.1*lo+y*3)),vein=clamp(1-58*Math.abs(x-.5))
    a=12*lo+23*mid+12*rib+9*grain+vein*43
    b=[42+a*.74,99+a,28+a*.46];r+=.071*mid+.025*hi+.016*grain;h=.17*rib+.55*vein+.06*hi;break
   }
   case 'stone':{
    let line=fb(x+.058*mid,y+.36*lo,2),pore=clamp((hi+.43*mid-.69)*3.8)
    a=lo*9+mid*9+line*8+grain*6-18*pore+6*Math.cos(tau*(x+3*y+lo*.86+mid*.16))
    b=[233+a,213+a*1.08,187+a*1.16];h=.46*mid+.26*hi-.51*pore+.14*grain;r+=.17*mid+.175*pore+.04*hi
    let row=Math.floor(y*6),u=x*3+.5*(row%2),v=y*6
    let d=Math.min(Math.abs((u-Math.round(u))*N/3),Math.abs((v-Math.round(v))*N/6))
    let nick=clamp(.5+mid+hi*.4+grain*.23),groove=1-smooth(clamp((d-.29-nick*.13)/(.72+nick*.24)))
    let wear=(1-smooth(clamp(d/4)))*nick*(1-groove),tone=3*Math.cos(tau*(Math.floor(u)/3+row/6))
    b=b.map((a,c)=>lerp(a+tone+wear*37,[152,131,111][c]+hi*7,groove))
    h=h*.47-1.34*groove-.34*wear;r+=.22*groove+.12*wear
    break
   }
   case 'marble':{
    let u=x+.22*lo+.046*mid+.005*hi,v=y+.21*fb(y+.2,x+.1)+.036*mid
    let fault=Math.abs(Math.sin(Math.PI*(3*(x-y)+.44*lo+.13*mid+.021*hi)))*.24
    let cross=Math.abs(fb(v+.4,u+.3,1)-.01)
    let foil=clamp((.0065-fault)*205)*clamp(.92+.89*mid+.65*lo)+clamp((.005-cross)*230)*clamp(1-fault*6)*.87
    m=clamp(foil);let smoke=fb(u,v,2)
    a=12+8*smoke+8*lo+5*mid+grain*4+12*Math.exp(-fault*32)+17*Math.exp(-cross*42)
    b=[lerp(a,232+27*mid,m),lerp(a+2,165+46*mid,m),lerp(a+7,66+46*mid,m)]
    h=.06*mid+.07*hi-.11*m;r=Math.max(.106,Math.min(.199,r+.039*mid-.013*m+.023*lo+.006*grain))
    break
   }
   case 'gold':{
    let brush=nm(x,y)*.7+scratch(x,y)*.3
    a=brush*6+grain*3+lo*5;b=[252+a*.35,191+a,75+a];r=Math.max(.15,Math.min(.297,r+brush*.036+.021*grain+.047*lo+.02*mid));h=brush*.48+.11*grain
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
    let haze=fb(x+.01*mid,y)*2
    b=[14+haze,27+haze,44+haze];h=0;r+=.016*mid+.005*grain+.025*lo;break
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
  await im.png().toFile(dir+'/tex_'+name+'_'+key+'.png')
  let edge=0,avg=0
  for(let y=0;y<N;y++)for(let x=0;x<N;x++){
   let v=data[wrap(x,y)*channels],a=Math.abs(v-data[wrap(x-1,y)*channels]),b=Math.abs(v-data[wrap(x,y-1)*channels])
   if(!x)edge+=a;if(!y)edge+=b;avg+=a+b
  }
  if(avg>size*.06)ratio=Math.max(ratio,edge*N/avg)
 }
 console.log(name,'peak edge to interior ratio',ratio.toFixed(2))
}
;(async()=>{for(const k of process.argv.length>2?process.argv.slice(2):['trim','stone'])await build(k)})()
