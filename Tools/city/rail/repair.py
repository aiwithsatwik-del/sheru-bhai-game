from reduce_assets import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def box(v,rot=True):
 if rot:
  _,axis=np.linalg.eigh(np.cov(v.T))
  if np.linalg.det(axis)<0:axis[:,0]*=-1
 else:axis=np.eye(3)
 rr=v@axis;size=rr.max(0)-rr.min(0)
 pts=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]])
 corners=(rr.min(0)+pts*np.maximum(.014,size))@axis.T
 return corners,np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])
def components(p,f):
 a=coo_matrix((np.ones(f.size),(f.ravel(),np.roll(f,1,axis=1).ravel())),shape=(len(p),len(p)))
 _,labels=connected_components(a,directed=False)
 k=labels[f[:,0]];idx=k.argsort();splits=np.flatnonzero(np.diff(k[idx]))+1
 for ff in np.split(f[idx],splits):
  v,t=prune(p,ff)
  size=np.sort(np.ptp(v,0))
  yield size[2]*(size[1]+.05),v,t
def write(i,k,arr):
 p=[];f=[];n=0
 for verts,faces in arr:
  p.append(verts);f.append(faces+n);n+=len(verts)
 v=np.concatenate(p);t=np.concatenate(f)
 print(i,k,len(t),np.round(np.ptp(v,axis=0),2),flush=True)
 np.savez(root/f'l{i}_{k}.npz',v=v.astype('f'),f=t.astype('i'))
def optimize(i):
 p,f,*_=get(i);p,f=weld(p,f)
 parts=sorted(components(p,f),key=lambda a:-a[0])
 print(i,len(parts),[(round(float(s),2),len(t)) for s,v,t in parts[:5]],flush=True)
 for k,goal in enumerate({0:[7400,3800,1800],4:[14700,9800,5000],5:[815,660,450],6:[20500,9100,4500],8:[20200,9500,4400]}[i]):
  if i in (4,5) and k==0:continue
  arr=[];count=0
  for a,v,t in parts:
   if count>=goal:break
   if len(t)>16 and i not in (4,5):
    slim=np.sort(np.ptp(v,0))
    target=round(np.clip(np.sqrt(a)*[35,18,8][k],12,[1200,550,200][k]))
    if slim[-1]>30*slim[-2] or target<18:v,t=box(v)
    elif len(t)>target:
     vv,ff=reduce(v,t,target)
     if len(ff)<3 or np.any(np.ptp(vv,0)+.08<np.ptp(v,0)*.90):
      if len(t)>220:v,t=box(v)
     else:v,t=vv,ff
   arr.append((v,t));count+=len(t)
  write(i,k,arr)
def bridge():
 # Central deck crosses two tracks. Fit flights and landings to the supplied endpoints.
 for k in [0,1,2]:
  groups=[]
  def beam(a,b,w,h):
   d=np.subtract(b,a)
   axis=unit(d);side=unit(np.cross(axis,[0,1,0]))
   if np.linalg.norm(side)<.1:side=np.array([1,0,0])
   up=np.cross(side,axis)
   v,t=box(np.array([[-w/2,-np.linalg.norm(d)*.5,-h/2],[w/2,np.linalg.norm(d)*.5,h/2]]),False)
   groups.append((v@np.stack([side,axis,up])+(np.array(a)+b)*.5,t))
  beam([0,4.84,-10],[0,4.84,10],1.46,.32)
  for side in [-1,1]:
   for z in [3.4,9.33]:beam([0,0,side*z],[0,4.8,side*z],.41,.41)
   z=side*9.33
   end=7.55*side
   beam([side*.7,4.87,z],[end,.07,z],1.32,.21)
   if k<2:
    for j in range(26):
     x=(.7+j*6.85/26)*side;y=4.96-j*4.8/26
     beam([x,y,z],[x+.274*side,y,z],1.35,.112)
   for rail in [-.65,.65]:
    for h in ([.34,.65,.96] if k==0 else [.96]):
     beam([side*.7,5+h,z+rail],[end,.2+h,z+rail],.05,.05)
    for j in range(0,27,3 if k==0 else 6):
     x=side*(.7+j*6.85/26);y=5-j*4.8/26
     beam([x,y,z+rail],[x,y+.98,z+rail],.045,.045)
   for y in ([5.34,5.65,5.96] if k==0 else [5.96]):
    beam([side*.68,y,-8.64],[side*.68,y,8.64],.045,.05)
   for zz in np.linspace(-8.64,8.64,14 if k<2 else 6):beam([side*.68,5,zz],[side*.68,5.96,zz],.043,.043)
  write(0,k,groups)
if __name__=='__main__':
 bridge()
 for i in [5,4,8,6]:optimize(i)
