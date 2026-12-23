// Procedural PBR finish for the registered G14 body. The eyewear has its own shader.
const sharp=require('sharp'),fs=require('fs')
const key='gorilla_bodyguard',root='Art/Kits/'+key+'/'+key+'_',dest='Art/Textures/'+key
const N=1024,L=N*N,clamp=n=>Math.min(255,Math.max(0,Math.round(n)))
let seed=4482
const rand=()=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296-.5)
const raw=async suffix=>sharp(root+suffix+'.png').removeAlpha().raw().toBuffer()
const rgb=(buf,i)=>buf.readUIntBE(i*3,3)
async function main(){
 fs.mkdirSync(dest,{recursive:true})
 let [id,base,normal,orm]=await Promise.all(['material_map','basecolor','normal','orm'].map(raw))
 let height=new Float32Array(L),near=new Int32Array(L).fill(-1),queue=new Int32Array(L),len=0
 let gold=[]
 for(let i=0;i<L;i++){
  let mask=rgb(id,i)
  if(!mask)continue
  near[i]=i;queue[len++]=i
  if(mask===0xffc800)gold.push(i)
 }
 const cx=gold.reduce((a,i)=>a+i%N,0)/gold.length,cy=gold.reduce((a,i)=>a+Math.floor(i/N),0)/gold.length
 const radius=Math.sqrt(gold.length/Math.PI)
 for(let j=0;j<len;j++){
  let i=queue[j],k=i*3,x=i%N,y=i>>10,mask=rgb(id,i),grain=rand()
  let c=[base[k],base[k+1],base[k+2]],a=0,metal=0,rough=152,h=0
  let warp=Math.sin(2.27*(x+y)),weft=Math.sin(2.73*(x-y)),weave=(warp+weft)*.5
  let slub=Math.sin(.11*x+.29*y)+Math.sin(.212*x-.16*y)
  if(mask===0x283cc8||mask===0xc81e1e||mask===0xffffff){
   const tie=mask===0xc81e1e,shirt=mask===0xffffff
   a=grain*6+weave*4+slub*.95;h=weave*.046+.028*grain
   c=shirt?[232,230,221]:tie?[12,15,21]:[26,30,40]
   rough=(shirt?159:tie?89:148)+weave*13+slub*4
  }else if(mask===0x3c8c3c){
   let direction=x+.00048*(x-206)*(y-700)+1.3*Math.sin(.056*y+.012*x)
   let strand=Math.sin(2.46*direction)*.41+Math.cos(1.37*direction+.077*y)*.59
   a=6*strand+grain*7+1.9*slub;h=.088*strand+grain*.04
   c=c.map((v,i)=>v*.67+[4,6,10][i]);rough=179+grain*12
  }else if(mask===0xe6966e||mask===0xa06e46){
   let cheek=mask===0xe6966e,fold=Math.sin(.62*y+1.4*Math.sin(x*.076)+.008*x)
   let line=Math.max(0,fold-.71)*3.4
   a=grain*8-5*line+.94*slub;h=grain*.071-.047*line
   if(!cheek)c=[60,53,51]
   else c=[c[0]*1.09,c[1]*1.04,c[2]*1.01]
   rough=130+grain*22+line*7
  }else if(mask===0x141414){
   c=[20,17,18];a=grain*4;h=.016*grain;rough=65+grain*15
  }else if(mask===0xffc800){
   let u=Math.abs(x-cx)/radius,v=(y-cy)/radius,d=Math.hypot(u,v)
   const ear=Math.hypot(u-.49,v+.41)<.23,eye=Math.hypot(u-.29,v+.13)<.175
   const lion=(u<.57-.22*v&&v>-.54&&v<.58)||ear
   const cut=(eye||u<.2&&v>.03&&v<.3||d>.72&&d<.87)
   h=cut?-.14:lion?.21:.04
   c=cut?[98,49,11]:lion?[255,197,74]:[191,117,27]
   rough=58+Math.max(0,d-.7)*147+grain*11;metal=244
  }else if(mask===0xff66bf){c=[12,16,22];metal=42;rough=29}else rough=49
  for(let z=0;z<3;z++)base[k+z]=clamp(c[z]+a)
  orm[k+1]=clamp(rough);orm[k+2]=metal;height[i]=h
 }
 for(let j=0;j<len;j++){
  let i=queue[j],k=i*3
  let val=q=>near[q]===q&&rgb(id,q)===rgb(id,i)?height[q]:height[i]
  let x=(normal[k]-127.5)/127.5+val(i-1)-val(i+1),y=(normal[k+1]-127.5)/127.5+val(i+N)-val(i-N),z=(normal[k+2]-127.5)/127.5
  let scale=127.5/Math.hypot(x,y,z)
  normal[k]=clamp(127.5+x*scale);normal[k+1]=clamp(127.5+y*scale);normal[k+2]=clamp(127.5+z*scale)
 }
 for(let j=0;j<len;j++){
  const i=queue[j]
  for(let d of [1,-1,N,-N]){
   let p=i+d
   if(near[p]!==-1||Math.abs(i%N-p%N)>1)continue
   near[p]=near[i];queue[len++]=p
   for(let buf of [base,normal,orm])buf.copy(buf,p*3,near[i]*3,near[i]*3+3)
  }
 }
 if(len!==L||!gold.length)throw Error('Check mask')
 for(let [name,buf] of Object.entries({basecolor:base,normal,orm,ao:orm,roughness:orm,metallic:orm})){
  let im=sharp(buf,{raw:{width:N,height:N,channels:3}}),ch=['ao','roughness','metallic'].indexOf(name)
  if(ch>=0)im=im.extractChannel(ch)
  await im.png().toFile(dest+'/'+key+'_'+name+'.png')
 }
 console.log('Pin centre and pixel diameter',cx,cy,radius*2)
}
main().catch(e=>{console.error(e);process.exitCode=1})
