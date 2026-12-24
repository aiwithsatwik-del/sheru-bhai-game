"""Write the held-prop Unity-local tracks and validate hand, floor and transition constraints."""
from hold44 import *
root=r.Path(__file__).resolve().parents[3]/'Art/Animations'
worlds={name:np.load(tmp/(name+'.npz'))['W'] for name in spec}
basis=V([[-1.,0,0],[0,0,1],[0,-1,0]])
with (root/'hand_props.csv').open('w',newline='') as fd,(root/'review/holds.txt').open('w') as log:
 writer=csv.writer(fd);writer.writerow('clip frame item visible x y z qx qy qz qw'.split())
 def note(*a):print(*a,file=log);print(*a)
 for name,W in worlds.items():
  last=None
  feet=[idx[s+t] for s,_ in r.sides for t in ['Foot','Toes']]
  drift=abs(W[:,feet][:,:,:3,3]-idle[feet,:3,3]).max()*1000
  assert drift<.02
  item=name.split('_')[0]
  clearance=[];taps=[]
  for f,w in enumerate(W):
   visible,c,m=prop(name,f,w)
   q=Rotation.from_matrix(basis@m@np.diag([-1,1,1])).as_quat()
   if last is not None and q@last<0:q=-q
   last=q
   writer.writerow([name,f,item,int(visible)]+[f'{v:.7f}' for v in (*list(basis@c),*list(q))])
   if item=='case':
    clearance.append(c[2]-.355)
    if (name.endswith('up') and f in (14,15,16)) or (name.endswith('down') and f in (15,16,17)):
     assert np.linalg.norm(w[idx['RightHand'],:3,3]+(w[idx['RightHand'],:3,:3]@rest[idx['RightHand'],:3,:3].T@handaxes('Right'))@V([.1,0,-.035])-c)<.0001
   if name=='phone_use' and f in (24,47,90):
    r.world=w;local=(tip()-c)@m
    assert abs(local[0])<.038 and abs(local[1])<.084 and abs(local[2]-.006)<.0001
    taps.append(f)
  note(name,len(W),'samples, planted ankle and toe drift mm',round(drift,4))
  if taps:note('  left index on display at frames',*taps)
  if clearance:
   assert min(clearance)>-.0001
   note('  case minimum floor clearance mm',round(1000*min(clearance),4))
  if spec[name][0]==120:assert np.array_equal(W[0],W[-1])
 for name,start,end in [('phone_take_out',idle,worlds['phone_use'][0]),('phone_put_away',worlds['phone_use'][-1],idle),('case_pick_up',idle,worlds['case_put_down'][0]),('case_put_down',worlds['case_pick_up'][-1],idle),('keys_spin',idle,None)]:
  W=worlds[name]
  delta=max(abs(W[0]-start).max(),abs(W[-1]-end).max() if end is not None else 0.)
  assert delta<.00001,(name,delta)
  note(name,'join matrix error',round(delta,7))
 note('Case body 0.090 x 0.310 x 0.440 m. Grip 0.200 m above centre.')
 note('Keys finish in the right hand. The call loop starts at the ear. Crossfade from the reading loop.')

