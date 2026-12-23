const {chromium}=require('playwright'),{pathToFileURL}=require('url'),path=require('path'),fs=require('fs')
;(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true})
try{
const p=await b.newPage({reducedMotion:'reduce'})
p.on('pageerror',e=>console.error(e.message))
for(let [width,height] of [[640,360],[2400,1080]]){
await p.setViewportSize({width,height})
for(let s of process.argv.slice(2)){
 await p.goto(pathToFileURL(path.resolve('Art/UI/index.html')).href+'#'+s)
 await p.waitForFunction(s=>document.querySelector('main').classList.contains(s),s)
 await p.evaluate(()=>document.fonts.ready)
 let results=await p.evaluate(()=>{
 let els=[...document.querySelectorAll('main button')].filter(b=>!b.closest('.catalog,.found')).map(b=>[b.ariaLabel,b.getBoundingClientRect()])
 return els.flatMap(([n,r],i)=>[...(r.x<0||r.y<0||r.right>innerWidth+1||r.bottom>innerHeight+1?[n+' clipping']:[]),...els.slice(i+1).filter(([k,t])=>Math.hypot(r.x+r.width/2-t.x-t.width/2,r.y+r.height/2-t.y-t.height/2)<(r.width+t.width)/2-1 && r.width===r.height && t.width===t.height).map(([k])=>[n,k])])
 })
 console.log(width,s,results)
 if(width===640)await p.screenshot({path:path.join(process.env.TEMP,'sheru_preview_'+s+'.png')})
}}
console.log(process.env.TEMP)
}finally{await b.close()}
})()
