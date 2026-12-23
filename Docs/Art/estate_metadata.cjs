// Lossless removal of Blender text chunks, comments and source paths. Keep pixel data intact.
const fs=require('fs'),cp=require('child_process')
const dirs=process.argv.slice(2).map(x=>'Art/Models/'+x)
for(let dir of dirs)for(let f of fs.readdirSync(dir)){
 if(!/\.(jpg|png)$/.test(f))continue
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

