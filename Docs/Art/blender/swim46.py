"""G46. 30 Hz swimming in Blender metres. -Y forward. The surface is at Z=1.50."""
import perform33 as r
from perform33 import (np,sys,json,idx,tmp,rest,inv,pos,bone,V,unit,aim,mix,ease,sat,bump,ramp,
                       X,Y,Z,sin,cos,pi,Rotation,solve,sides,key)
from scipy.interpolate import CubicSpline
from functools import lru_cache
from pathlib import Path
spec={'swim_idle':(72,True,0,''),'swim':(42,True,1.8,'right_in 0 left_in 21'),
 'swim_slow':(54,True,1.,'pull 5 kick 20'),'swim_fast':(27,True,3.,'right_in 0 left_in 14'),
 'swim_under':(48,True,2.,'pull 5 kick 20'),'swim_dive':(24,False,0,'splash 13'),
 'swim_up':(21,False,0,'splash 12'),'swim_splash_in':(21,False,0,'splash 5'),
 'swim_climb_out':(45,False,0,'hands 8 up 36'),'swim_relax':(120,True,0,''),
 'shake_dry':(48,False,0,'')}
for name,vals in spec.items():r.add(name,*vals)
idle=np.load(tmp/'idle44.npy')
tau=pi*2
def at(k):return rest[idx[k],:3,3]
def turn(a,b,w):return a@Rotation.from_rotvec(Rotation.from_matrix(a.T@b).as_rotvec()*w).as_matrix()
def frame(a,b):
 a=unit(a);b=unit(b-a*(a@b));return np.column_stack((a,b,np.cross(a,b)))
@lru_cache(None)
def periodic(points):
 p=V(points);return CubicSpline(p[:,0],p[:,1:],bc_type='periodic')
def loop(t,*points):return periodic(points)(t%1.)
def torso(hip,pitch,upper,head,tw=0,roll=0,look=0,lag=0,bank=0):
 bone('Hips',delta=Y(bank)@X(pitch)@Z(tw),loc=hip)
 for k,v in [('Spine',.28),('Chest',.6),('UpperChest',1.)]:
  bone(k,delta=Y(bank)@X(mix(pitch,upper,v))@Z(mix(tw,roll,v)))
 diff=head-upper
 neck=head-np.clip(diff*.42,-18,18)
 bone('Neck',delta=Y(bank)@X(neck)@Z(mix(roll,look,.59)))
 bone('Head',delta=Y(bank)@X(head)@Z(look))
 bone('ManeBack1',X(.16*(head-neck)+lag)@Z(.09*(roll-look)))
 bone('ManeBack2',X(lag*.72)@Z(.09*(roll-look)))
 bone('Pendant',X(2+lag*.45)@Z(.14*roll))
def segment(k,v):
 # Set bone Y to its anatomical direction. Use transported twist for the moving arm below.
 i=idx[k];bone(k,delta=aim(rest[i,:3,1],unit(v)))
def arm(side,s,a,b,hand=None,curl=10):
 bone(side+'Shoulder')
 segment(side+'UpperArm',a);segment(side+'LowerArm',b)
 if hand is None:bone(side+'Hand',X(4))
 else:
  f=at(side+'MiddleProximal')-at(side+'Hand')
  bone(side+'Hand',delta=aim(f,hand))
 r.fingers(side,curl,0)
def palm(side,s,direction,curl=4,guide=None):
 # Straighten the resting cupped hand and close the fingers into a shallow paddle.
 f=at(side+'MiddleProximal')-at(side+'Hand');g=at(side+'IndexProximal')-at(side+'LittleProximal')
 basis=frame(direction,V([-s,0.,0.]) if guide is None else guide)
 D=basis@frame(f,g).T
 bone(side+'Hand',delta=D)
 r.fingers(side,14,0)
 for j,k in enumerate(('Index','Middle','Ring','Little')):
  for i,z in enumerate(('Proximal','Intermediate','Distal')):
   b=side+k+z
   axis=D@rest[idx[b],:3,1]
   dest=basis@V([1.,(.014-.013*j),s*(curl*.017*(i+1)+.014*j)])
   bone(b,delta=aim(axis,dest)@D)
