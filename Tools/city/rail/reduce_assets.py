from geo import *
def weld(v,f,step=.0001):
 _,ix,rev=np.unique(np.rint(v/step).astype('i'),axis=0,return_index=True,return_inverse=True)
 f=rev.ravel()[f].astype('i')
 v=v[ix]
 t=v[f]
 valid=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)>1e-8
 f=f[valid]
 _,ix=np.unique(np.sort(f,1),axis=0,return_index=True)
 return v,f[np.sort(ix)]
def reduce(v,f,budget):
 if len(f)<=budget:return v,f
 p,t=qem.simplify(v.astype('d'),f.astype('i'),target_count=int(budget),agg=7.)
 if len(t)>budget*1.35:
  # Keep complete connected parts where collapse is constrained by thin boundaries.
  from scipy.sparse import coo_matrix
  from scipy.sparse.csgraph import connected_components
  a=coo_matrix((np.ones(t.size),(t.ravel(),np.roll(t,1,axis=1).ravel())),shape=(len(p),len(p)))
  _,labels=connected_components(a,directed=False)
  areas=np.linalg.norm(np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]),axis=1)
  totals=np.bincount(labels[t[:,0]],areas)
  nn=np.bincount(labels[t[:,0]])
  order=np.argsort(-totals/np.sqrt(nn+1))
  keep=order[:max(1,1+np.searchsorted(np.cumsum(nn[order]),budget))]
  t=t[np.isin(labels[t[:,0]],keep)]
 return weld(p,t)
def prune(v,f):
 ix,inv=np.unique(f.ravel(),return_inverse=True)
 return v[ix],inv.reshape(-1,3).astype('i')
def run(i):
 p,f,uv,tag=get(i)
 if i==7:
  t=p[f]
  f=f[(np.ptp(t[:,:,0],axis=1)<17)&(np.ptp(t[:,:,2],axis=1)<14)]
 if i==1:p*=14
 if i==3:p*=1.35
 if i in (0,4,5):np.savez(root/f'mat{i}.npz',uv=uv[f],tag=tag,p=p[f])
 v,tri=weld(p,f)
 print('source',ids[i],len(f),len(tri),flush=True)
 budgets=[(5600,2300,620),(976,420,144),(4500,1540,360),(10500,3550,1100),(12500,6200,2300),(815,440,152),(19000,7500,1950),(9600,4130,1400),(19000,7600,2360),(17300,8300,3590)]
 for k,b in enumerate(budgets[i]):
  if i in [4,5] and k==0:a,t=v,tri
  else:a,t=reduce(v,tri,b)
  a,t=prune(a,t)
  np.savez(root/f'l{i}_{k}.npz',v=a,f=t)
  print('out',i,k,len(t),np.round(np.ptp(a,axis=0),1),flush=True)
  v,tri=a,t
if __name__=='__main__':
 for i in [0,1,2,3,4,5,7,9,6,8]:run(i)
