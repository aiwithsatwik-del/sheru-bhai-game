"""G32. Append TEXCOORD_1 without resampling source data. Keep original node transforms and primitive material indices."""
from pathlib import Path
import json,sys,struct,math,os,copy,collections,itertools
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import ConvexHull
root=Path(__file__).resolve().parents[3]
name=sys.argv[1]
N={'mansion':2048,'gate_lion':1024,'wall_piece':512}[name]
out=root/'Art/Models'/name;out.mkdir(parents=True,exist_ok=True)
cache=Path(os.environ['TEMP'])/(name+'_uvdata.npz')
class Part:pass
def read(lod):
 path=Path(os.getenv('SHERU_SYNC',str(root)))/'Art/Kits'/name/f'{name}_lod{lod}.glb'
 b=path.read_bytes();n=struct.unpack_from('<I',b,12)[0]
 g=json.loads(b[20:20+n]);blob=bytearray(b[28+n:])
 def readarray(idx):
  a=g['accessors'][idx];bv=g['bufferViews'][a['bufferView']]
  assert 'byteStride' not in bv
  return np.frombuffer(blob,dtype={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']],offset=bv.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*{'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]).reshape(a['count'],-1).copy()
 parts=[]
 for node in g['nodes']:
  if 'mesh' not in node:continue
  o=Part();o.node=node;o.lod=lod;o.label=node['name'];o.mesh=g['meshes'][node['mesh']]
  assert 'matrix' not in node
  R=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()
  pos=[];material=[];o.prims=[]
  for p in o.mesh['primitives']:
   ids=readarray(p['indices']).reshape(-1,3)
   xyz=readarray(p['attributes']['POSITION'])*node.get('scale',[1]*3)
   points=(xyz@R.T+node.get('translation',[0]*3))[ids]
   # glTF axes. Each point remains in world space for AO.
   pos.extend(points);material.extend([g['materials'][p['material']]['name']]*len(ids));o.prims.append((ids,{k:readarray(v) for k,v in p['attributes'].items()}))
  o.p=np.array(pos);o.mat=np.array(material);o.uv=np.zeros((len(pos),3,2))
  e=o.p[:,1:]-o.p[:,:1];nr=np.cross(e[:,0],e[:,1])
  if np.prod(node.get('scale',[1,1,1]))<0:nr*=-1
  o.area=np.linalg.norm(nr,axis=1)*.5;o.normal=nr/np.maximum(2*o.area[:,None],1e-12)
  parts.append(o)
 return g,blob,parts
def emit(g,blob,parts,lod):
 def accessor(a,kind,typ=5126):
  while len(blob)%4:blob.append(0)
  z=a.astype('<f4' if typ==5126 else '<u2').tobytes()
  g['bufferViews'].append(dict(buffer=0,byteLength=len(z),byteOffset=len(blob),target=34962 if typ==5126 else 34963))
  d=dict(bufferView=len(g['bufferViews'])-1,componentType=typ,count=len(a),type=kind)
  if kind=='VEC3':d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  if kind=='VEC2':d['name']='UV_bake'
  g['accessors'].append(d);blob.extend(z)
  return len(g['accessors'])-1
 meshes=[]
 for o in parts:
  m=copy.deepcopy(o.mesh);m['name']=o.label;m['extras']={'uv_names':['UVMap','UV_bake']}
  o.node['mesh']=len(meshes);meshes.append(m);start=0
  for p,(ids,attributes) in zip(m['primitives'],o.prims):
   uv=o.uv[start:start+len(ids)].reshape(-1,2);start+=len(ids)
   pairs=np.column_stack([ids.ravel(),uv.round(8)])
   _,idx,inv=np.unique(pairs,axis=0,return_index=True,return_inverse=True)
   new=ids.ravel()[idx]
   for k,a in attributes.items():
    if k=='TEXCOORD_1':continue  # G41 supersedes the temporarily carried shadows
    assert a.dtype==np.float32,(k,a.dtype)
    ref=g['accessors'][p['attributes'][k]]
    p['attributes'][k]=accessor(a[new],ref['type'])
    assert np.array_equal(a[new][inv.ravel()],a[ids.ravel()])
   p['attributes']['TEXCOORD_1']=accessor(uv[idx],'VEC2')
   p['indices']=accessor(inv.ravel(),'SCALAR',5123)
 g['meshes']=meshes
 while len(blob)%4:blob.append(0)
 g['buffers'][0]['byteLength']=len(blob)
 js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
 header=struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(blob),len(js),b'JSON')
 (out/f'{name}_lod{lod}.glb').write_bytes(header+js+struct.pack('<I4s',len(blob),b'BIN\0')+blob)
