const {chromium}=require('playwright'),{pathToFileURL}=require('url'),path=require('path'),assert=require('assert')
;(async()=>{
const b=await chromium.launch({channel:'chrome',headless:true})
try{
const p=await b.newPage({reducedMotion:'reduce',viewport:{width:640,height:360}})
p.setDefaultTimeout(3500)
p.on('pageerror',e=>{throw e})
await p.goto(pathToFileURL(path.resolve('Art/UI/index.html')).href)
const click=k=>p.locator('[aria-label="'+k+'"]').first().click()
await click('phone');await click('dialer');await p.locator('main.dialer').waitFor()
async function call(n,expected){
 if(n)await p.keyboard.type(n)
 console.log(await p.evaluate(()=>[location.hash,mode,num]));await click('call')
 await p.locator('output.call').waitFor()
 await p.locator('output.'+expected).waitFor()
 console.log(n||'redial',expected)
}
await call('74378001','on')
await click('found');await click('74378001')
await call('','off');await call('74378002','on');await call('74378820','alloff');await call('00000000','wrong')
await click('delete');assert.equal(await p.locator('output').textContent(),'0000000')
await click('phone');await click('settings')
for(let lng of [1,2,0]){
 await click('lang'+lng)
 for(const k of ['phone','dialer','settings','menu','quest','garage','map']){
  await p.evaluate(k=>location.hash=k,k);await p.locator('main.'+k).waitFor()
  let errs=await p.evaluate(()=>[...document.querySelectorAll('.device,.device button,.app span')].filter(e=>e.scrollHeight>e.clientHeight+3||e.scrollWidth>e.clientWidth+3).map(e=>e.className))
  if(errs.length)console.log(lng,k,errs)
 }
 await p.evaluate(()=>location.hash='settings');await p.locator('main.settings').waitFor()
}
}finally{await b.close()}
})()
