"""Validate 30 Hz G42 tracks on Sheru and the larger guard. Use each rig's rest matrices."""
from fight42 import *
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
guard=json.loads((tmp/'guard_bones.json').read_text())
gn=['world']+list(guard);gi={k:i for i,k in enumerate(gn)}
gr=np.array([np.eye(4)]+[v[1] for v in guard.values()])
gp=[0]+[gi.get(v[0],0) for v in guard.values()]
grel=np.linalg.inv(gr[gp])@gr
def retarget(d):
 q=d['rot'][:,[idx[k] for k in gn]]
 w=np.tile(grel,(len(q),1,1,1))
 w[:,:,:3,:3]=grel[:,:3,:3]@Rotation.from_quat(q.reshape(-1,4),scalar_first=True).as_matrix().reshape(q.shape[:2]+(3,3))
 w[:,1,:3,3]+=d['loc']@gr[1,:3,:3].T*.846
 for j in range(1,len(gn)):w[:,j]=w[:,gp[j]]@w[:,j]
 return w@np.linalg.inv(gr)
def skin(a,m):
 out=np.zeros(a[0].shape)
 for j in range(a[1].shape[1]):
  ids=a[2][:,j]>0
  part=m[a[1][ids,j],:3]
  out[ids]+=(np.einsum('nij,nj->ni',part[:,:,:3],a[0][ids])+part[:,:,3])*a[2][ids,j,None]
 return out
def unpack(d,names):
 a=[d[k] for k in ['P','B','W']]
 ids=np.array(names)[a[1][np.arange(len(a[0])),a[2].argmax(1)]]
 body=np.isin(ids,['Spine','Chest','UpperChest'])
 arms=np.array([any(w in n for w in ('LowerArm','Hand','Thumb','Index','Middle','Ring','Little')) for n in ids])
 return a,body,arms
A=unpack(r.boots,r.names);B=unpack(np.load(tmp/'guard0.npz'),gn)
idle=np.load(tmp/'fight_idle.npz')['W'][0]
def check(name):
 d=np.load(tmp/(name+'.npz'));W=d['W'];guard_skin=retarget(d)
 np.savez(tmp/(name+'_guard.npz'),skin=guard_skin,meta=d['meta'])
 if name in attacks:assert np.max(abs(W[[0,-1]]-idle))<1e-6
 if r.spec[name][1]:assert np.array_equal(W[0],W[-1])
 if name=='dizzy_sit':assert np.max(abs(W[24]-W[-1]))<1e-6
 if name=='get_up':assert np.max(abs(W[0]-np.load(tmp/'dizzy_sit.npz')['W'][-1]))<1e-6
 if name=='get_up':assert np.max(abs(W[-1]-idle))<1e-6
 # Detect sliding between consecutive planted samples at the ball of the foot.
 worst=0
 for side,s in sides:
  track=W[:,idx[side+'Toes'],:3,3].copy()
  if '_step_' in name:track[:,:2]+=np.arange(len(W))[:,None]*np.array(steps[name[11:]])*1.6/30
  a=A[0]
  use=np.isin(a[1],[idx[side+'Foot'],idx[side+'Toes']])
  mask=(a[2]*use).sum(axis=1)>.48
  pts=[q[mask] for q in a]
  down=np.array([skin(pts,m)[:,2].min()<.001 for m in d['skin']])
  delta=np.linalg.norm(np.diff(track[:,:2],axis=0),axis=1)
  worst=max(worst,delta[down[1:]&down[:-1]].max(initial=0))
 gaps=[];floor=[]
 for who,(a,body,arms),M in [('Sheru',A,d['skin']),('Guard',B,guard_skin)]:
  mins=[]
  for m in M:
   v=skin(a,m)
   if who=='Sheru':floor.append(v[:,2].min())
   mins.append(cKDTree(v[body]).query(v[arms],distance_upper_bound=.17)[0].min())
  gaps.append(f'{who} {min(mins)*1000:.1f} at {np.argmin(mins)}')
 print(name, 'support drift mm/frame',round(float(worst*1000),3),'floor mm',np.round([min(floor)*1000,max(floor)*1000],1), 'closest arm and torso vertices mm',*gaps,flush=True)
if __name__=='__main__':
 for k in sys.argv[1:] or clips:check(k)