def leg(side,s,a,b,toe):
 segment(side+'UpperLeg',a);segment(side+'LowerLeg',b)
 d=aim(at(side+'Toes')-at(side+'Foot'),toe)
 bone(side+'Foot',delta=d);bone(side+'Toes',delta=d)
def tread(t):
 p=t*tau
 torso(V([.005,.009*sin(p),.944+.03*sin(2*p-.23)]),10,9,1,2*sin(p),3*sin(p+.3),4*sin(p-.6),2*sin(2*p-1))
 for side,s in sides:
  q=p+(.0 if s<0 else pi+.08)
  dst=V([s*(.405+.162*sin(q)),-.194-.031*sin(2*q+.08)-.14*sin(p)**2,1.356+.039*cos(q+.5)])
  bone(side+'Shoulder')
  solve(side+'UpperArm',side+'LowerArm',side+'Hand',dst,V([s*1.,.16,-.82]))
  palm(side,s,V([s*(.15+.55*cos(q)),-1.,.12+.15*sin(2*q)]))
  # Alternating rotary kicks, heels recover outwards before pressing down.
  q+=.63
  leg(side,s,V([s*(.322+.022*sin(q)),-.79-.024*cos(q),-.67+.029*cos(q)]),
       V([s*(-.012+.176*sin(q)),.47+.159*cos(q),-.86+.06*sin(q)]),
       V([s*(.25+.061*sin(q)),-.34,-.93+.06*cos(q)]))
def crawl(t,fast=False):
 p=tau*t
 # The low shoulder rolls into extension. Breathe to the right during right-arm recovery.
 roll=35*cos(p-.69);tw=19*cos(p-1.15)
 breath=bump(t,.485,.735,.954)
 torso(V([0,-.021*sin(2*p),1.361+.009*cos(2*p)+.012*fast]),88,82-5*fast,54-19*fast-9*breath,
       tw,roll,-7-55*breath,2.5*sin(2*p-.25))
 for side,s in sides:
  u=(t+(.5 if s>0 else 0))%1
  # Elbow and forearm swing independently. Extended entry, bent catch, press, exit, recovery.
  v=loop(u,(0,.24,-1,.84,-.13,-1,.085),(.09,.22,-1,.11,-.08,-1,-.23),
   (.21,.54,-.80,-.35,-.43,-.47,-1),(.32,.64,-.05,-.84,-.68,-.14,-.91),
   (.43,.45,.77,-.58,-.13,.47,-.95),(.53,.58,1,-.1,.245,1,-.55),
   (.62,.62,.84,.83,.25,.94,-.31),(.72,.9,.27,1.24,.85,.32,-.36),
   (.82,.78,-.48,1.41,.45,-.82,-.24),(.92,.58,-.94,1.15,-.23,-.96,-.075),
   (1,.24,-1,.84,-.13,-1,.085))
  a,b=v[:3].copy(),v[3:].copy()
  a[0]+=.22*(s>0)*cos(pi*u)**18
  a[0]*=s;b[0]*=s
  b[2]+=(.063-.054*fast)*cos(tau*u)**6+.12*bump(u,.615,.80,.97)
  entryphase=u if u<.5 else u-1.
  reach=ramp(entryphase,-.09,.012)*ramp(entryphase,.188,.092)
  glide=.326-.048*fast-3.43*entryphase
  a=mix(a,V([s*.096,-1,glide+.066]),reach)
  b=mix(b,V([s*.014,-1,glide-.049]),reach)
  sh=side+'Shoulder';bone(sh)
  shoulder=r.world[idx[sh],:3,:3]@rest[idx[sh],:3,:3].T
  bone(sh,delta=Z(-s*30*ramp(entryphase,-.14,-.012)*ramp(entryphase,.25,.1))@shoulder)
  segment(side+'UpperArm',a);segment(side+'LowerArm',b)
  palm(side,s,b+V([0,0,-.31]),4+5*bump(u,.5,.75,.98),V([-s,-.53*bump(u,.64,.735,.83),0]))
  q=3*p+(0 if s<0 else pi)
  lift=(.113+.041*fast)*sin(q)-.118-.046*fast
  leg(side,s,V([s*.084,1.,lift]),V([s*.055,1.,lift+.151+.113*sin(q-1.6)]),
     V([s*.04,.94,-.28+.1*sin(q-2.4)]))
