// Atlas sampler for the Chhota Sheru garment charts. Body, coat and head use the front/back design projections.
const fs=require('fs'),sharp=require('sharp'),root='Art/Textures/chhota_sheru',N=1024,L=N*N
const chart=JSON.parse(fs.readFileSync(process.env.TEMP+'/chhota_sheru_chart.json'))
const clamp=v=>Math.max(0,Math.min(255,Math.round(v))),rgb=Buffer.alloc(L*3),orm=Buffer.alloc(L*3),normal=Buffer.alloc(L*3),h=new Float32Array(L),filled=new Int32Array(L),queue=new Int32Array(L)
let seed=133,n=0
function rand(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296-.5}
async function paint(){
 fs.mkdirSync(root,{recursive:true})
 const {data,info}=await sharp('Art/Concepts/final_chhota_sheru.png').removeAlpha().raw().toBuffer({resolveWithObject:true})
 function sample(x,y){
  let i=3*(Math.round(y)*info.width+Math.round(x))
  return [data[i],data[i+1],data[i+2]]
 }
 for(let [tag,uv,P] of chart){
  const [[a,b],[c,d],[e,f]]=uv,D=(c-a)*(f-b)-(e-a)*(d-b)
  for(let j=Math.floor(Math.min(b,d,f));j<=Math.ceil(Math.max(b,d,f));j++)for(let i=Math.floor(Math.min(a,c,e));i<=Math.ceil(Math.max(a,c,e));i++){
   let u=((i+.5-a)*(f-b)-(j+.5-b)*(e-a))/D,v=((j+.5-b)*(c-a)-(i+.5-a)*(d-b))/D
   if(u<0||v<0||u+v>1)continue
   const k=i+j*N
   if(filled[k])continue
   let [x,y,z]=P[0].map((p,l)=>850.4347826087*(p*(1-u-v)+P[1][l]*u+P[2][l]*v));z=990-z
   let color=[231,215,194],rough=159,metal=0,height=0,ao=252,gr=rand()
   const u0=Math.abs(x),gold=[222,159,53],ivory=[232,212,184],fur=[236,221,202],hair=2*Math.sin(2*x+3*Math.sin(.1*z))+gr*6
   function mix(a,b,t){t=Math.min(1,Math.max(0,t));return a.map((v,c)=>v+(b[c]-v)*t)}
   function gild(t=1){color=mix(color,gold,t);metal=195;rough=87;height+=.15}
   let back=y>0,px=back?1249-x:290+x,s=sample(px,z)
   if(tag==='head'||tag==='ear'){
    let w=tag==='ear'?.88:Math.min(1,Math.abs(y)/40)*(back?.74:1)
    if(tag==='head'&&z>=282)w*=Math.max(0,1-(z-282)/12)
    if(tag==='head'&&z<100&&!back)w*=Math.min(1,Math.max(0,(z-68)/32))
    if(tag==='head'&&u0>102)w*=Math.max(0,(130-u0)/28)
    if(tag==='head'&&!back&&z<176&&u0>98)w*=Math.max(0,(112-u0)/14)
    if(tag==='ear')s=sample((back?1250:285)+x,z)
    color=mix(fur,s,s[2]>244?0:w)
    if(!back&&((u0-48)**2+(z-167)**2<295||z>191&&z<212&&u0<24))rough=61
    height=.004*hair
   }else if(tag==='tuft'){
    color=mix([219,181,131],sample(290+x*.71,Math.max(33,z*.77)),.6)
    height=.013*hair;rough=130
   }else if(tag==='jacket'||tag==='sleeve'){
    const sleeve=tag==='sleeve',split=27+.101*(z-300),shirt=!sleeve&&!back&&u0<split-4
    if(sleeve)s=sample((back?1249:286)+x,Math.min(517,z))
    if(shirt){color=[243,234,226];ao=z>572?230:250}
    else{
     color=mix(ivory,s,s[2]>235?0:.77)
     const edge=sleeve?Math.abs((z-505)*.831+(u0-211)*.555)<3||Math.abs((z-476)*.831+(u0-193)*.555)<2:
       z<290||z>592&&z<598||!back&&Math.abs(u0-split)<3
     if(edge||s[0]-s[2]>75&&s[1]-s[2]>33&&s[0]>111)gild(edge?.93:.42)
     if(sleeve){
      let h=(z-499)*.831+(u0-207)*.555
      if(h>-28&&h<21){
       let b=12*Math.sin(.30*y+.26*(u0-207)-.18*z)
       color=ivory;metal=0;rough=156
       if(h<-24||h>14||Math.abs(h+5-b)<2.8||Math.abs(h+5+b)<2.8)gild(.86)
      }
     }
     if(!sleeve&&back&&metal){metal=132;rough=116}
     if(!sleeve&&back&&z<605&&u0<7&&z>564)color=ivory
    }
    height+=.018*Math.cos(2.6*(i+j))+.011*Math.sin(2.8*(j-i))
   }else if(tag==='chain'||tag==='coin'){
    color=tag==='coin'&&y<-108?s:gold;gild(.25);rough=59;metal=250;height+=.05*Math.cos(.91*z)
   }else if(tag==='leg'){
    let c=[224,203,173]
    color=mix([211,187,157],s,s[2]>228||z<611||back&&u0<36?.04:.49)
    height=.02*Math.cos((i+j)*2.9);ao=z<616?216:248
    if(z>887&&z<890)height+=.15
   }else if(tag==='shoe'){
    color=[248,236,218];rough=99
    if(z<966){
     let trim=Math.abs(z-948-15*Math.cos(.041*(y+51)))<7&&y>-94||z<918&&y>0
     if(trim)gild(.88)
     if(y<-59&&z<952&&Math.abs(z-927-.14*(x<0?1:-1)*x)%9<3){color=[203,181,159];height=.15}
    }else if(z>981)color=[214,193,169]
   }else{
    color=mix(fur,[203,156,88],tag==='tail'?Math.max(0,(z-780)/79):0).map(v=>v+hair)
    if(tag==='finger')color=color.map(c=>c-8-10*Math.cos(.2*z));height=.005*hair;ao=tag==='finger'&&z<594?224:249
   }
   for(let t=0;t<3;t++)rgb[k*3+t]=clamp(color[t]+gr*5)
   h[k]=height;orm[k*3]=ao;orm[k*3+1]=clamp(rough+gr*14);orm[k*3+2]=metal;queue[n++]=k;filled[k]=1
  }
 }
 console.log('painted area',n/L)
 for(let i=0;i<n;i++){
  let k=queue[i],s=d=>filled[k+d]?h[k+d]:h[k],x=s(-1)-s(1),y=s(N)-s(-N),v=127.5/Math.hypot(x,y,1)
  normal[3*k]=clamp(127.5+x*v);normal[3*k+1]=clamp(127.5+y*v);normal[3*k+2]=clamp(127.5+v)
 }
 for(let i=0;i<n;i++){
  let k=queue[i]
  for(let d of [-1,1,N,-N]){
   let q=k+d;if(filled[q]!==0||Math.abs(q%N-k%N)>1)continue
   filled[q]=1;queue[n++]=q
   for(let a of [rgb,normal,orm])a.copy(a,q*3,k*3,k*3+3)
  }
 }
 for(let j=10;j<100;j++)for(let i=917;i<1007;i++){let k=(j*N+i)*3;rgb.set([87,40,42],k);normal.set([128,128,255],k);orm.set([220,144,0],k)}
 for(let [name,m] of Object.entries({basecolor:rgb,normal,orm,ao:orm,roughness:orm,metallic:orm})){
  let a=sharp(m,{raw:{width:N,height:N,channels:3}}),c=['ao','roughness','metallic'].indexOf(name)
  if(c>=0)a=a.extractChannel(c)
  await a.png().toFile(root+'/chhota_sheru_'+name+'.png')
 }
}
paint()
