// Lossless removal of Blender text chunks, comments and source paths. Keep pixel data intact.
const fs=require('fs'),cp=require('child_process')
const list=cp.execSync('git diff --name-only --diff-filter=AM origin/main...HEAD -- Art/Animations Art/Models Art/Textures Art/UI Art/Concepts Art/Icons Docs/Art').toString().trim().split(/\r?\n/)
const dirs=['Art/Animations/review','Art/Models/renders','Art/Textures/gorilla_bodyguard/review'].filter(p=>fs.existsSync(p))
for(let dir of dirs)for(let f of fs.readdirSync(dir)){
 let p=dir+'/'+f,b=fs.readFileSync(p),chunks=[]
 if(f.endsWith('.jpg')){
  chunks.push(b.subarray(0,2))
  let i=2
  while(i<b.length){
   if(b[i]!==255)throw Error(p+' invalid marker')
   let type=b[i+1]
   if(type===218){chunks.push(b.subarray(i));break}
   let end=i+2+b.readUInt16BE(i+2)
   if(![254,225,237].includes(type))chunks.push(b.subarray(i,end))
   i=end
  }
 }else if(f.endsWith('.png')){
  chunks.push(b.subarray(0,8))
  for(let i=8;i<b.length;){
   let end=i+b.readUInt32BE(i)+12
   if(!['tEXt','zTXt','iTXt','eXIf','tIME'].includes(b.toString('ascii',i+4,i+8)))chunks.push(b.subarray(i,end))
   i=end
  }
 }else continue
 let out=Buffer.concat(chunks)
 if(!out.equals(b))fs.writeFileSync(p,out)
}
for(let file of fs.readdirSync('Art/Animations').filter(x=>x.endsWith('.fbx'))){
 let p='Art/Animations/'+file,b=fs.readFileSync(p),s=b.toString('latin1'),changed=false
 for(let m of s.matchAll(/[a-z]:[\\/]Users[\\/][^\0\r\n]{1,200}?sheru_motion_copy\.blend/ig)){
  if(b.readUInt32LE(m.index-4)!==m[0].length)throw Error('Unexpected FBX metadata format')
  b.write('Art/Animations/'.padEnd(m[0].length-11,'_')+'sheru.blend',m.index,m[0].length,'ascii')
  changed=true
 }
 // FBX string lengths and all node offsets remain unchanged. Empty provenance fields.
 s=b.toString('latin1')
 for(let m of s.matchAll(/Art\/Animations\/_*sheru\.blend|\/foobar\.fbx|Blender \(stable FBX IO\)(?: - [\d.]+ - [\d.]+)?|Blender Foundation/g)){
  if(b.readUInt32LE(m.index-4)!==m[0].length)continue
  b.fill(32,m.index,m.index+m[0].length);changed=true
 }
 if(changed)fs.writeFileSync(p,b)
}
for(let p of list.filter(Boolean)){
 let s=fs.readFileSync(p).toString('latin1')
 if(/(?:[A-Z]:[\\/]Users[\\/]|\/home\/|\/Users\/|OneDrive[\\/])/i.test(s)){console.error('Check private metadata in',p);process.exitCode=1}
}
