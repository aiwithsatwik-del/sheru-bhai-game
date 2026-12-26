from pathlib import Path
import zipfile,os,io
from pxr import Usd,UsdGeom,UsdShade
import numpy as np
from PIL import Image
names=["Footbridge.usdz","cover.fbx","Container Wagan.zip","Office or Apartment Building.zip","Slum_Area_Village_Lowpoly.usdz","Indian_Village_Kirana_Shop__Game-Ready_3D_Asset.usdz","Indian Railway Props Pack (2).zip","(PSX) - Roadside Essentials Pack.zip","Railway Signals KS (High-Poly).zip","SkyScrapers Simple Lowpoly.zip"]
folder=Path(os.environ.get("CITY_SOURCES","QA/rail-sources"))
paths=[folder/n for n in names]

import re
root=Path("QA/railwork")
root.mkdir(exist_ok=True)
def obj(s):
 def columns(regex,n):
  seq=re.findall(regex,s,re.M)
  return np.fromstring(b' '.join(seq),sep=' ',dtype='f').reshape(-1,n)
 v=columns(rb'^v (.*)',3)
 uv=columns(rb'^vt (.*)',2)
 lines=re.findall(rb'^f (.*)',s,re.M)
 if not lines:return v,np.empty((0,3),np.int32),uv
 f=np.fromstring(re.sub(rb'/[\d/]++',b'',b' '.join(lines)),sep=' ',dtype='i').reshape(-1,3)-1
 return v,f,uv
def record(i,j,v,f,uv=None,mat=''):
 if not len(f):print('empty',i,j);return
 if uv is None or len(uv)!=len(v):uv=np.zeros((len(v),2),'f')
 assert f.min()>=0 and f.max()<len(v)
 np.savez(root/f'{i}_{j}.npz',p=v.astype('f'),faces=f.astype('i'),uv=uv.astype('f'),mat=mat)
 if i in (0,4):return
 print(i,j,len(f),np.round(v.min(0),2),np.round(v.max(0),2))
def go(i):
 p=paths[i]
 if p.suffix=='.zip':
  z=zipfile.ZipFile(p)
  for name in z.namelist():
   if name.endswith('.obj'):record(i,int(name[6:-4]),*obj(z.read(name)))
 elif i==1:
  import ufbx
  scene=ufbx.load_file(str(p))
  for j,m in enumerate(scene.meshes):
   pts=np.array(list(m.vertices))
   indices=list(m.vertex_indices);f=[]
   for face in m.faces:
    a=face.index_begin
    for k in range(1,face.num_indices-1):f.append([indices[a],indices[a+k],indices[a+k+1]])
   record(i,j,pts,np.array(f))
 else:
  s=Usd.Stage.Open(str(p)); cache=UsdGeom.XformCache(); allp=[]
  for j,a in enumerate(a for a in s.Traverse() if a.IsA(UsdGeom.Mesh)):
   m=UsdGeom.Mesh(a);P=np.array(m.GetPointsAttr().Get())
   M=np.array(cache.GetLocalToWorldTransform(a));v=(P@M[:3,:3]+M[3,:3])*.01
   mat=a.GetRelationship("material:binding").GetTargets()
   key=str(mat[0]).split('/')[-1] if mat else ''
   uvp=UsdGeom.PrimvarsAPI(m).GetPrimvar("st0")
   uv=np.array(uvp.ComputeFlattened()) if uvp else None
   f=np.array(m.GetFaceVertexIndicesAttr().Get())
   counts=np.array(m.GetFaceVertexCountsAttr().Get())
   if uv is not None and uvp.GetInterpolation()=='faceVarying':v=v[f];f=np.arange(len(f))
   if np.all(counts==3):f=f.reshape(-1,3)
   else:f=np.array([[f[a],f[a+k],f[a+k+1]] for a,n in zip(np.cumsum(counts)-counts,counts) for k in range(1,n-1)])
   if np.linalg.det(M[:3,:3])<0:f=f[:,::-1]
   record(i,j,v,f,uv,key);allp.append(v)
  v=np.concatenate(allp);print(i,len(allp),v.min(0),v.max(0))
if __name__=='__main__':
 for i in [0,2,3,4,5,6,7,8,9,1]:
  go(i)