def pose(name,t):
 if name=='swim_idle':tread(t)
 elif name in ('swim','swim_fast'):crawl(t,name=='swim_fast')
 else:other(name,t)
 return [0.,0.,0.,0.]
def double(t,deep):
 p=t*tau
 catch=bump(t,.025,.25,.51)
 frog=bump(t,.14,.375,.68)
 push=bump(t,.34,.48,.69)
 if deep:
  torso(V([0,-.034*sin(p),.88+.04*sin(p-1)]),90+8*sin(p-1.6),92+7*sin(p),75+7*sin(p),lag=3*sin(p-.2))
 else:
  torso(V([0,.028*sin(p),1.345+.029*catch+.016*sin(p-1.45)]),82-8*catch,69-15*catch,22-12*catch,lag=2.8*sin(p))
 for side,s in sides:
  if deep:
   v=loop(t,(0,.18,-1,0,-.2,-1,0),(.13,.7,-.8,-.17,.39,-1,-.41),
    (.23,1.,-.1,-.38,.85,-.14,-.73),(.36,.72,.84,-.34,.32,.79,-.51),
    (.48,.59,1.,-.21,.14,1.,-.25),(.59,.57,1.,-.23,.12,.97,-.37),
    (.70,.75,.29,-.52,-.31,-.5,-.84),(.8,.72,-.72,-.46,-.62,-1,-.38),
    (.91,.38,-1.,-.17,-.38,-1,-.1),(1,.18,-1,0,-.2,-1,0))
   leg(side,s,V([s*.05,1.,.23*sin(p-2.2)]),V([-s*.07,1.,.4*sin(p-3.15)+.24]),
       V([0.,1.,-.34+.17*sin(p-4)]))
  else:
   v=loop(t,(0,.14,-1,-.49,-.51,-1,-.23),(.11,.52,-.92,-.54,.34,-1,-.41),
    (.23,1.,-.43,-.73,.48,-.37,-.88),(.31,1.,-.03,-.98,-.6,-.37,-.69),
    (.40,.53,-.24,-.94,-.88,-.64,-.24),(.52,.25,-.8,-.8,-.67,-1,.04),
    (.697,.23,-1,-.39,-.35,-1,-.17),(.85,.14,-1,-.33,-.31,-1,-.14),(1,.14,-1,-.49,-.51,-1,-.23))
   lift=.16*ramp(t,.55,.98)-.16*(1-ramp(t,0,.18)) if t>.5 else .16*ramp(t,.19,0)
   leg(side,s,V([s*(.053+.58*frog),1.-.51*frog,-.235-.48*frog+lift]),
       V([s*(-.074+.17*frog+.61*push),1.-.72*frog,.015+.63*frog+lift*.6-.42*push]),
       V([s*(.06+.93*frog),.97-.55*frog,-.36-.33*frog]))
  a=v[:3].copy();b=v[3:].copy();a[0]*=s;b[0]*=s
  if not deep:
   glide=ramp(t,.598,.805) if t>.5 else ramp(t,.115,.006)
   a=mix(a,V([-s*.103,-1.,-.22+.062*cos(p+.63)]),glide)
   b=mix(b,V([-s*.243,-1.,-.147+.035*cos(p+.48)]),glide)
  arm(side,s,a,b)
  palm(side,s,b+V([0,0,-.035]),4,V([-s,.58*catch,0.]))
def other(name,t):
 if name in ('swim_slow','swim_under'):double(t,name=='swim_under')
 else:extra(name,t)

