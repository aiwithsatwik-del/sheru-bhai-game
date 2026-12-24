"""G44. Animate the unmodified skeleton. Object transforms are separate, like HandHold."""
import perform33 as r
from perform33 import V,idx,rest,inv,tmp,data,bone,core,unit,solve,mix,ramp,bump,pi,sin,cos,X,Y,Z,pos,np,sys,json,Rotation
import csv
spec={'phone_take_out':(24,'show 10'),'phone_use':(120,'tap 24 tap 47 tap 90'),'phone_call':(120,'ear'),
 'phone_put_away':(21,'hide 14'),'keys_spin':(36,'show 7 spin 14 catch 26'),
 'case_pick_up':(30,'grip 14 lift 16'),'case_put_down':(30,'land 15 release 17')}
idle=np.load(tmp/'idle44.npy')
for k,(n,ev) in spec.items():r.add(k,n,n==120,0,ev)
def xyz(v):
 a,b,c=v;return V([-a,-c,b])
def axes(a,b):
 a=unit(a);b=unit(b-(b@a)*a)
 return np.stack([a,b,np.cross(a,b)],axis=1)
def turn(a,b,w):
 return a@Rotation.from_rotvec(Rotation.from_matrix(a.T@b).as_rotvec()*w).as_matrix()
def at(k):return rest[idx[k],:3,3]
def arm(side,target,pole):
 bone(side+'Shoulder');return solve(side+'UpperArm',side+'LowerArm',side+'Hand',target,pole)
def blendIdle(w,back):
 # Interpolate world rotations and recompute children on fixed-length segments.
 raw=r.world.copy()
 for j in range(1,len(rest)):
  k=r.names[j];p=r.parent[j]
  factor=w if k.startswith('Right') and j<47 else w*(1-back)
  if any(x in k for x in ('Proximal','Intermediate','Distal')):
   r.world[j,:3,:3]=r.world[p,:3,:3]@turn(idle[p,:3,:3].T@idle[j,:3,:3],raw[p,:3,:3].T@raw[j,:3,:3],factor)
  else:r.world[j,:3,:3]=turn(idle[j,:3,:3],raw[j,:3,:3],factor)
  r.world[j,:3,3]=mix(idle[j,:3,3],r.world[j,:3,3],w) if j==1 else (r.world[r.parent[j]]@r.rel[j])[:3,3]
def handaxes(side):
 return axes(at(side+'MiddleProximal')-at(side+'Hand'),at(side+'IndexProximal')-at(side+'LittleProximal'))
def right(basis,curl,point):
 D=basis@handaxes('Right').T
 bone('RightHand',delta=D)
 r.fingers('Right',32,0)
 for j,finger in enumerate(['Index','Middle','Ring','Little']):
  bend=0.
  for k,part in enumerate(['Proximal','Intermediate','Distal']):
   bend+=curl[k]*(1-.91*point*(j==0))
   bone('Right'+finger+part,delta=Rotation.from_rotvec(basis[:,1]*np.radians(bend)).as_matrix()@D)
def tip():
 b='LeftIndexDistal';return pos(b)+r.world[idx[b],:3,1]*data[b][2]
def orient(up,face):
 up=unit(up);face=unit(face-up*(face@up))
 return np.stack([np.cross(up,face),up,face],axis=1)
def prop(name,f,w):
 h=w[idx['RightHand']];a,b,d=(h[:3,:3]@rest[idx['RightHand'],:3,:3].T@handaxes('Right')).T
 p=-d;loc=h[:3,3]
 if name.startswith('phone'):
  up=unit(b*.97+a*.2)
  show=not ((name=='phone_take_out' and f<10) or (name=='phone_put_away' and f>=14))
  return show,loc+a*.085+p*.036+up*.035,orient(up,p)
 if name=='keys_spin':
  m=orient(a*.75+b*.65,p)
  anchor=loc+a*.105+p*.045+b*.045
  # Keyring travels with the extended index. Rotate the tag once around that pivot.
  rot=Rotation.from_rotvec(a*(2*pi*ramp(f,14,26))).as_matrix()@m
  return f>=7,anchor+(m[:,1]-rot[:,1])*.053,rot
 floor=(name=='case_pick_up' and f<=16) or (name=='case_put_down' and f>=15)
 return True,V([-.40,0,.355]) if floor else loc+a*.1+p*.035,orient(V([0.,0.,1.]),V([0.,-1.,0.]))