def split(o):
 # Rigid unfolding, with a separating-axis check at each added triangle.
 edges=collections.defaultdict(list)
 vertexids=np.unique(o.p.reshape(-1,3).round(6),axis=0,return_inverse=True)[1].reshape(-1,3)
 for i,ids in enumerate(vertexids):
  for j in range(3):edges[tuple(sorted([ids[j],ids[j-1]]))].append((i,j))
 unseen=set(range(len(o.p)))
 for start in np.argsort(-o.area):
  if start not in unseen:continue
  x,y,z=o.p[start]
  u=(y-x)/max(1e-12,np.linalg.norm(y-x));v=np.cross(o.normal[start],u)
  coords={start:np.stack([(o.p[start]-x)@u,(o.p[start]-x)@v],1)}
  unseen.remove(start);todo=[start]
  for i in todo:
   if len(coords)>=96:break
   for j in range(3):
    ids=vertexids[i];edge=edges[tuple(sorted([ids[j],ids[j-1]]))]
    if len(edge)!=2:continue
    k,l=edge[1] if edge[0][0]==i else edge[0]
    if k not in unseen or o.area[k]<1e-12:continue
    if o.mat[k]!=o.mat[i]:continue
    if o.normal[i]@o.normal[k]<.75 and not ('lion' in o.mat[i] or o.label.split('.')[0] in ('gold','trims','windows','plants','cornice','band','railing','column','plinth','sign_letters','gate_leaf')):continue
    c=coords[i];a,b=c[j],c[j-1]
    if vertexids[k,l]!=ids[j]:a,b=b,a
    d=b-a;L=np.linalg.norm(d)
    if L<1e-9:continue
    d/=L;t=np.array([-d[1],d[0]])
    if t@(c[(j+1)%3]-a)>0:t=-t
    w=o.p[k,(l+1)%3]-o.p[k,l]
    xx=w@(o.p[k,l-1]-o.p[k,l])/L
    f=np.empty((3,2));f[l]=a;f[l-1]=b;f[(l+1)%3]=a+xx*d+t*(2*o.area[k]/L)
    if len(coords)>1:
     old=np.array([val for key,val in coords.items() if key!=i])
     sub=old[((old.max(1)-f.min(0)>1e-8)&(f.max(0)-old.min(1)>1e-8)).all(1)]
     if len(sub):
      def separate(one,two):
       delta=one-np.roll(one,1,axis=1)
       axis=np.stack([delta[:,:,1],-delta[:,:,0]],1)
       M=one@axis;K=two@axis
       return ((M.max(1)-K.min(1)<=1e-10)|(K.max(1)-M.min(1)<=1e-10)).any(1)
      if not (separate(sub,f[None])|separate(f[None],sub)).all():continue
    coords[k]=f;todo.append(k);unseen.remove(k)
  c=Part();c.ids=np.array(list(coords));c.o=o;c.size=o.area[c.ids].sum()
  xy=np.array(list(coords.values())).reshape(-1,2)
  try:
   hull=xy[ConvexHull(xy).vertices];e=hull-np.roll(hull,1,axis=0);e/=np.linalg.norm(e,axis=1)[:,None]
   R=np.stack([e,np.stack([-e[:,1],e[:,0]],1)],axis=2)
   dims=np.ptp(hull@R,axis=1);pick=np.argmin(dims.prod(1))
   xy=xy@R[pick]
  except Exception:pass
  xy-=xy.min(0)
  if np.ptp(xy[:,1])>np.ptp(xy[:,0]):xy=np.stack([xy[:,1],xy[:,0].max()-xy[:,0]],1)
  # The paired gate leaf has a negative X transform. Restore UV winding without sharing texels.
  if np.prod(o.node.get('scale',[1]*3))<0:xy[:,0]=xy[:,0].max()-xy[:,0]
  c.xy=xy.reshape(-1,3,2);c.dims=xy.max(0)
  yield c