def blend(A,B,w):
 # Blend the segment frames in world space, rebuilding the fixed bone lengths in order.
 for j,k in enumerate(r.names[1:],1):
  f=w(k) if callable(w) else w
  M=r.world[j];M[:3,:3]=turn(A[j,:3,:3],B[j,:3,:3],f)
  M[:3,3]=mix(A[j,:3,3],B[j,:3,3],f) if j==1 else (r.world[r.parent[j]]@r.rel[j])[:3,3]
def tilt(W,degrees,anchor):
 M=W.copy();R=X(degrees)
 M[1:,:3,:3]=R@M[1:,:3,:3]
 M[1:,:3,3]=anchor+(W[1:,:3,3]-anchor)@R.T
 return M
@lru_cache(None)
def entry(name):
 old=r.world;r.world=rest.copy()
 pose(name,0.)
 result=r.world;r.world=old
 return result
def waterChange(name,t):
 stand=entry('swim_idle');flat=entry('swim_under')
 diving=name=='swim_dive';u=t if diving else 1-t
 def follow(k):
  if k in ['Head','Neck','ManeBack1','ManeBack2']:return ramp(u,.02,.67) if diving else ramp(u,.21,.93)
  if 'Leg' in k or 'Foot' in k or 'Toes' in k:return ramp(u,.17,.81) if diving else ramp(u,.02,.82)
  if 'Arm' in k or 'Hand' in k or k.startswith(('Left','Right')):return ramp(u,.05,.69) if diving else ramp(u,.16,.92)
  return ramp(u,.04,.77) if diving else ramp(u,.12,.90)
 blend(stand,flat,follow)
 hip=pos('Hips').copy()
 tuck=bump(u,.13,.6,.98) if diving else -bump(u,.06,.46,.99)
 hip[2]+=(.386 if diving else .173)*abs(tuck)
 hip[1]-=.05*tuck
 r.world[1:,:3,3]+=hip-pos('Hips')
 r.world[:]=tilt(r.world,tuck*(33 if diving else 25),hip)
 if diving:
  for side,s in sides:
   anchor=pos(side+'UpperLeg').copy()
   for part in ('UpperLeg','LowerLeg','Foot','Toes'):
    M=r.world[idx[side+part]]
    R=X(29*bump(t,.33,.74,.99))
    M[:3,:3]=R@M[:3,:3];M[:3,3]=anchor+R@(M[:3,3]-anchor)
 else:
  snap=bump(t,.46,.74,1.)
  if snap>0:
   bone('Head',delta=(r.world[idx['Head'],:3,:3]@rest[idx['Head'],:3,:3].T)@X(-10*snap))
   bone('ManeBack1',X(12*sin(t*5*pi)*snap));bone('ManeBack2',X(-11*snap))
def splash(t):
 v=bump(t,0,.362,1)
 sink=key(t,(0,.325),(.19,-.15),(.4,-.545),(.57,-.428),(.86,.049),(1,0))
 torso(V([0,.015,.937+sink]),7+14*v,5+16*v,-4+17*v,lag=6*sin(t*tau))
 for side,s in sides:
  leg(side,s,V([s*.17,-.24-.8*v,-.95+.36*v]),V([s*.12,.15+.78*v,-1.+.51*v]),V([s*.11,-.53,-.77]))
  a=ramp(t,.03,.49)
  arm(side,s,V([s*(.44+.56*a),-.14,-.97+1.28*a]),V([s*.69,-.39,-.85+1.59*a]))
  palm(side,s,V([s*.6,-.45,-.61+1.27*a]),8,V([-s,-.75,0]))
 blend(r.world.copy(),entry('swim_idle'),ramp(t,.56,1.))
