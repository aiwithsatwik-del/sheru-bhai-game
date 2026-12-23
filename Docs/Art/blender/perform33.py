"""Sheru 30 Hz performance tracks. Rig space is Blender metres, forward -Y.
Solve contacts in world space, then convert to local rotations without editing the rest skeleton.
"""
from pathlib import Path
import os,json,sys,numpy as np
from math import pi,cos,sin,radians,sqrt
from scipy.spatial.transform import Rotation
from scipy.interpolate import PchipInterpolator
from functools import lru_cache
tmp=Path(os.environ['TEMP'])/'ride33'
data=json.loads((tmp/'bones.json').read_text())
names=['world']+list(data);idx={k:i for i,k in enumerate(names)}
rest=np.array([np.eye(4)]+[v[1] for v in data.values()]);inv=np.linalg.inv(rest)
parent=[0]+[idx.get(v[0],0) for v in data.values()]
rel=inv[parent]@rest
V=np.array
def X(a):
 c,s=cos(radians(a)),sin(radians(a));return V([[1,0,0],[0,c,-s],[0,s,c]])
def Y(a):
 c,s=cos(radians(a)),sin(radians(a));return V([[c,0,s],[0,1,0],[-s,0,c]])
def Z(a):
 c,s=cos(radians(a)),sin(radians(a));return V([[c,-s,0],[s,c,0],[0,0,1]])
def unit(a):return a/max(np.linalg.norm(a),1e-8)
def aim(a,b):
 a=unit(a);b=unit(b);x,y,z=np.cross(a,b);k=V([[0,-z,y],[z,0,-x],[-y,x,0]])
 return np.eye(3)+k+(k@k)/max(1.e-8,1+a@b)
def sat(x):return max(0,min(x,1))
def ease(x):
 t=sat(x);return t*t*(3-2*t)
def ramp(x,a,b):return ease((x-a)/(b-a))
def bump(x,a,b,c):return ramp(x,a,b)*ramp(x,c,b)
def mix(a,b,w):return (1-w)*a+w*b
@lru_cache(None)
def curve(keys):return PchipInterpolator(*zip(*keys))
def key(t,*keys):return float(curve(keys)(t))
sides=(('Left',1),('Right',-1))
def pos(k):return world[idx[k],:3,3]
def bone(k,local=None,delta=None,loc=None):
 i=idx[k];m=world[parent[i]]@rel[i]
 if delta is not None:m[:3,:3]=delta@rest[i,:3,:3]
 if local is not None:m[:3,:3]=m[:3,:3]@local
 if loc is not None:m[:3,3]=loc
 world[i]=m
def solve(a,b,c,target,pole):
 bone(a);start=pos(a);d=target-start
 la,lb=data[a][2],data[b][2];dist=min(la+lb-.0016,max(abs(la-lb)+.002,np.linalg.norm(d)))
 axis=unit(d);pv=unit(pole-axis*(pole@axis))
 length=(la*la-lb*lb+dist*dist)/(2*dist)
 mid=start+axis*length+pv*sqrt(max(0,la*la-length*length))
 end=start+axis*dist
 # Preserve rest roll with a common twist around the limb's bend axis.
 for k,j,w in [(a,b,mid-start),(b,c,end-mid)]:
  orig=rest[idx[j],:3,3]-rest[idx[k],:3,3]
  bone(k,delta=aim(orig,w))
 bone(c)
 return np.linalg.norm(target-pos(c))
boots=np.load(tmp/'rig0.npz')
sole={}
for name,s in sides:
 mask=(boots['P'][:,2]<.13)&(boots['P'][:,0]*s>0)
 sole[name]=[boots[k][mask] for k in ['P','B','W']]
def lowest(side):
 p,b,w=sole[side];m=(world@inv)[b,2]
 return np.min((w*(np.einsum('nbi,ni->nb',m[:,:,:3],p)+m[:,:,3])).sum(1))
