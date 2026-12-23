// Bind generated albedo to the exact non-white footprint of each projection guide.
const sharp=require('sharp'),fs=require('fs'),path=require('path')
const N=2048
async function data(file){return sharp(file).removeAlpha().toColourspace('srgb').resize(N,N,{fit:'fill'}).raw().toBuffer()}
function white(a,i){return a[i]===255&&a[i+1]===255&&a[i+2]===255}
;(async()=>{
for(let v of ['face','front','back','left','right']){
 const src=path.join(process.argv[2],v+'.png')
 const g=await data('Art/Kits/sheru/guides_color/'+v+'.png'),a=await data(src)
 const file='Art/Textures/sheru/painted/'+v+'.png'
 if(fs.existsSync(file))throw Error('Already exists '+file)
 let count=0
 for(let i=0;i<g.length;i+=3){
  if(white(g,i)){a[i]=a[i+1]=a[i+2]=255;continue}
  count++
  const row=Math.floor(i/(N*3))
  // Preserve clipped limb edges and the heel leather from the guide.
  if(Math.min(a[i],a[i+1],a[i+2])>248||(v==='back'&&row>1910)){
    a[i]=g[i];a[i+1]=g[i+1];a[i+2]=g[i+2]
  }
 }
 await sharp(a,{raw:{width:N,height:N,channels:3}}).png().toFile(file)
 const check=await data(file)
 let mismatch=0
 for(let i=0;i<g.length;i+=3)if(white(g,i)!==white(check,i))mismatch++
 console.log(v,count,'guide pixels',mismatch,'mask differences')
 if(mismatch)throw Error('Outline changed')
}
})()
