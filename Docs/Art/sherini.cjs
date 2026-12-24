// Atlas sampler for the Sherini garment charts. Body, coat and head use the front/back design projections.
const fs=require('fs'),sharp=require('sharp'),root='Art/Textures/sherini',N=1024,L=N*N
const chart=JSON.parse(fs.readFileSync(process.env.TEMP+'/sherini_chart.json'))
const clamp=v=>Math.max(0,Math.min(255,Math.round(v))),rgb=Buffer.alloc(L*3),orm=Buffer.alloc(L*3),normal=Buffer.alloc(L*3),h=new Float32Array(L),filled=new Int32Array(L),queue=new Int32Array(L)
let seed=133,n=0
function rand(){seed=(Math.imul(1664525,seed)+1013904223)>>>0;return seed/4294967296-.5}
async function paint(){
 fs.mkdirSync(root,{recursive:true})
 const {data,info}=await sharp('Art/Concepts/final_sherini.png').removeAlpha().raw().toBuffer({resolveWithObject:true})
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
   let [x,y,z]=P[0].map((p,l)=>376*(p*(1-u-v)+P[1][l]*u+P[2][l]*v));z=718-z
   let color=[231,215,194],rough=159,metal=0,height=0,ao=252,gr=rand()
   const silk=[14,61,43],gold=[232,174,65],black=[33,24,20],hair=2.4*Math.sin(2*x+3*Math.sin(.1*z))+gr*8
   if(tag==='sleeve'||tag==='coat'||tag==='head'){
    const back=y>(tag==='sleeve'?-6:0)
    let X=back?1607-x:568+x,face=tag==='head',s=sample(X,z)
    if(face){
     color=s[2]>238&&s[1]>241?[230,213,190]:s
     let rim=Math.min(1,Math.abs(y)/21),weight=rim*rim*(3-2*rim)*(back?.6:1);color=color.map((v,r)=>v*weight+([230,213,190][r]+hair*.42)*(1-weight))
     if(!back&&z>46&&z<60&&Math.abs(x)>13&&Math.abs(x)<31)rough=56
     height=.005*hair
    }else{
     color=s[1]>s[0]*1.07&&s[2]<s[1]?s.map((v,c)=>v*.57+silk[c]*.43):silk
     let border=tag==='sleeve'?z>306&&z<316:Math.abs(z-259)<4||Math.abs(z-485)<2||Math.abs(z-120)<1.7
     if((s[0]>89&&s[0]>s[2]*1.57&&s[1]>58&&s[1]<218&&s[1]>s[2]*1.19)||border){
      color=border?gold:s.map((v,r)=>.55*v+.45*gold[r]);metal=196;rough=87;height=.19
     }else if(tag==='coat'&&z>287&&Math.abs(x)<(z-266)*.162&&y<0){
      color=gold;metal=211;rough=83;height=.14;ao=233
     }
     height+=.021*(Math.cos(2.5*(i+j))+.6*Math.sin(2.8*(j-i)))
    }
   }else if(tag==='lining'){color=[11,45,35];ao=209}else if(tag==='binding'){color=gold;metal=210;rough=93}else if(tag==='shoe'){
    let trim=z>708&&z<711||Math.abs(x)-99<10&&Math.abs(x)>90&&z>693&&z<697&&y<0
    color=z>711?black:trim?gold:silk;rough=71;metal=trim?224:0;height=trim?.12:0
   }else if(tag==='jewel'||tag==='buckle'){
    color=gold;rough=58;metal=246;height=.1*Math.sin(.9*z)*Math.cos(.9*x)
   }else if(tag==='leg'){
    color=z>676&&z<680?[201,170,119]:[228,208,179];ao=z<482?221:250;height=.014*Math.sin((i+j)*2.6);rough=170
   }else{
    if(tag==='ear'&&y<-3)color=[195,155,130]
    color=color.map(v=>v+hair);height=.006*hair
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
 for(let [name,m] of Object.entries({basecolor:rgb,normal,orm,ao:orm,roughness:orm,metallic:orm})){
  let a=sharp(m,{raw:{width:N,height:N,channels:3}}),c=['ao','roughness','metallic'].indexOf(name)
  if(c>=0)a=a.extractChannel(c)
  await a.png().toFile(root+'/sherini_'+name+'.png')
 }
}
paint()