def foot(side,target,pitch,yaw,pole,toe=0):
 err=solve(side+'UpperLeg',side+'LowerLeg',side+'Foot',target,pole)
 bone(side+'Foot',delta=Z(yaw)@X(pitch));bone(side+'Toes',delta=Z(yaw)@X(pitch+toe))
 if target[2]<.235:
  low=lowest(side)
  if low<.008:
   adjusted=target.copy();adjusted[2]+=.0006-low
   err=solve(side+'UpperLeg',side+'LowerLeg',side+'Foot',adjusted,pole)
   bone(side+'Foot',delta=Z(yaw)@X(pitch));bone(side+'Toes',delta=Z(yaw)@X(pitch+toe))
 return err
def fingers(side,k,grip):
 for j,d in enumerate(['Thumb','Index','Middle','Ring','Little']):
  for i,b in enumerate(['Proximal','Intermediate','Distal']):
   angle=(k+j*2.1)*[1,.81,.49][i]
   if j==0:angle*=.4
   if grip:angle=mix(angle,([19,23,14] if j==0 else [26+2*j+adjust[3],56,34])[i],grip)
   bone(side+d+b,X(angle))
def core(hip,bank,tw,lean,swivel,roll,gaze,lag,ride=0):
 bone('Hips',delta=Z(tw)@Y(bank)@X(lean*.24),loc=hip)
 for j,k in enumerate(['Spine','Chest','UpperChest']):
  a=[.40,.78,1][j]
  bone(k,delta=Z(mix(tw,swivel,a))@Y(mix(bank,roll,a))@X(mix(lean*.24,lean,a)))
 bone('Neck',delta=Z(mix(swivel,gaze,.45))@Y(roll*.46)@X(lean*.48))
 bone('Head',delta=Z(gaze)@Y(roll*.09)@X(lean*.16+lag*.48))
 bone('ManeBack1',X(-.52*lean+lag*2.8)@Z(.14*swivel))
 bone('ManeBack2',X(-.18*lean+lag*3.5)@Z(.19*swivel))
 bone('Pendant',X(3+max(0,lean)*.52+lag*3)@Z(swivel*.29+roll*.35))
def arm(side,s,angle,bend,lateral,twist,wrist,curl):
 bone(side+'Shoulder',X(angle*.105)@Z(s*lateral*.07))
 base=world[idx['UpperChest'],:3,:3]@rest[idx['UpperChest'],:3,:3].T
 u=V([s*sin(radians(lateral)),-sin(radians(angle))*cos(radians(lateral)),-cos(radians(angle))*cos(radians(lateral))])
 lower=X(-bend)@u;lower[0]=s*(.008-.28*sin(radians(bend)));lower=unit(lower)
 for k,j,w in [('UpperArm','LowerArm',u),('LowerArm','Hand',lower)]:
  orig=rest[idx[side+j],:3,3]-rest[idx[side+k],:3,3]
  bone(side+k,delta=base@aim(orig,w)@Z(s*twist))
 bone(side+'Hand',X(wrist)@Z(s*(3+twist*.33)))
 fingers(side,curl,0)