def charts(data):
 allcharts=[];match={}
 for lod,(_,_,parts) in enumerate(data):
  for o in parts:
   for c in split(o):
    pts=o.p[c.ids].reshape(-1,3).round(5)
    key=(o.label,tuple(sorted(map(tuple,pts))))
    c.lods=[lod];c.copy=None
    if lod and key in match:
     other=match.pop(key)
     order=np.lexsort(pts.T)
     old=other.o.p[other.ids].reshape(-1,3).round(5);oldorder=np.lexsort(old.T)
     if len(np.unique(old,axis=0))==len(old) or np.array_equal(old,pts):
      if np.array_equal(old,pts):order=oldorder=np.arange(len(old))
      c.xy.reshape(-1,2)[order]=other.xy.reshape(-1,2)[oldorder]
      other.copy=c;other.lods.append(lod);continue
     # Match the same triangulated faces even if the exporter permuted the corners.
     def fkey(p):return tuple(sorted(map(tuple,p)))
     table={fkey(t):j for j,t in enumerate(old.reshape(-1,3,3))}
     if all(fkey(t) in table for t in pts.reshape(-1,3,3)):
      for j,t in enumerate(pts.reshape(-1,3,3)):
       k=table[fkey(t)];a=old.reshape(-1,3,3)[k]
       for vi,p in enumerate(t):c.xy[j,vi]=other.xy[k,np.argmin(np.linalg.norm(a-p,axis=1))]
      other.copy=c;other.lods.append(lod);continue
    if not lod:match[key]=c
    allcharts.append(c)
 # LOD1 removes bevels. Match the broad faces by world plane and surface,
 # preserving each island's aspect and keeping the two gate leaves independent.
 if name in ('mansion','gate_lion','wall_piece'):
  def rect(c):
   return c.size>.045 and c.size/np.prod(c.dims)>.989 and len(c.ids)==2
  bases=[c for c in allcharts if c.lods==[0] and rect(c)]
  for c in list(allcharts):
   if c.lods!=[1] or not rect(c):continue
   pts=c.o.p[c.ids];normal=c.o.normal[c.ids[0]]
   for old in bases:
    if old.copy or old.o.label!=c.o.label or old.o.mat[old.ids[0]]!=c.o.mat[c.ids[0]]:continue
    orig=old.o.p[old.ids]
    if normal@old.o.normal[old.ids[0]]<.9999:continue
    if np.max(abs(c.dims/old.dims-1))>.17:continue
    if np.linalg.norm(pts.mean((0,1))-orig.mean((0,1)))>.08:continue
    project=np.linalg.lstsq(orig[0,1:]-orig[0,0],old.xy[0,1:]-old.xy[0,0],rcond=None)[0]
    uv=pts@project
    uv-=uv.min((0,1))
    dims=uv.max((0,1));scale=(old.dims/dims).min()
    if scale<.84:continue
    c.xy=uv*scale+(old.dims-dims*scale)/2
    old.copy=c;old.lods.append(1);allcharts.remove(c);break
 print('charts',len(allcharts),'shared',sum(len(c.lods)==2 for c in allcharts),'areas',[round(sum(c.size for c in allcharts if l in c.lods),2) for l in (0,1)],flush=True)
 return allcharts
