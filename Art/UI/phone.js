screens.push('phone','dialer','map','garage','quest','settings','menu','messages','music','camera','states','shop','wardrobe','reward','pause','loading')
let lang=0,num='',busy=false,result='',found=new Set(),on=new Set(),tab=0,vehicle=0,playing=false,returnHUD='walk'
const words={states:['నియంత్రణలు','नियंत्रण','Controls'],
phone:['ఫోన్','फ़ोन','Phone'],dialer:['డయలర్','डायलर','Dialer'],garage:['గ్యారేజ్','गैरेज','Garage'],map:['మ్యాప్','नक्शा','Map'],messages:['సందేశాలు','संदेश','Messages'],settings:['సెట్టింగ్స్','सेटिंग्स','Settings'],music:['సంగీతం','संगीत','Music'],camera:['కెమెరా','कैमरा','Camera'],quest:['కిరీటం వేట','मुकुट की खोज','Crown hunt'],found:['కనుగొన్నవి','मिले कोड','Found'],empty:['ఇంకా కోడ్‌లు లేవు','कोई कोड नहीं','No codes found'],call:['కాల్ చేస్తున్నాం…','कॉल जारी…','Calling…'],on:['చీట్ ఆన్','चीट चालू','Cheat on'],off:['చీట్ ఆఫ్','चीट बंद','Cheat off'],wrong:['తప్పు నంబర్','गलत नंबर','Wrong number'],start:['ఆడండి','खेलें','Play'],menu:['మెనూ','मेन्यू','Menu'],ride:['ప్రయాణం','चलाएँ','Drive'],beach:['సముద్ర తీరం','समुद्र तट','Beach road'],villa:['రాజభవనం','महल','Mansion'],mission:['సముద్ర తీరంలో Tiger Bhai ని కలవండి','समुद्र तट पर Tiger Bhai से मिलें','Meet Tiger Bhai at the beach'],alloff:['అన్నీ ఆఫ్','सब बंद','All off'],route:['దారి చూపు','रास्ता दिखाएँ','Show route'],back:['వెనక్కి','वापस','Back'],next:['తరువాత','आगे','Next'],stop:['ఆపు','रोकें','Stop'],photo:['చిత్రం తీయి','फ़ोटो लें','Take photo']}
const t=k=>words[k]?.[lang]||k
const act=(k,content,cl='')=>'<button class="'+cl+'" data-act="'+k+'" aria-label="'+k+'">'+content+'</button>'
const app=k=>act(k,'<i>'+icon(k)+'</i><span>'+t(k)+'</span>','app')
const topbar=k=>'<div class="header">'+act(k==='phone'?'menu':'phone',icon(k==='phone'?'crown':'home'),'mini')+'<strong>'+t(k)+'</strong>'+act('close',icon('close'),'mini')+'</div>'
let coins=1200,look=0,selected=0,owned=new Set([0]),claimed=false
const styles=['cream','night','royal'],price=[0,450,900]
Object.assign(words,{
 pause:['విరామం','विराम','Pause'],resume:['కొనసాగించు','जारी रखें','Resume'],shop:['దుకాణం','दुकान','Shop'],reward:['బహుమతి','इनाम','Reward'],wardrobe:['దుస్తులు','पोशाक','Wardrobe'],loading:['సిద్ధమవుతోంది','तैयारी जारी है','Loading'],
 cream:['ముత్యపు తెలుపు','मोती सफ़ेद','Pearl ivory'],night:['నల్ల బంగారం','काला सोना','Midnight gold'],royal:['రాజ నీలం','शाही नीला','Royal blue'],equip:['ధరించు','पहनें','Wear'],worn:['ధరించారు','पहना हुआ','Equipped'],buy:['కొనండి','खरीदें','Buy'],claim:['తీసుకోండి','लें','Collect'],done:['తీసుకున్నారు','मिल गया','Collected'],short:['నాణేలు చాలవు','सिक्के कम हैं','Need coins']
})
function estate(k){
 let top='<div class="mast">'+act(k==='menu'?'phone':'menu',icon(k==='menu'?'home':'crown'))+'<strong>'+t(k)+'</strong><aside><i>◆</i> '+coins+'</aside>'+act('close',icon('close'))+'</div>'
 let html=''
 if(['menu','pause'].includes(k)){
  let items=k==='pause'?['resume','map','settings','menu']:['start','quest','garage','map','wardrobe','shop','settings','pause']
  html='<section class="lobby"><div class="signature">'+icon('crown')+'Sheru Bhai</div><div class="lobbybuttons">'+items.map((x,i)=>act(x,t(x),!i?'hot':'')).join('')+'</div></section>'
 }
 if(k==='shop'||k==='wardrobe'){
  let unlocked=owned.has(selected),ok=coins>=price[selected]
  let action=look===selected?'worn':unlocked?'equip':k==='wardrobe'?'shop':ok?'buy':'short'
  html='<div class="collection"><div class="portrait"><img src="../Textures/sheru/painted/front.png"></div><div class="rail">'+styles.map((s,i)=>act('style'+i,'<i class="swatch '+s+'"></i>'+t(s)+'<small>'+(owned.has(i)?'✓':'◆ '+price[i])+'</small>',selected===i?'current':'')).join('')+act(action,t(action),action==='worn'||action==='short'?'unavailable':'hot')+'</div></div>'
 }
 if(k==='reward')html='<div class="prize">'+icon('gift')+'<b>◆ 250</b>'+act(claimed?'done':'claim',t(claimed?'done':'claim'),claimed?'unavailable':'hot')+'</div>'
 if(k==='loading')html='<div class="journey"><strong>'+t('beach')+'</strong><div></div>'+act('walk',t('start'),'hot')+'</div>'
 stage.innerHTML='<article class="estate">'+top+html+'</article>'
 document.querySelectorAll('.estate .unavailable').forEach(b=>b.disabled=true)
}
const hudDraw=draw
function screen(){
 if(['walk','drive','fight'].includes(mode)){
  returnHUD=mode
  const tag=stage.querySelector('.tag')
  if(tag)tag.textContent=t(mode==='drive'?'beach':'villa')
  return
 }
 let main='',k=mode
 stage.style.backgroundImage="url('../Concepts/"+(k==='garage'?'drive':'walk')+"_scene.png')"
 if(['menu','pause','shop','wardrobe','loading','reward'].includes(k))return estate(k)
 if(k==='phone')main='<div class="crest">'+icon('crown')+'Sheru Bhai</div><div class="apps">'+['dialer','map','garage','camera','music','messages','settings','quest'].map(app).join('')+'</div>'
 if(k==='dialer'){
 main='<div class="tabs">'+act('keys',t('dialer'),!tab?'sel':'')+act('found',t('found'),tab?'sel':'')+'</div>'
 if(tab)main='<div class="dialpanel">'+main+'<div class="found">'+([...found].map(n=>act(n,n+' '+(on.has(n)?'●':'○'))).join('')||t('empty'))+'</div></div>'
 else main='<div class="dialpanel">'+main+'<output aria-live="polite" class="'+result+'">'+(result?t(result):num||'—')+'</output><div class="pad">'+[1,2,3,4,5,6,7,8,9,'delete',0,'call'].map(n=>typeof n==='number'?act(n,n+'<small>'+(['+','','ABC','DEF','GHI','JKL','MNO','PQRS','TUV','WXYZ'][n])+'</small>','digit'):act(n,icon(n==='call'?'dialer':'delete'),n)).join('')+'</div></div>'
 }
 if(k==='settings')main='<div class="choices">'+['తెలుగు','हिन्दी','English'].map((x,i)=>act('lang'+i,x,i===lang?'sel':'')).join('')+act('states',t('states'))+'</div>'
 if(k==='map')main='<div class="town">'+radar.replace('<button class="radar" aria-label="map">','<div class="radar">').replace('</button>','</div>').replace('M110 90L153 148 120 138 94 163Z','M116 110L130 132 120 128 110 135Z')+'<b>'+t('villa')+'</b><b>'+t('beach')+'</b></div>'+act('route',t('route'),'sel wide')
 if(k==='garage')main='<div class="showroom"><img src="../Concepts/final_'+(vehicle?'car_gold_sport':'bike_sport')+'.png"></div><div class="tabs">'+act('next',t('next'))+act('ride',t('ride'),'sel')+'</div>'
 if(k==='quest'||k==='messages')main='<div class="letter">'+icon(k)+'<h2>Tiger Bhai</h2>'+t('mission')+'</div>'+act('map',t('map'),'sel wide')
 if(k==='music')main='<div class="letter">'+icon('music')+'<h2>Sheru Bhai</h2>'+(playing?'▂ ▃ ▆ ▇ ▃ ▂ ▅ ▃ ▇':'—')+'</div>'+act('play',t(playing?'stop':'start'),'sel wide')
 if(k==='camera')main='<div class="photo"></div>'+act('snap',t('photo'),'sel wide')
 if(k==='states')main='<div class="catalog">'+Object.keys(paths).map(x=>'<div>'+x+[...['','pressed','locked']].map(c=>orb(x,80,80,124,c)).join('')+'</div>').join('')+'</div>'
 stage.innerHTML='<div class="device">'+topbar(k)+main+'</div>'
}
draw=function(){hudDraw();screen()}
removeEventListener('hashchange',hudDraw)
addEventListener('hashchange',draw)
function go(k){
 if(k==='dialer')tab=0
 if(location.hash==='#'+k)draw();else location.hash=k
}
function press(k){
 if(!k||busy)return
 if(k==='close')return go(returnHUD)
 if(k==='gift')return go('reward')
 if(k==='resume')return go(returnHUD)
 if(k==='start')return go(mode==='menu'?'loading':'walk')
 if(k==='exit')return go('walk')
 if(k.startsWith('style')){selected=Number(k.slice(5));return draw()}
 if(k==='buy'&&!owned.has(selected)&&coins>=price[selected]){coins-=price[selected];owned.add(selected);return draw()}
 if(k==='equip'&&owned.has(selected)){look=selected;return draw()}
 if(k==='claim'&&!claimed){coins+=250;claimed=true;return draw()}
 if(k==='ride')return go('drive')
 if(k==='route'){returnHUD='drive';return go('drive')}
 if(k==='found'||k==='keys')tab=+(k==='found')
 else if(k==='next')vehicle=1-vehicle
 else if(k==='snap'){stage.animate([{opacity:.12},{opacity:1}],180);return}
 else if(k==='play')playing=!playing
 else if(k.startsWith('lang')){lang=+k[4];document.documentElement.lang=['te','hi','en'][lang]}
 else if(k==='call'){
  busy=true;result='call';draw()
  setTimeout(()=>{
   if(!codes.includes(num))result='wrong'
   else{
    found.add(num)
    if(num==='74378820'){on.clear();result='alloff'}
    else if(on.delete(num))result='off'
    else{on.add(num);result='on'}
   }
   busy=false;draw()
  },550)
 }else if(k==='delete'){result='';num=num.slice(0,-1)}
 else if(/^\d+$/.test(k)){
  if(result||tab)num=''
  result='';tab=0;num=(num+k).slice(0,8)
 }else if(screens.includes(k))return go(k)
 else return
 draw()
}
stage.onclick=e=>{const b=e.target.closest('button');if(b)press(String(b.dataset.act??b.ariaLabel))}
addEventListener('keydown',e=>{if(mode==='dialer'&&/^[0-9]$/.test(e.key))press(e.key);if(e.key==='Escape')go(['walk','drive','fight'].includes(mode)?'pause':returnHUD)})
draw()