spec={}
def add(n,count,loop=False,speed=0,events=''):spec[n]=[count,loop,speed,events]
for n,count,speed in [('walk',32,1.5),('run',20,4.9),('sprint',16,7.5)]:
 add(n,count,True,speed,'L0 R'+str(count//2))
for k,n in [('walk_start',24),('walk_stop',24),('run_start',16),('run_stop',16),('walk_to_run',24),('run_to_walk',24),('turn_left',30),('turn_right',30)]:add(k,n)
for k,n,l in [('idle',60,True),('start',30,False),('ride',48,True),('lean_left',48,True),('lean_right',48,True),('brake',30,False),('wheelie',42,True),('get_on',64,False),('get_off',62,False)]:add('bike_'+k,n,l,0,'seat anchor 0.19 m aft')
for k,ev in {'turn_left':'L15 R28','turn_right':'R15 L28','walk_start':'R15 L24','walk_stop':'R13 L21','run_start':'R13 L16','run_stop':'R9 L11','walk_to_run':'L0 R12 L24','run_to_walk':'L0 R12 L24'}.items():spec[k][3]=ev
def step(q,s,g,n,spd):
 duty=[.57,.32,.255][g];travel=spd*n/30;L=travel*duty
 x=s*([.075,.048,.043][g]+(.007 if s>0 else 0))
 y0=-L*[.401,.397,.445][g];z=.105
 heel=[-19,-3,4][g];lift=[48,58,64][g]
 if q<=duty:
  u=q/duty;y=y0+travel*q
  pitch=heel*(1-ramp(u,0,.16))+lift*ramp(u,[.593,.759,.645][g],[.932,.925,.966][g])
  contact=True
 else:
  u=(q-duty)/(1-duty);contact=False
  y=mix(y0+L,y0,ease(u))+travel*(1-duty)*u*(1-u)*(1-2*u)*[.69,.4,.28][g]
  h=[.068,.191,.273][g]*(1+.029*s)
  z+=(.091*bump(u,.02,.302,.405) if g==2 else .0)+.026*bump(u,0,.19,.41)+h*(bump(u,0,.365,1)*.62+bump(u,0,.545,1)*.38)
  pitch=key(u,(0,lift),(.25,[55,72,83][g]),(.52,[21,45,61][g]),(.88,heel-3),(1,heel))
 if g==2 and q<duty:pitch-=8.7*bump(q/duty,0,.30,.79)
 a=radians(pitch);pivot=(.071 if g==0 else .052) if pitch<0 else (-.185 if s==1 else -.181)
 y+=pivot*(1-cos(a))-.103*sin(a);z+=-.103*(1-cos(a))-pivot*sin(a)+.002
 if contact and g==2 and pitch<0:z-=.0065*sat(-pitch/6)
 if not contact:z+=.024*bump(u,.65,.90,1)+.009*bump(u,.07,.286,.47)
 return V([x,y,z,pitch,0,-max(pitch,0)*(1 if contact else 1-ramp(u,0,.27))])
def motion(kind,t):
 g=['walk','run','sprint'].index(kind);n,_,spd,_=spec[kind];p=2*pi*t
 phase=cos(p-.21);power=[1,1.32,1.62][g]
 rise=[.974,.894,.874][g]-[.019,.046,.048][g]*cos(2*p-[.18,1.49,1.28][g])+.003*sin(p+.23)
 if g==0:rise-=.013*bump(t%.5,.19,.357,.47)
 shift=[.039,.026,.016][g]*sin(p-.03)
 lean=[-2.,11.,20.][g]+[1.35,3.5,4.5][g]*sin(2*p-.95)+.47*sin(p+.33)
 body=V([shift,.009,rise,-3.54*sin(p-.52),-[6.6,8.8,10.8][g]*phase,lean,9*power*cos(p-.34),[2.8,3.7,5.2][g]*sin(p-.9),1.8*cos(p-.71),power*sin(2*p-1.13)])
 legs={};arms={}
 for side,s in sides:
  q=(t+(0 if s==1 else .5))%1
  legs[s]=step(q,s,g,n,spd)
  amp=[22,42,59][g]*(1+.033*s)
  pump=-s*cos(p-.42-.038*s)
  a=[-6,-22,-27][g]+amp*pump
  b=[24,78,93][g]+[11,18,22][g]*(-s*cos(p-.82))+3*sin(p-.84)*s
  arms[s]=V([a,b,11.2+2.3*s*sin(p-.5)+g*2,1.9*s*sin(p-.65),-2+5.6*s*sin(p-.92),18+11*g+2*s*cos(p-.58)])
 return body,legs,arms
def idle():
 return V([.008,.01,.953,0,0,0,0,0,0,0]),{s:V([*rest[idx[k+'Foot'],:3,3],0.,0.,0.]) for k,s in sides},{s:V([1,15,14,0,3,20]) for _,s in sides}
def ground(name,t):
 yaw=0.;travel=0.
 if name in ('walk','run','sprint'):
  body,legs,arms=motion(name,t);travel=spec[name][0]*spec[name][2]*t/30
 elif name.startswith('turn'):
  s=1 if name.endswith('left') else -1
  body,legs,arms=idle();yaw=s*90*ramp(t,.15,.88)
  for sign in [s,-s]:
   u=sat((t-(.08 if sign==s else .51))/.41);a=sign*0+s*90*ease(u)-yaw
   legs[sign][:3]=Z(a)@legs[sign][:3];legs[sign][2]+=.109*sin(pi*u)**2;legs[sign][4]=a
   arms[sign][0]+=14*sign*s*sin(t*pi*2)
  body[0]-=s*.084*sin(2*pi*t);body[2]-=.048*sin(2*pi*t)**2
  body[4]=s*10*sin(pi*t);body[6]=s*23*sin(pi*t);body[8]=s*39*bump(t,0,.31,1)
 else:
  start=name.endswith('start');stop=name.endswith('stop')
  a,b=(('idle',name.split('_')[0]) if start else (name.split('_')[0],'idle') if stop else name.split('_to_'))
  body,legs,arms=transition(a,b,name,t)
  travel=body[-1];body=body[:-1]
 core(body[:3],*body[3:])
 errors=[]
 for side,s in sides:
  p=legs[s];err=foot(side,p[:3],p[3],p[4],V([0.,-1.,0.]),p[5])
  errors.append(err)
  arm(side,s,*arms[s])
 return [yaw,travel,*errors]
def transition(a,b,name,t):
 # Integrate speed over the transfer. Swing contacts are drawn between fixed world positions.
 A=idle() if a=='idle' else motion(a,0.)
 B=idle() if b=='idle' else motion(b,0.)
 w=ease(t);sec=spec[name][0]/30
 sa=spec[a][2] if a!='idle' else 0;sb=spec[b][2] if b!='idle' else 0
 dist=sec*(sa*t+(sb-sa)*(t**3-.5*t**4));total=sec*.5*(sa+sb)
 legs={};arms={};body=mix(A[0],B[0],w)
 body[2]-=.067*sin(2*pi*t)**2+.022*sin(pi*t)**2
 body[5]+=(8 if sb>sa else -7)*sin(pi*t)
 body[0]+=.047*sin(2*pi*t);body[6]-=17*sin(pi*t)**2
 for side,s in sides:
  left=A[1][s].copy();right=B[1][s].copy();right[1]-=total
  if a!='idle' and b!='idle':
   # A single alternating cycle, with an intermediate right strike and planted left toe.
   u=t if s==1 else (t+.5)%1
   target=mix(motion(a,t)[1][s],motion(b,t)[1][s],w)
   if s==1:
    target[1]=mix(left[1]+dist,target[1],ramp(t,.147,.30))
    target[1]=mix(target[1],right[1]+dist,ramp(t,.969,1))
   else:
    half=sec*(.5*sa+(sb-sa)*.09375)
    strike=.5*(motion(a,.5)[1][s][1]+motion(b,.5)[1][s][1])
    target[1]=mix(target[1],strike+dist-half,bump(t,.41,.50,.67))
   legs[s]=target
   arms[s]=mix(motion(a,t)[2][s],motion(b,t)[2][s],w)
   continue
  else:
   lo,hi=(.34,1.) if s==1 else ((.05,.63) if a=='idle' else (0,.56))
   if b=='idle' and s==1:lo,hi=.20,.89
   if name=='run_start' and s<0:lo,hi=.19,.83
   if name=='run_stop' and s>0:lo,hi=.10,.68
   u=sat((t-lo)/(hi-lo));goal=mix(left,right,ease(u))
   goal[2]+=(.145 if 'run' in name else .105)*sin(pi*u)**2
   goal[2]+=.039*bump(u,.71,.91,1)
   goal[3]+=22*sin(2*pi*u)*sin(pi*u)
  goal[1]+=dist;legs[s]=goal
  arms[s]=mix(A[2][s],B[2][s],w)
  arms[s][0]+=s*25*sin(pi*t)**2
 if a!='idle' and b!='idle':
  body=mix(motion(a,t)[0],motion(b,t)[0],w)
  body[2]-=.034*sin(pi*t)**2+.022*bump(t,.08,.238,.38)
  body[5]+=(4 if sb>sa else -3)*sin(pi*t)
 return np.r_[body,dist],legs,arms
adjust=(.007,-.0328,.0258,0)
fit=(.3153,.5197,.973,1.09,.5793,-.2917,1.0981)
fy=.0293;pivotangle=.456
def grip(side,s,amount,lean,t,wide):
 bone(side+'Shoulder',X(12+4*wide)@Z(s*4))
 # Index-to-little runs along the grip, wrist above and slightly behind it.
 target=V([s*(.326+adjust[0]),-.352-.19+adjust[1],1.024+adjust[2]])
 if amount<1:
  bone(side+'UpperArm');free=pos(side+'UpperArm')+V([s*.115,-.12,-.50])
  if s<0:free[2]+=.294*bump(t,0,.255,.68)
  target=mix(free,target,amount)
  target[0]+=s*.12*sin(pi*amount);target[2]+=.13*sin(pi*amount)
 err=solve(side+'UpperArm',side+'LowerArm',side+'Hand',target,V([s*.95,.82,-.68]))
 orig=rest[idx[side+'MiddleProximal'],:3,3]-rest[idx[side+'Hand'],:3,3]
 axis=rest[idx[side+'LittleProximal'],:3,3]-rest[idx[side+'IndexProximal'],:3,3]
 def basis(a,b):
  e=unit(a);f=unit(b-e*(e@b));return np.column_stack((e,f,np.cross(e,f)))
 delta=basis(unit(mix(V([s*.3,-.45,-.8]),V([0.,-1.,-.16]),amount)),V([s,.19,-.07]))@basis(orig,axis).T
 bone(side+'Hand',delta=delta);fingers(side,18,amount)
 for k in ('ThumbProximal','ThumbIntermediate','ThumbDistal'):
  label=side+k;bone(label,X(11))
  orig=world[idx[label],:3,1];actual=unit(mix(orig,unit(V([-s*.41,.48,-1.])),amount))
  world[idx[label],:3,:3]=aim(orig,actual)@world[idx[label],:3,:3]
 for j,digit in enumerate(['Index','Middle','Ring','Little']):
  for part,vec in zip(['Proximal','Intermediate','Distal'],([0,-.51,-.86],[0,fit[5],-1],[0,fit[6],-.69])):
   if j<2:
    vec={'Proximal':[0,-.86,-.46],'Intermediate':[0,-.51,-.84],'Distal':[0,.08,-1.]}[part]
   label=side+digit+part
   bone(label,X([28,57,33][['Proximal','Intermediate','Distal'].index(part)]*amount))
   orig=world[idx[label],:3,1]
   actual=unit(mix(orig,unit(V(vec)),amount))
   world[idx[label],:3,:3]=aim(orig,actual)@world[idx[label],:3,:3]
 return err
def riding(name,t):
 p=t*2*pi;phase=sin(p)+.26*sin(2*p-.42);side=0
 idle=0;load=0;mount=1.;lift=0;fly=0
 if 'lean' in name:side=1 if name.endswith('left') else -1
 if name=='bike_idle':idle=1
 if name=='bike_start':idle=1-ramp(t,.14,.90);load=bump(t,.07,.35,.69)
 if name=='bike_brake':idle=ramp(t,.45,.96);load=-bump(t,0,.28,.91)
 if name=='bike_wheelie':fly=1
 if name in ['bike_get_on','bike_get_off']:
  idle=1
  mount=t if name=='bike_get_on' else 1-t
  lift=bump(mount,.13,.49,.89)
 up=1 if mount==1 else ramp(mount,.07,.81)
 base=V([-.004+side*.009+.084*idle,.031+.004*load+.009*fly,fit[2]+.001*phase+.002*idle-.002*load])
 hip=mix(V([.63,.076,.957]),base,up)
 hip[2]+=.256*lift-.051*bump(mount,.035,.16,.28)
 hip[0]-=.132*bump(mount,.25,.53,.79)
 lean=mix(2,51+3*load-2*idle+4*fly+.83*phase,up)+18*lift
 core(hip,side*5,-2*side,lean,-side*6,side*8+.64*phase,side*14,1.3*sin(p-.63)+fly*1.6,1)
 errs=[]
 for k,s in sides:
  footpos=V([s*fit[0]-(.007 if s==1 else 0),fy,fit[1]-(.0008 if s==1 else -.00025)])
  pitch=pivotangle;yaw=fit[4]*s;pole=V([s*(fit[3]+.85*idle*(s==1)),-1.,.06])
  if s<0:footpos[2]+=.0027*idle
  if s==1:
   footpos=mix(footpos,V([.468,.058,.182]),idle)
   footpos[0]+=.092*sin(pi*idle);footpos[2]+=.072*sin(pi*idle)
   pitch=mix(pitch,19,idle)
   if mount<1:
    pitch=mix(0,pivotangle,ramp(mount,0,.225))+18.544*ramp(mount,.695,.96)
    peg=V([.326,.035,.523])
    footpos=mix(mix(V([.785,.103,.105]),peg,ramp(mount,0,.221)),footpos,ramp(mount,.684,.965))
    footpos[2]+=.108*bump(mount,0,.13,.218)+.047*bump(mount,.682,.748,.854)
    footpos[0]+=.113*bump(mount,.035,.112,.21)+.083*bump(mount,.68,.789,.948)
  elif mount<1:
   footpos=V([key(mount,(0,.468),(.23,.468),(.38,.717),(.55,.02),(.7,-.448),(.9,-fit[0]),(1,-fit[0])),
   key(mount,(0,.033),(.24,.033),(.44,.59),(.56,.789),(.75,.49),(.92,fy),(1,fy)),
   key(mount,(0,.105),(.21,.105),(.4,1.00),(.50,1.263),(.64,1.248),(.78,.84),(.92,fit[1]+.00295),(1,fit[1]+.00295))])
   pitch=pivotangle*ramp(mount,.30,.82)+9*lift
   pole=V([-1.05*lift-1.09+3.0*bump(mount,.04,.255,.463),-1.,1.24*lift])
  errs.append(foot(k,footpos,pitch,yaw,pole))
  amt=ramp(mount,.16,.755) if s==1 else ramp(mount,.105,.885)
  errs.append(grip(k,s,amt,lean,mount,load))
 return [0.,0.,*errs]
def make(name):
 global world
 count,loop,speed,events=spec[name];frames=[];errors=[]
 for f in range(count+1):
  world=rest.copy();t=f/count
  errors.append(riding(name,t) if name.startswith('bike_') else ground(name,t))
  frames.append(world)
 if loop:
  frames[-1]=frames[0].copy()
 world=np.array(frames);meta=np.array(errors)
 basis=np.linalg.inv(rel)[None]@np.linalg.inv(world[:,parent])@world
 assert np.max(abs(basis[:,2:,:3,3]))<1e-5
 rot=Rotation.from_matrix(basis[:,:,:3,:3].reshape(-1,3,3)).as_quat(scalar_first=True).reshape(count+1,len(names),4)
 for i in range(1,count+1):rot[i,(rot[i-1]*rot[i]).sum(1)<0]*=-1
 np.savez(tmp/(name+'.npz'),rot=rot,loc=basis[:,1,:3,3],skin=world@inv,meta=meta,W=world)
 print(name,'peak IK error (mm)',np.round(1000*meta[:,2:].max(0),2),'frame',meta[:,2:].argmax(0),flush=True)
if __name__=='__main__':
 (tmp/'spec.json').write_text(json.dumps(spec))
 for name in sys.argv[1:] or spec:make(name)

