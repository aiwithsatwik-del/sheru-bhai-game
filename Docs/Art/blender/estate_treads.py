"""Repack the three LOD1 entrance treads after estate_uv and before estate_bake. No changes to UV0."""
from pathlib import Path
import os
root=Path(__file__).resolve().parents[3]
where=root/'Art/Models/mansion/mansion_lod1.glb'
import numpy as np, json,struct
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def islands(l):
 buf=bytearray(open(root/('Art/Models/mansion/mansion_lod%d.glb'%l),'rb').read());n=struct.unpack_from('<I',buf,12)[0]
 g=json.loads(buf[20:20+n])
 def arr(idx):
  a=g['accessors'][idx];bv=g['bufferViews'][a['bufferView']]
  return np.frombuffer(buf,dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']],offset=28+n+bv.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*{'VEC2':2,'SCALAR':1}[a['type']]).reshape(a['count'],-1)
 parts=[];T=[]
 for m in g['meshes']:
  for p in m['primitives']:
   a=arr(p['attributes']['TEXCOORD_1'])
   tri=arr(p['indices']).reshape(-1,3)
   parts.append(a)
   T.append(a[tri])
 uv=np.vstack(T).astype(float)*2048
 A=abs(np.linalg.det(uv[:,1:]-uv[:,:1]))*.5
 u,i=np.unique(uv.reshape(-1,2).round(5),axis=0,return_inverse=True)
 ix=i.reshape(-1,3)
 K=coo_matrix((np.ones(len(i.ravel())),(ix.ravel(),np.roll(ix,1,1).ravel())),shape=(len(u),len(u)))
 count,ids=connected_components(K,directed=False)
 box=np.r_[np.full((count,2),1e5),np.zeros((count,2))]
 np.minimum.at(box,ids,u);np.maximum.at(box,ids+count,u)
 areas=np.bincount(ids[ix[:,0]],weights=A)
 return buf,parts,box[:count],box[count:],areas,u,ids

cache=Path(os.environ['TEMP'])/'mansion_uvdata.npz'
d=dict(np.load(cache));U=d['U']*2048
buf,parts,x,y,t,u,ids=islands(1)
assert not np.any(((U[:,:,0]>1710)&(U[:,:,0]<1916)&(U[:,:,1]>205)&(U[:,:,1]<416)))
top=214.
for h in [.15,.30,.45]:
 i=np.where((d['M']=='trim')&(d['L']==1)&(abs(d['P'].mean(1)[:,1]-h)<.0001)&(np.ptp(d['P'][:,:,0],axis=1)>13)&(np.ptp(d['P'][:,:,2],axis=1)>4))[0][0]
 j=ids[np.argmin(np.linalg.norm(u-U[i,0],axis=1))]
 delta=y[j]-x[j]
 assert 28<delta[0]<34 and 9<delta[1]<12
 scale=170/delta[0]
 def move(coords):
  inside=((coords>=x[j]-.001)&(coords<=y[j]+.001)).all(-1)
  coords[inside]=(coords[inside]-x[j])*scale+[1728,top]
  return inside
 inside=move(U)
 assert (d['L'][inside.any(1)]==1).all() and np.array_equal(inside.any(1),inside.all(1))
 print('Tread',h,'faces',inside.all(1).sum(),'width',170)
 for uv in parts:
  q=uv.astype(float)*2048
  if move(q).any():uv[:]=q/2048
 top+=delta[1]*scale+9.
assert top<421
where.write_bytes(buf);d['U']=U/2048;np.savez(cache,**d)