def pose(name,t):
 n=spec[name][0];f=n*t;ph=2*pi*t
 take=name=='phone_take_out';put=name=='phone_put_away';phone=name.startswith('phone')
 call=name=='phone_call';read=name=='phone_use'
 keys=name=='keys_spin';case=name.startswith('case');down=name=='case_put_down'
 u=t if take else 1-t if put else 1.
 fade=ramp(u,0,.36) if phone else ramp(t,0,.21) if keys else ramp(1-t if down else t,0,.22)
 out=ramp(u,.35,1) if phone else ramp(f,6,14)
 breath=sin(ph*1.0)*.58+sin(2*ph)*.42 if call or read else 0
 shift=bump(f,8,63,117) if read or call else 0
 tap=sum(bump(f,x-6,x,x+7) for x in (24,47,90)) if read else 0
 talk=bump(f,8,29,57)+.7*bump(f,63,79,113) if call else 0
 nod=bump(f,36,42,50)+bump(f,45,51,59)+.7*bump(f,89,96,107) if call else 0
 dip=(ramp(f,0,15)*(1-ramp(f,17,30)) if down else ramp(f,0,14)*(1-ramp(f,16,30))) if case else 0
 carry=(1-ramp(f,15,22) if down else ramp(f,9,16)) if case else 0
 pocket=bump(u,0,.35,1) if phone else bump(f,0,6,14) if keys else 0
 spin=bump(f,11,18,28) if keys else 0
 catch=bump(f,23,27,34) if keys else 0
 hip=V([.008-.051*dip-.031*shift-.015*pocket,.01+.154*dip+.012*shift,.953-.459*dip-.012*shift+.005*breath-.018*pocket-.011*catch])
 if case:hip[2]-=.042*(1-dip)
 twist=-6*pocket+2*shift+5*spin-6*dip
 lean=2+14*dip+4*pocket+1.1*breath+1.7*tap-3*spin
 chest=-7*pocket+6*spin-10*dip+3*shift+5*talk+3*tap
 if read or take or put:chest-=5*out
 core(hip,-3*dip,twist,lean,chest,-8*dip-2*shift-3*carry,-5*shift,breath-.8*tap+spin-catch)
 pitch=21*out+9*pocket+2*tap if phone else 23*dip+12*pocket+9*spin if not call else 0
 if call:pitch=4+7*nod-4*talk
 gaze=-9*out-4*shift if phone else -24*dip-8*carry if case else -16+7*spin
 bone('Head',delta=Z(gaze+3*breath+9*talk)@Y(-9*call-5*dip+2*breath)@X(pitch))
 bone('ManeBack1',X(-.45*lean+.46*pitch-3*nod)@Z(.36*gaze))
 errors=[]
 for side,s in r.sides:
  target=idle[idx[side+'Foot'],:3,3].copy()
  pole=V([s*(.08+.16*dip),-1.,0])
  solve(side+'UpperLeg',side+'LowerLeg',side+'Foot',target,pole)
  bone(side+'Foot',delta=idle[idx[side+'Foot'],:3,:3]@rest[idx[side+'Foot'],:3,:3].T)
  bone(side+'Toes',delta=idle[idx[side+'Toes'],:3,:3]@rest[idx[side+'Toes'],:3,:3].T)
  errors.append(np.linalg.norm(pos(side+'Foot')-target))
 point=0.
 if phone:
  basis=axes(xyz([-.75,.25,.45]),xyz([.2,.85,.38]))
  curl=[12,52,38];pole=xyz([.55,-.8,-.25])
  dst=mix(V([-.201,-.26,1.135]),xyz([.15,1.27,.36]),out)
  dst+=V([-.056*sin(out*pi),-.045*sin(out*pi),.013*breath-.012*shift-.009*tap])
  if call:
   basis=axes(V([.09,-.87,.62]),V([.20,.64,.85]))
   dst=pos('Head')+V([-.303,.022,-.088+.014*breath])
   pole=V([-1.,-.15,-.72])
 elif keys:
  basis=axes(xyz([-.12,.25,1]),xyz([-.35,1,-.2]))
  curl=[55,70,40];pole=xyz([.5,-.6,-.6])
  dst=mix(V([-.27,-.10,.96]),xyz([.30,1.12,.27]),out)
  dst+=V([-.052*spin,-.078*spin,.139*spin-.042*catch])
  basis=X(-18*spin+13*catch)@Y(24*spin-12*catch)@basis
  point=ramp(f,9,15)*(1-ramp(f,24,31))
 else:
  basis=axes(xyz([.03,-1,.06]),xyz([-.1,.06,1]))
  curl=V([68,88,50])*mix(.14,1,carry);pole=xyz([.4,0,-1])
  floor=V([-.40,0,.355])-basis[:,0]*.10+basis[:,2]*.035
  dst=mix(xyz([.36,.9,.03]),floor,dip)
  dst+=V([-.026,0,0])*sin(dip*pi)
 errors.append(arm('Right',dst,pole))
 right(basis,curl,point)
 if phone and not call:
  _,center,m=prop(name,f,r.world)
  k=out
  aim=center+m[:,2]*(.067-.061*tap)+m[:,1]*(.035+.012*breath)+m[:,0]*.013
  # Aim with the index only, keep three folded fingers clear of the display.
  D=axes(V([-.75,-.57,.29]),V([.05,.24,1.]))@handaxes('Left').T
  bone('LeftHand',delta=D);r.fingers('Left',40,0)
  for seg in ('Proximal','Intermediate','Distal'):bone('LeftIndex'+seg,delta=D)
  wrist=aim-(tip()-pos('LeftHand'))
  target=mix(V([.334,-.328,1.072]),wrist,k)+V([.022,-.058,0])*sin(pi*k)
  errors.append(arm('Left',target,V([.76,.21,-1.])))
  bone('LeftHand',delta=D);r.fingers('Left',40,0)
  for seg in ('Proximal','Intermediate','Distal'):bone('LeftIndex'+seg,delta=D)
 elif call:
  dst=V([.379+.117*talk,-.18-.193*talk,1.025+.287*talk+.032*nod])
  errors.append(arm('Left',dst,V([.8,.1,-1.])))
  bone('LeftHand',delta=axes(V([-.3,-.41,-.76+1.17*talk]),V([.05,.52,1.]))@handaxes('Left').T)
  r.fingers('Left',24-12*talk,0)
 else:
  r.arm('Left',1,3+34*dip-9*spin,16+19*dip+6*spin,15+16*dip+4*spin,0,4,22)
  errors.append(0.)
 blendIdle(fade,ramp(f,27,35) if keys else 0.)
 # Re-project the two bent knees after the idle blend, preserving the original leg twist.
 for side,s in r.sides:
  a,b,c=[side+k for k in ('UpperLeg','LowerLeg','Foot')]
  src=r.world.copy()
  solve(a,b,c,idle[idx[c],:3,3],src[idx[b],:3,3]-src[idx[a],:3,3])
  goal=r.world.copy()
  for k,v in ((a,b),(b,c)):
   j=idx[k];i=idx[v]
   d=r.aim(src[i,:3,3]-src[j,:3,3],goal[i,:3,3]-goal[j,:3,3])
   r.world[j,:3,:3]=d@src[j,:3,:3]
  for k in (c,side+'Toes'):r.world[idx[k]]=idle[idx[k]]
 return [0.,0.,*errors]
if __name__=='__main__':
 r.ground=pose
 for name in sys.argv[1:] or spec:r.make(name)
 (tmp/'spec.json').write_text(json.dumps(r.spec))

