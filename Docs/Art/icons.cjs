const sharp=require('sharp'),{paths,icon}=require('../../Art/UI/icons.js')
;(async()=>{for(const k of Object.keys(paths))await sharp(Buffer.from(icon(k,'white').replace('<svg ','<svg width="256" height="256" '))).png().toFile('Art/Icons/icon_'+k+'.png')
console.log(Object.keys(paths).length,'symbols')})()