def relax(t):
 p=tau*t
 torso(V([.004,.012*sin(p),1.374+.015*sin(2*p)]),-80,-69,-38,0,2*sin(p),-6+4*sin(p),1.6*sin(2*p))
 for side,s in sides:
  bone(side+'Shoulder')
  target=pos('Head')+V([s*.274,.092,-.414+.006*sin(p)])
  solve(side+'UpperArm',side+'LowerArm',side+'Hand',target,V([s,0,.04]))
  palm(side,s,V([-s,.22,-.45]),9,V([0,-1,0]))
  if s==1:leg(side,s,V([.08,-1,.28+.052*sin(p)]),V([-.01,-1.,-.12]),V([.12,-.62,.77]))
  else:leg(side,s,V([.16,-.58,.64+.036*cos(p)]),V([.97,-.27,-.49]),V([.95,-.05,.41+.13*sin(2*p)]))
def shake(t):
 w=sin(pi*t)**2
 def ripple(delay,rate):return sin(tau*rate*(t-delay))*bump(t,delay,.39+delay,1.)
 a,b,c=ripple(0,4),ripple(.075,4),ripple(.192,4.4)
 torso(V([.008,.01,.953-.039*w]),2,4+5*w,6+8*w+6*a,3*b,17*b,28*a,9*b,3*b)
 bone('ManeBack1',X(-7*a)@Z(17*b));bone('ManeBack2',Y(8*c)@Z(16*c))
 for side,s in sides:
  target=V([s*(.425+.138*w+.076*s*c),-.101-.145*w-.08*s*b,1.01+.053*c*s+.053*w])
  bone(side+'Shoulder')
  solve(side+'UpperArm',side+'LowerArm',side+'Hand',target,V([s*.72,.8,0.]))
  bone(side+'Hand',X(6+27*c)@Z(s*14*b));r.fingers(side,15+10*a,0)
  a1=side+'UpperLeg';a2=side+'LowerLeg'
  solve(a1,a2,side+'Foot',idle[idx[side+'Foot'],:3,3],idle[idx[a2],:3,3]-idle[idx[a1],:3,3])
  for j in ['Foot','Toes']:r.world[idx[side+j]]=idle[idx[side+j]]
 blend(idle,r.world.copy(),ramp(t,0,.17)*ramp(t,1,.8))
def extra(name,t):
 if name=='swim_relax':relax(t)
 elif name=='swim_splash_in':splash(t)
 elif name=='shake_dry':shake(t)
 elif name=='swim_climb_out':climb(t)
 else:waterChange(name,t)
