"""Run in Blender after check42. Test forearm and hand surfaces against torso surfaces."""
import json,os,sys,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
tmp=Path(os.environ['TEMP'])/'ride33'
with (tmp/'swim46.log').open('w') as log:
 for who,suffix in [('rig','')]:
  a=np.load(tmp/(who+'0.npz'));P,B,W,F=(a[k] for k in ('P','B','W','F'))
  names=['world']+list(json.loads((tmp/('guard_bones.json' if suffix else 'bones.json')).read_text()))
  ids=np.array(names)[B[np.arange(len(P)),W.argmax(1)]]
  body=np.isin(ids,['Spine','Chest','UpperChest','Hips','Head','ManeBack1','ManeBack2','LeftUpperLeg','LeftLowerLeg','RightUpperLeg','RightLowerLeg'])
  arms=np.array([any(w in n for w in ('LowerArm','Hand','Thumb','Index','Middle','Ring','Little')) for n in ids])
  def part(flag):
   verts,tri=np.unique(F[flag[F].sum(axis=1)>=2],return_inverse=True)
   tri=tri.reshape(-1,3).tolist()
   p,b,w=P[verts],B[verts],W[verts]
   def tree(m):
    T=(m[b]*w[:,:,None,None]).sum(1)
    v=np.einsum('nij,nj->ni',T[:,:3,:3],p)+T[:,:3,3]
    return BVHTree.FromPolygons(v.tolist(),tri,all_triangles=True)
   return tree
  chest,arm=part(body),part(arms)
  for name in sys.argv[sys.argv.index('--')+1:]:
   frames=np.load(tmp/(name+suffix+'.npz'))['skin']
   counts=[len(arm(m).overlap(chest(m))) for m in frames]
   print(who,name,len(counts),'frames, intersecting pairs',sum(counts),[(i,q) for i,q in enumerate(counts) if q][:10],file=log,flush=True)
