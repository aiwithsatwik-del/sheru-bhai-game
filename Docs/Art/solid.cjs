// Draw white controls at twice nominal resolution and inspect them in a 640x360 viewport.
const sharp=require('sharp'),fs=require('fs'),path=require('path')
const out='Art/Icons/solid',dest='Art/Concepts/ui2'
for(const d of [out,dest])fs.mkdirSync(d,{recursive:true})
const p=d=>'<path fill-rule="evenodd" d="'+d+'"/>'
const c=(x,y,r)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'"/>'
const line=(w,d)=>'<path d="'+d+'" stroke="white" stroke-width="'+w+'" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
const ring=(x,y,r,w)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" stroke-width="'+w+'" stroke="white" fill="none"/>'
const bike=ring(26,91,17,8)+ring(101,91,17,8)+line(6,'M26 91L61 84M101 91L84 51L76 50')+
 p('M8 54L31 57L43 64L54 64Q64 49 82 55L87 65L81 76L70 91L47 90L36 73L17 65ZM91 49L108 56L106 64L97 66Z')
const rider=c(77,18,12)+
 p('M65 30Q58 21 48 29L30 48Q24 56 34 63L56 72L42 94Q39 100 47 101L61 101L62 97L56 93L67 74Q69 66 61 62L48 53L57 42L68 50L87 50L87 41L73 41Z')