def climb(t):
 f=t*45;start=entry('swim_idle')
 end=idle.copy();end[1:,:3,3]+=V([0,-1.,1.75])
 def path(*points):return key(f,*points)
 load=bump(f,6,11,19)
 push=ramp(f,10,22)
 step=ramp(f,22,36)
 rise=ramp(f,32,43)
 z=path((0,.937),(6,1.096),(8,1.114),(11,1.057),(17,1.52),(22,1.874),(25,2.036),(28,2.087),(33,2.217),(36,2.28),(42,2.723),(45,2.703))
 y=path((0,0),(9,-.06),(16,-.075),(21,-.18),(25,-.328),(28,-.447),(34,-.77),(40,-.976),(45,-1.))
 lean=path((0,10),(8,17),(13,11),(21,51),(25,66),(30,58),(34,36),(39,17),(43,0),(45,0))
 torso(V([.008-.055*bump(f,15,25,35)+.061*bump(f,28,35,42),y,z]),lean*.63,lean,lean*.58-9*load,6*step,-6*load+7*step,6*step,4*sin(tau*t*2),-5*bump(f,12,23,34))
 errors=[]
 for side,s in sides:
  bone(side+'Shoulder')
  hand=V([s*.329,-.439,1.815-.012*(s==1)])
  hand[1]+=.307*(1-ramp(f,5,8))
  hand[2]+=.092*bump(f,3,6,8)+.095*sin(ramp(f,20 if s==1 else 20.4,34)*pi)
  hand=mix(start[idx[side+'Hand'],:3,3],hand,ramp(f,0,5))
  release=ramp(f,20 if s==1 else 20.4,34)
  hand=mix(hand,V([s*.51,y-.32,z+.238]),release)
  hand+=V([s*.346,-.114,.126])*sin(release*pi)
  err=solve(side+'UpperArm',side+'LowerArm',side+'Hand',hand,V([1.15*s,1.,-.17]))
  errors.append(err)
  palm(side,s,V([s*.12,-1+.52*release,-.07-1.04*release]),1+16*release)
  for thumb in ['ThumbProximal','ThumbIntermediate','ThumbDistal']:
   j=idx[side+thumb]
   axis=rest[j,:3,1];dir=V([-.72*s,-.85,.16-.65*release])
   old=r.world[j,:3,:3].copy()
   bone(side+thumb,delta=aim(old@rest[j,:3,:3].T@axis,dir)@old@rest[j,:3,:3].T)
  # Bring the right knee over the lip, then step the other foot up and rise.
  if s<0:
   a=V([-.22-.457*bump(f,16,20,21.6)+.25*bump(f,20,21.45,24),path((0,-.5),(13,-.08),(17,-.25),(20,-.49),(22,-1),(32,-1),(40,-.42),(45,-.17)),
    path((0,-.72),(12,-1),(16,-.71),(19,-.56),(20,.14),(21,.36),(22,.099),(23,-.116),(24,-.343),(26,-.47),(28,-.31),(32,-.48),(38,-.74),(45,-1))])
   b=V([-.06,1.,path((0,-1),(12,-1),(18,-.85),(23,.17),(30,.1),(34,-.1),(42,-1))])
   plant=ramp(f,26,31)
  else:
   a=V([.15+.91*bump(f,20,25,31),path((0,-.71),(13,-.16),(21,.43),(25,-.12),(30,-.96),(37,-.66),(45,-.2)),
    path((0,-.8),(14,-1),(22,-1),(27,.41),(30,.36),(34,-.45),(45,-1))])
   b=V([.16,1-.85*ramp(f,28,33),-.82+.57*bump(f,22,28,32)])
   plant=ramp(f,20,26)
  leg(side,s,a,b,V([s*.06,.56,-.85]))
  raw=r.world.copy()
  fa=end[idx[side+'Foot'],:3,3].copy()
  if s>0:
   fa[0]+=.35*bump(f,21,27,33)
   fa[1]=path((0,.1),(21,.1),(25,-.012),(27,-.094),(30,-.59),(33,fa[1]),(45,fa[1]))
   fa[2]=path((0,.95),(21,1.16),(24,1.51),(27,1.97),(30,2.002),(33,fa[2]),(45,fa[2]))
  else:
   fa[1]=path((0,-.25),(30,-.235),(33,-.56),(36,-.7),(39,fa[1]),(45,fa[1]))
   fa[2]+=.231*bump(f,26,31,39)+.018*bump(f,36,38,39)
  solve(side+'UpperLeg',side+'LowerLeg',side+'Foot',fa,V([s*(.63 if s>0 else .17),-1.,0.]))
  for part in ['Foot','Toes']:
   j=idx[side+part];r.world[j,:3,:3]=end[j,:3,:3]
  for part in ('UpperLeg','LowerLeg','Foot','Toes'):
   j=idx[side+part];r.world[j,:3,:3]=turn(raw[j,:3,:3],r.world[j,:3,:3],ramp(f,29,34) if s<0 and part in ('Foot','Toes') else plant)
   r.world[j,:3,3]=(r.world[r.parent[j]]@r.rel[j])[:3,3]
 blend(start,r.world.copy(),ramp(f,0,5))
 blend(r.world.copy(),end,ramp(f,36,45))
 for side,s in sides:
  if 36<f<=40 and (s>0 or f>=39):
   knee=pos(side+'LowerLeg')-pos(side+'UpperLeg')
   solve(side+'UpperLeg',side+'LowerLeg',side+'Foot',end[idx[side+'Foot'],:3,3],knee)
   for part in ('Foot','Toes'):r.world[idx[side+part]]=end[idx[side+part]]
 if 8<=f<=20 and max(errors)>.0001:print('wrist',round(f),np.round(errors,3))
if __name__=='__main__':
 r.ground=pose
 for name in sys.argv[1:] or spec:r.make(name)