def pack(cs):
 for c in cs:
  pts=c.o.p[c.ids].reshape(-1,3);x,y,z=pts.mean(0)
  kind=c.o.label.split('.')[0]
  if name=='mansion':
   w=(1.48 if abs(x)<7 and z>=1.9 else 1.04 if z>=-.2 else .62 if z>-15 else .49)
   if kind.startswith('door'):w=1.8
   if c.dims[0]>32:w=.36
  else:w=1.22 if z>=0 else .78
  if len(c.lods)==1:w*=.64
  if 'lion' in c.o.mat[c.ids[0]]:w*=.93
  c.density=w
 A=np.array([c.size for c in cs]);D=np.array([c.dims for c in cs]);weights=np.array([c.density for c in cs])
 flags=np.array([[l in c.lods for c in cs] for l in range(2)])
 B=N-1
 gap=8.02 if name=="mansion" else 4.1
 def trial(scale):
  boxes=D*scale[:,None]+gap if name=='mansion' else np.ceil(D*scale[:,None]+gap).astype(int)
  if np.max(boxes)>B:return
  shelves=[];remaining=B;loc=[None]*len(cs)
  # Place by short dimension first. Re-use the tightest existing shelf.
  for idx in np.lexsort((-boxes[:,0],-boxes[:,1])):
   w,h=boxes[idx]
   pick=None;best=B*3
   for row in shelves:
    if w<=row[0]:
     cost=row[0]-w+(row[1]-h)*2
     if cost<best:pick=row;best=cost
   if not pick:
    if remaining<h:return
    pick=[B,h,B-remaining];shelves.append(pick);remaining-=h
   loc[idx]=(B-pick[0]+gap*.5+.48,pick[2]+gap*.5+.48);pick[0]-=w
  return loc
 best=None
 for boost in ([4.,6.,9.,12.,18.,25.,35.,50.] if name=='mansion' else [1,1.7,3.,5.,9.,14.,22.,35.]):
  density=weights.copy()
  density[flags.all(0)&(D[:,1]>.12)&(A/np.prod(np.maximum(D,.00001),1)>.96)]*=boost
  if name=='mansion':
   columns=np.array([c.o.mat[c.ids[0]]=='trim' and c.dims[0]>.39 and c.dims[1]>.05 for c in cs])
   density[columns]=np.maximum(density[columns],weights[columns]*min(3.,boost*.36))
  density=np.minimum(density, (18 if name=='mansion' else 6)/np.maximum(D[:,0],.001)*boost)
  lo,hi=0,N/(D*density[:,None]).max()
  for _ in range(15):
   mid=(lo+hi)*.5
   loc=trial(mid*density)
   if loc is None:hi=mid
   else:
    lo=mid;score=(flags@(A*(mid*density)**2))/N**2
    if best is None or score.min()>best[0]:best=(score.min(),mid*density,loc,score)
  print('pack',boost,best[3] if best else None,flush=True)
  if best and best[0]>.67:break
 if best is None:raise RuntimeError('No space for margins')
 for idx,c in enumerate(cs):
  for child in ([c,c.copy] if c.copy else [c]):
   child.o.uv[child.ids]=(child.xy*best[1][idx]+best[2][idx])/N
def main():
 data=[read(i) for i in (0,1)]
 cs=charts(data);pack(cs)
 for lod,(g,blob,parts) in enumerate(data):emit(g,blob,parts,lod)
 np.savez(cache,P=np.concatenate([c.o.p[c.ids] for c in cs]),U=np.concatenate([c.o.uv[c.ids] for c in cs]),M=np.concatenate([c.o.mat[c.ids] for c in cs]),normal=np.concatenate([c.o.normal[c.ids] for c in cs]),L=np.concatenate([np.full(len(c.ids),c.o.lod) for c in cs]))
if __name__=='__main__':main()
