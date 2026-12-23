"""G23 delivery checks. Strip nonvisual PNG metadata from the four review renders."""
from pathlib import Path
import sys,re,subprocess,json,struct
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parents[3]
def clean(p):
 raw=p.read_bytes();out=bytearray(raw[:8]);i=8
 while i<len(raw):
  end=i+int.from_bytes(raw[i:i+4],'big')+12
  if raw[i+4:i+8] not in (b'tEXt',b'iTXt',b'zTXt',b'tIME',b'eXIf'):out.extend(raw[i:end])
  i=end
 if raw!=out:p.write_bytes(out)
def verify(name):
 assert name in ['bike_sport','car_gold_sport','fountain','palm']
 tex=root/'Art/Textures'/name;paths=[]
 def tile(file,dim,mode='RGB'):
  path=tex/(file+'.png');im=Image.open(path)
  assert im.size==dim and im.mode==mode
  paths.append(path)
  a=np.array(im)
  if file.endswith('_normal'):
   assert abs(np.linalg.norm(a.astype(float)/127.5-1,axis=2)-1).max()<.008
  return a
 if name=='palm':
  rgba=tile('Feather_leaf',(256,512),'RGBA')
  assert rgba[:,:,3].min()==0 and rgba[:,:,3].max()==255
  assert tile('Bark_rings',(256,512))[:3].min()==255
  assert (tile('Bark_rings_normal',(256,512))[:3]==[128,128,255]).all()
 else:
  dim=(2048,2048) if name=='car_gold_sport' else (1024,1024)
  for typ in ['basecolor','normal','orm']:tile(name+'_'+typ,dim)
  paths.append(tex/'uv_report.txt')
  assert paths[-1].read_text().strip().endswith('PASS')
 for view in ['three_quarter','side','front','back']+(['daylight'] if name in ('bike_sport','car_gold_sport') else []):
  path=root/'Art/Models/renders'/(name+'_'+view+'.png')
  clean(path);paths.append(path)
  assert Image.open(path).width>=1080
 return paths
if __name__=='__main__':
 paths=[]
 for n in sys.argv[1:]:
  if n.startswith('Docs/Art/') or n in ('Art/Models/palm.glb','Art/Models/palm.blend'):paths.append(root/n)
  else:paths.extend(verify(n))
 result=[]
 for p in paths:
  rel=p.relative_to(root).as_posix()
  assert not re.search(rb'(?i)(?:[a-z]:[\\/]Users[\\/]|/(?:home|Users)/|OneDrive[\\/])',p.read_bytes()),rel
  sha=subprocess.check_output(['git','hash-object','-w','--path',rel,rel],cwd=root).decode().strip()
  result.append(dict(path=rel,sha=sha,size=p.stat().st_size))
 print(json.dumps(result))
