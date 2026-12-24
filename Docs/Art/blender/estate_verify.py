"""Compare the shipped GLB corner streams to the read-only kit, including UV0 and node transforms."""
from pathlib import Path
import json,struct,sys,os
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[3]/'Art'
def load(path):
 b=path.read_bytes()
 n=struct.unpack_from('<I',b,12)[0]
 doc=json.loads(b[20:20+n])
 def read(i):
  a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
  assert 'byteStride' not in v
  return np.frombuffer(b,dtype={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],count=a['count']*{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']],offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
 return doc,read
for name in sys.argv[1:]:
 size={'mansion':2048,'gate_lion':1024,'wall_piece':512}[name]
 im=Image.open(root/'Textures'/name/(name+'_bake.png'))
 assert im.size==(size,size) and im.mode=='RGB' and not any(k in im.info for k in ('gamma','srgb','icc_profile'))
 for lod in (0,1):
  file=Path(name)/f'{name}_lod{lod}.glb'
  a,old=load((Path(os.environ['SHERU_SYNC'])/'Art' if os.getenv('SHERU_SYNC') else root)/'Kits'/file);b,new=load(root/'Models'/file)
  assert a['materials']==b['materials'] and len(a['nodes'])==len(b['nodes'])
  seen=set();count=0
  for x,y in zip(a['nodes'],b['nodes']):
   assert {k:v for k,v in x.items() if k!='mesh'}=={k:v for k,v in y.items() if k!='mesh'}
   if 'mesh' not in x:continue
   assert y['mesh'] not in seen
   seen.add(y['mesh'])
   pa=a['meshes'][x['mesh']]['primitives'];pb=b['meshes'][y['mesh']]['primitives']
   assert len(pa)==len(pb)
   for p,q in zip(pa,pb):
    assert p['material']==q['material']
    i=old(p['indices']).flatten();j=new(q['indices']).flatten()
    for key,idx in p['attributes'].items():
     if key=='TEXCOORD_1':continue  # The previous bake is the channel being replaced.
     assert np.array_equal(old(idx)[i],new(q['attributes'][key])[j]),(file,x['name'],key)
    uv=q['attributes']['TEXCOORD_1']
    assert b['accessors'][uv]['name']=='UV_bake'
    corners=new(uv)[j].reshape(-1,3,2)
    assert np.isfinite(corners).all() and corners.min()>=0 and corners.max()<=1
    count+=len(corners)
  print(file.name,len(seen),'single-user meshes,',count,'triangles. Kit corners, UV0, materials and node transforms match. RGB',size,'PASS')
