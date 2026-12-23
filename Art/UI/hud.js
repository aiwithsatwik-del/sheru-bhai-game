const stage=document.querySelector('main'), nav=document.querySelector('nav')
let screens=['walk','drive','fight'],mode
function fit(){
 let w=Math.max(1920,Math.min(2400,1080*innerWidth/innerHeight)),s=Math.min(innerWidth/w,innerHeight/1080)
 Object.assign(stage.style,{width:w+'px',transform:'scale('+s+')',left:(innerWidth-w*s)/2+'px',top:(innerHeight-1080*s)/2+'px'})
}
function orb(k,x,y,d=124,cl=''){
 return '<button aria-label="'+k+'" title="'+k+'" class="orb '+cl+'" style="'+(x<0?'right:':'left:')+(Math.abs(x)-d/2)+'px;top:'+(y-d/2)+'px;width:'+d+'px;height:'+d+'px">'+icon(k)+'</button>'
}
const radar='<button class="radar" aria-label="map"><svg viewBox="0 0 240 240"><path fill="#15849d" d="M150 0Q215 90 175 140T130 240H240V0Z"/><path fill="none" stroke="#669a6b" stroke-width="26" d="M0 40L144 0M50 240L0 110"/><path fill="none" stroke="#bac4b9" stroke-width="10" d="M0 83L137 44 43 240M0 171L166 115M18 0L83 240M117 240Q133 175 162 130T135 0M83 0L123 140 151 206"/><path d="M120 126L99 73 146 58" fill="none" stroke="#ffd259" stroke-width="10"/><circle fill="#ffcc55" stroke="#171720" stroke-width="4" cx="146" cy="58" r="12"/><path d="M110 90L153 148 120 138 94 163Z" fill="#fff" stroke="#141720" stroke-width="6"/></svg></button>'
function draw(){
 mode=location.hash.slice(1)||'walk'
 if(!screens.includes(mode))mode='walk'
 nav.innerHTML=screens.map((v,i)=>'<a href="#'+v+'">'+(i+1)+' '+v+'</a>').join('')
 stage.className=mode
 const drive=mode==='drive',fight=mode==='fight'
 stage.style.backgroundImage="url('../Concepts/"+mode+"_scene.png')"
 let out=radar+orb('phone',-151,119)+orb('music',-302,119)+orb('camera',-151,283)
 if(!fight)out+='<div class="tag" style="--teal:'+(drive?'#56ddf9':'#58e2b6')+'">'+(drive?'సముద్ర తీరం':'రాజభవనం')+'</div>'
 if(drive)out+=orb('exit',-302,283)+orb('left',190,884,180)+orb('right',398,884,180)+orb('accelerator',-202,864,210,'accent')+orb('brake',-430,915,166)+orb('handbrake',-440,718,136)+orb('lean',-318,574,130)+orb('wheelie',-148,627,124)+'<div class="speed"><b>86</b> km/h</div>'
 else{
 out+=orb('joystick',268,812,336,'stick')+orb('punch',-210,827,194,'accent')+orb('jump',-163,620,142)+orb('run',-414,899,144)+orb('roar',-368,533,150,'accent')
 if(fight)out+=orb('kick',-398,710,134)+orb('dodge',-574,815,136)+'<div class="bar"><div>Sheru Bhai<i></i></div>'+icon('roar')+'<div>Bhalu Don<i></i></div></div>'
 else out+=orb('wave',-302,283)+orb('gift',151,423)
 }
 stage.innerHTML=out
}
addEventListener('hashchange',draw)
addEventListener('resize',fit)
addEventListener('keydown',e=>{if(mode!=='dialer'&&screens[+e.key-1])location.hash=screens[+e.key-1]})
stage.onclick=e=>{let k=e.target.closest('button')?.getAttribute('aria-label');if(screens.includes(k))location.hash=k}
fit();draw()
