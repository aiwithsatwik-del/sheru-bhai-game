"""Measure boot heights, swept segment hits and stance travel using the rendered LOD0 skin."""
from perform33 import *
from embreex.rtcore_scene import EmbreeScene
from embreex.mesh_construction import TriangleMesh
d=np.load(tmp/'rig0.npz');b=d['B'];w=d['W'];v=d['P'];f=d['F']
edges=np.unique(np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
boneid=b[np.arange(len(w)),w.argmax(1)]
groups=np.array([names[i].replace('Left','').replace('Right','') for i in boneid])
def skin(m):
 p=np.zeros_like(v)
 for j in range(4):
  a=m[b[:,j]];p+=w[:,j,None]*(np.einsum('nij,nj->ni',a[:,:3,:3],v)+a[:,:3,3])
 return p
bike=[]
for file in json.loads((tmp/'bike.json').read_text()):
 g=np.load(tmp/file);bike.append(g['P'][g['F']]-[0,.19,0])
tri=np.concatenate(bike)
sc=EmbreeScene();mesh=TriangleMesh(sc,np.ascontiguousarray(tri,np.float32))
def hits(pts):
 ids=edges[(pts[edges[:,0],2]<1.21)&(pts[edges[:,1],2]>.13)]
 origin=pts[ids[:,0]];dir=pts[ids[:,1]]-origin
 t=sc.run(np.ascontiguousarray(origin,'f'),np.ascontiguousarray(dir,'f'),query='DISTANCE')
 return ids[(t>0)&(t<1)]
def audit(name):
 d=np.load(tmp/(name+'.npz'));ride=name.startswith('bike_')
 lows=[];hit=[];types=collections.Counter()
 for i,m in enumerate(d['skin']):
  p=skin(m);lows.append([p[(v[:,0]*s>0)&(v[:,2]<.17),2].min() for s in (1,-1)])
  if ride:
   h=hits(p);hit.append(len(h));types.update(groups[h[:,0]])
   if i in (0,30,42) and name in ('bike_ride','bike_get_on'):
    for k in np.unique(groups[h[:,0]]):
     sub=h[groups[h[:,0]]==k];print(i,k,len(sub),np.round(p[sub[:,0]].mean(0),3))
  elif name in ('walk','sprint','run') and i%2==0:pass
 print(name,'min',np.round(np.min(lows,0),3),'air',sum(min(x)>.01 for x in lows),('hits '+str((min(hit),max(hit),types.most_common(6))) if ride else ''))
 if name in ('walk','run','sprint'):print('left sole mm',np.round(np.array(lows)[:,0]*1000).astype(int))
if __name__=='__main__':
 import collections
 for k in sys.argv[1:] or spec:audit(k)