const icons={
 punch:p('M17 46Q17 35 28 35Q36 35 36 44V73Q36 77 41 77L41 32Q41 22 51 22Q61 22 61 32V72Q61 76 66 76V28Q66 17 77 17Q87 17 87 28V69H74Q64 69 60 78Q55 87 64 98H42L22 83Q17 79 17 71ZM92 34Q92 24 102 24Q112 24 112 34V71Q107 68 92 69ZM74 75H102Q113 75 112 87L107 100L94 111H43V101H85Q92 101 92 96Q92 92 87 92H73Q65 92 65 84Q65 76 74 75Z'),
 run:c(87,20,12)+p('M63 36Q71 30 79 37Q82 39 84 45L89 59L105 55Q115 54 114 63Q114 67 109 68L86 73Q80 74 77 69L71 58L61 73L79 81Q85 84 84 90L80 114Q78 122 70 120Q64 119 65 111L67 93L43 83Q34 80 39 68L53 46L42 45L31 59Q25 65 19 59Q15 55 19 49L34 31Q37 29 43 30Z')+line(13,'M43 80L33 94L12 89'),
 jump:c(81,23,12)+p('M71 39Q61 35 53 41L37 51L24 39Q17 34 13 41Q10 46 15 51L31 66Q36 70 42 67L54 59L58 76L32 79Q22 80 26 91L37 110Q42 117 49 112Q54 109 50 101L45 93L74 92L92 110Q98 117 104 111Q109 106 103 100L82 77L75 54L100 44Q105 42 106 37L113 15Q115 6 105 6Q101 6 99 12L93 31Z'),
 dance:c(55,23,12)+p('M48 42L74 39L96 21L110 7Q116 3 120 10Q123 14 118 19L84 55L71 76L92 106Q97 115 90 118Q84 121 79 115L59 91L44 118Q40 124 32 120Q27 117 31 108L47 75L46 56L31 57L22 70Q17 78 10 73Q5 69 10 62L21 46Q24 42 30 42Z'),
 kick:c(30,31,12)+p('M46 43Q37 37 29 49L14 68L9 90Q7 98 15 99Q21 99 23 93L28 74L38 67L55 78L44 95L38 112Q36 120 45 121Q51 122 54 114L60 100L74 79L94 61L113 28L120 24Q124 19 118 15L107 12Q103 11 100 16L81 49L65 60L54 54L66 43L57 24Q53 18 47 21Q41 24 45 31L49 39Z'),
 dodge:c(91,52,12)+p('M78 52Q62 43 45 52L26 61Q20 64 23 71Q26 77 34 73L47 68L39 81L13 101Q6 107 12 113Q17 118 24 113L56 92L73 93L86 112Q91 118 98 113Q104 108 99 101L82 79L64 76L71 68L87 79L110 80Q120 80 119 72Q118 66 110 66L94 67Z')+p('M10 40Q41 6 88 17L85 7L116 25L84 38L89 27Q49 18 10 40Z'),
 throw:c(56,37,12)+c(99,14,10)+p('M47 52L30 48L31 30Q31 22 24 22Q17 22 17 30L16 54Q16 59 23 61L41 66L45 82L19 105Q13 111 20 117Q25 121 31 116L57 95L82 101L100 117Q107 123 112 116Q117 111 111 105L90 85L68 78L62 63L79 54Q83 52 85 46L89 30Q89 23 83 22Q76 21 74 29L70 41Z'),
 wheelie:'<g transform="translate(58 64) rotate(-31) scale(.93) translate(-61 -69)">'+bike+rider+'</g>',
 lean:'<g transform="translate(73 56) rotate(29) scale(.96) translate(-62 -66)">'+bike+rider+'</g>',
 handbrake:ring(64,64,40,9)+line(9,'M20 29Q-3 64 20 99M108 29Q131 64 108 99')+p('M48 88V40H66C91 40 91 75 66 75H60V88ZM60 51V64H66C75 64 75 51 66 51Z'),
 brake:p('M14 29H114Q125 29 122 40L109 93Q107 100 100 100H28Q21 100 19 93L6 40Q3 29 14 29ZM21 43L23 51H105L107 43ZM26 61L28 69H100L102 61ZM31 79L33 87H95L97 79Z'),
 gas:p('M52 7H85Q94 7 94 17L101 111Q101 120 92 120H35Q25 120 27 109L41 17Q42 7 52 7ZM53 23L52 32H81L80 23ZM50 41L49 50H82L81 41ZM47 59L46 68H84L83 59ZM44 77L43 86H85L84 77ZM41 95L40 104H87L86 95Z'),
 door:p('M12 61L49 22Q54 17 63 17H104Q115 17 115 27V103Q115 111 106 111H44Q38 111 36 105L31 89Q29 81 18 79Q6 77 12 61ZM33 61H102V30H64Q60 30 57 34ZM75 73V81H100V73Z')
}
async function proof(folder,tag){
 for(const dark of [false,true]){
  const bg=await sharp('Art/Concepts/'+(dark?'fight':'walk')+'_scene.png').resize(640,360).modulate({brightness:dark?.38:1.15}).png().toBuffer()
  const layers=[]
  for(const [i,k] of Object.keys(icons).entries()){
   let left=24+i%7*87+(i>=7?43:0),top=85+Math.floor(i/7)*142
   layers.push({input:Buffer.from('<svg width="68" height="68"><circle cx="34" cy="34" r="34" fill="#26272C" fill-opacity=".60"/></svg>'),top,left})
   layers.push({input:await sharp(folder+'/hud_'+k+'.png').resize(40).png().toBuffer(),left:left+14,top:top+14})
  }
  await sharp(bg).composite(layers).png().toFile(dest+'/'+tag+(dark?'_dark':'_bright')+'.png')
 }
}
;(async()=>{
 for(const [name,art] of Object.entries(icons)){
  let svg='<svg viewBox="0 0 128 128" width="1024" height="1024" fill="white" xmlns="http://www.w3.org/2000/svg">'+art+'</svg>'
  const {data,info}=await sharp(Buffer.from(svg)).resize(256).extractChannel('alpha').raw().toBuffer({resolveWithObject:true})
  const rgba=Buffer.alloc(256*256*4,255)
  for(let i=0;i<data.length;i++)rgba[i*4+3]=data[i]
  await sharp(rgba,{raw:{width:256,height:256,channels:4}}).png().toFile(out+'/hud_'+name+'.png')
 }
 await proof(out,'actions')
})()
