"""G42. Frame numbers are zero-based at 30 Hz. In-place locomotion, -Y forward."""
import perform33 as r
from perform33 import (V, X,Y,Z,pi,sin,cos,pos,aim,unit,bone,idx,data,rest,inv,
                       sat,ease,ramp,bump,mix,key,foot,core,solve,sides,tmp)
import numpy as np,sys,json
# Duration, contact, striker. L is the lead side.
attacks={'punch_1':(14,4,1),'punch_2':(15,5,-1),'punch_3':(18,7,1),
 'kick_1':(21,8,1),'kick_2':(26,10,-1),'throw':(36,14,1),'finisher':(36,15,-1)}
steps={'forward':(0,-1),'back':(0,1),'left':(1,0),'right':(-1,0)}
clips={'fight_idle':42,**{'fight_step_'+k:10 for k in steps},**{k:v[0] for k,v in attacks.items()},
 'block':30,'dodge':14,'hit_light':11,'hit_heavy':21,'dizzy_sit':54,'get_up':36}
for k,n in clips.items():
 r.add(k,n,k.startswith('fight_') or k=='block',1.6 if '_step_' in k else 0,
       'loop_start 24' if k=='dizzy_sit' else '')
def pulse(f,c,n,early=0):
 return ramp(f,max(0,c-3-early),c-early*.42)*(1-ramp(f,c+1,n-1 if early else min(n-2,c+8)))
def arm(side,s,hand,pole,knuckles,closed=1):
 bone(side+'Shoulder');bone(side+'UpperArm')
 # Stay short of full extension, even at the stop frame.
 start=pos(side+'UpperArm');axis=hand-start
 length=sum(data[side+k][2] for k in ['UpperArm','LowerArm'])
 hand=start+unit(axis)*min(np.linalg.norm(axis),length-.007)
 err=solve(side+'UpperArm',side+'LowerArm',side+'Hand',hand,pole)
 forward=rest[idx[side+'MiddleProximal'],:3,3]-rest[idx[side+'Hand'],:3,3]
 bone(side+'Hand',delta=aim(forward,unit(knuckles)))
 r.fingers(side,18+49*closed,0)
 return err
def support(side,s,base,pitch,yaw,initial,lift,knee):
 # Pivot around the rest ball joint so its planted point stays fixed.
 tip=rest[idx[side+'Toes'],:3,3]-rest[idx[side+'Foot'],:3,3]
 anchor=base+Z(initial)@tip
 v=anchor-Z(yaw)@X(pitch)@tip
 v[2]+=.004
 for _ in range(3):
  solve(side+'UpperLeg',side+'LowerLeg',side+'Foot',v,knee)
  bone(side+'Foot',delta=Z(yaw)@X(pitch));bone(side+'Toes',delta=Z(yaw))
  v[2]+=.0007+lift-r.lowest(side)
 return foot(side,v,pitch,yaw,knee,-pitch)
def pose(name,t):
 n=clips[name];f=n*t;p=t*2*pi
 hit=name in attacks;stride='_step_' in name;kick=name.startswith('kick')
 guard=name=='block';recoil=name.startswith('hit_')
 seated=name in ('dizzy_sit','get_up')
 c=attacks[name][1] if hit else 0
 lead=attacks[name][2] if hit else 0
 jab=name=='punch_1';hook=name=='punch_3';cross=name=='punch_2'
 roundhouse=name=='kick_2';toss=name=='throw';finish=name=='finisher'
 dodge=name=='dodge';heavy=name=='hit_heavy'
 step=steps[name[11:]] if stride else (0,0)
 direction=V([*step,0.])
 rhythm=sin(p)*.55+sin(p*2)*.45 if name=='fight_idle' or guard else 0.
 force=1. if heavy else .48
 recoilHead=force*bump(f,0,2 if heavy else 1.7,n*.71) if recoil else 0
 recoilChest=force*bump(f,.45,3.7 if heavy else 2.7,n*.84) if recoil else 0
 catch=force*bump(f,1.7,n*.4,n) if recoil else 0
 plant=int(n*.45)
 catchstep=force*(ramp(f,2,plant)-ramp(f,plant+1,n)) if recoil else 0
 slip=bump(f,0,5,14) if dodge else 0
 if seated:
  fall=name=='dizzy_sit'
  sit=ramp(f,3,22) if fall else 1-ramp(f,9,32)
  recline=bump(f,0,10,24) if fall else 0
  fold=bump(f,0,10,27) if not fall else 0
  sway=sin((f-24)*2*pi/30) if fall and f>=24 else 0
  rock=bump(f,16,20,24) if fall else 0
 else:sit=recline=fold=sway=rock=0.
 wind=bump(f,0,max(1,c*.41),c-.4) if hit else 0
 heel=pulse(f,c,n,4) if hit else 0
 pelvis=pulse(f,c,n,3) if hit else 0
 trunk=pulse(f,c,n,1.85) if hit else 0
 impact=pulse(f,c,n) if hit else 0
 if roundhouse:impact=ramp(f,c-4,c)*(1-ramp(f,c+1,c+9))
 setkick=bump(f,.5,c-3,c+1) if kick else 0
 pivot=(ramp(f,1,c-1)*(1-ramp(f,c+1,n-2))) if kick else 0
 recover=bump(f,c+1,c+4,n) if kick else 0
 stepLean=sin(p*2) if stride else 0
 hip=V([.006,-.012,.905+.018*rhythm-.012*stepLean])
 hip+=V([-.11*lead*pivot if kick else -.02*lead*pelvis,-(.045 if kick else .072)*pelvis+.029*wind,
         -.043*wind+.009*trunk-.034*catch-.102*slip])
 hip+=V([.095*slip,.095*catch,.0])
 if finish:hip[2]-=.088*wind
 if toss:hip[2]-=.095*bump(f,1,8,17)
 if seated:
  hip=mix(hip,V([.008,.357,.1304]),sit)
  hip+=V([.019*sway,.085*recline-.137*fold,-.003*rock])
 tw=-16+1.2*rhythm+lead*(8*wind-(13 if jab else 28 if hook else 39 if cross else 57 if roundhouse else 22)*pelvis)
 chest=-18+2.4*rhythm+lead*(12*wind-(21 if jab else 44 if hook else 57 if cross else 61 if roundhouse else 49 if finish else 24)*trunk)
 lean=8+1.4*rhythm+5.5*trunk+7*wind-29*pivot+19*slip-32*recoilChest-27*recline+33*fold
 bank=2*rhythm+lead*4*pivot+4*slip
 roll=1+2*rhythm+lead*(4*wind-6*trunk)-12*slip+7*recoilChest+13*lead*pivot
 if toss:
  chest+=41*trunk-6*bump(f,c+2,c+8,n)
  tw+=27*pelvis
 if guard:lean+=5
 if seated:
  tw*=1-sit;chest=chest*(1-sit)+7*sway;lean+=4*sit;roll+=5*sway
 core(hip,bank,tw,lean,chest,roll,2*rhythm-15*recoilHead+6*sway,-1.6*wind+1.5*impact-1.4*catch+.42*rhythm)
 # Independent neck response on impact. Keep focus over the guard.
 bone('Head',delta=Z(-17*recoilHead+6*sway)@Y(-5*slip+5*sway)@X(5-30*recoilHead-17*recline+8*fold+3*rock))
 bone('ManeBack1',X(-.49*lean-4*wind+6*impact-5*catch+3*sway)@Z(.15*chest))
 bone('ManeBack2',X(-.18*lean-6*wind+4*impact+5*recoilChest)@Z(.20*chest))
 errors=[]
 for side,s in sides:
  front=s==1
  base=V([.202*s,-.207*s,.105]);lift=0.
  initial=3 if front else -23
  yaw=initial;pitch=0.
  if stride:
   # Constant velocity support through wrap. Lead foot moves first.
   first=step[0]+(-step[1])>0
   q=(t+(.0 if first==front else .5))%1
   u=ramp(q,0,.5);travel=n*1.6/30
   base+=direction*travel*(u-q-.25)
   lift=.061*bump(q,0,.23,.5)
  if hit:
   if not front:pitch=(11 if jab else 22 if not kick else 7)*heel;yaw+=18*heel
   if front and hook:yaw-=21*trunk;pitch=13*trunk
  if dodge and front:
   base[0]+=.13*(ramp(f,0,5)-ramp(f,8,14))
   lift+=.047*(bump(f,0,2,5)+bump(f,8,10,14))
  if recoil and not front:
   base[1]+=.228*catchstep
   lift+=.076*force*(sin(pi*(f-1)/(plant-1)) if 1<f<plant else sin(pi*(f-plant-1)/(n-plant-1)) if plant+1<f<n else 0)
  if seated:
   u=(ramp(f,2,10) if not front else ramp(f,12,19)) if fall else (1-ramp(f,13,23) if not front else 1-ramp(f,3,11))
   base=mix(base,V([s*.24,-.37 if front else -.159,.105]),u)
   lift+=.102*max(0,sin(pi*u))**.65
   yaw=mix(yaw,initial,u)
  knee=V([s*.26,-1.,0])
  if seated:knee=V([s*(.26-.04*sit),-1.,1.46*sit+1.1*fold])
  if kick and s!=lead:
   yaw+=(-lead)*(45 if roundhouse else 12)*pivot
   pitch+=12*pivot
   knee=Z(yaw*.55*pivot)@knee
  if kick and s==lead and .5<f<n-1:
   # Chamber, extend, hold, chamber again. Keep the standing foot anchored.
   u=ramp(f,.5,c-2)*(1-ramp(f,c+2,n-1))
   legpos=V([.10*s,-.345,.588]) if not roundhouse else V([-.47,-.19,.715])
   goal=V([.075,-.978,1.08]) if not roundhouse else V([.086,-.935,1.255])
   loc=mix(mix(base,legpos,u),goal,impact)
   loc[2]+=.024*bump(f,0,1,4)
   loc[0]-=.218*setkick*roundhouse+.13*recover*roundhouse
   knee=unit(mix(knee,V([-.94,-.31,.34]) if roundhouse else V([.08,-.75,1.]),u))
   bone(side+'UpperLeg')
   start=pos(side+'UpperLeg')
   limit=data[side+'UpperLeg'][2]+data[side+'LowerLeg'][2]-.008
   if np.linalg.norm(loc-start)>limit:loc=start+limit*unit(loc-start)
   errors.append(foot(side,loc,37*u-(19 if roundhouse else 61)*impact,initial*(1-u)+19*impact*roundhouse,knee))
  else:errors.append(support(side,s,base,pitch,yaw,initial,lift,knee))
  # Guard wrists stay in front of the muzzle. Elbows fold below and outside the ribs.
  pivotHead=pos('Head')
  dst=pivotHead+V([s*(.193 if front else .182),-.316 if front else -.267,-.082 if front else -.062])
  dst+=V([.011*s*rhythm,0,.01*s*rhythm-.065*catch-.02*slip])
  if guard:dst=pivotHead+V([.127*s,-.304,.018+.01*s*rhythm])
  pole=V([.58*s,.21,-1.]);directionHand=V([-.17*s,-.4,.95])
  active=hit and not kick and (s==lead or toss)
  if hit and not active and not kick:
   dst+=V([s*.05,-.074,.017])*trunk;pole[0]+=s*.6*trunk
  if (hook or kick) and not active:
   widen=pivot if kick else trunk
   near=pivotHead+V([s*.256,-.155,-.044])
   dst=mix(dst,near,widen);pole+=V([s*1.44,-.12,0])*widen
  if heavy:
   pole+=V([s*1.25,-.72,0])*recoilChest;dst+=V([s*.11,-.156,.026])*recoilChest
  if active:
   dst+=V([.066*s,.04,-.089])*wind
   target=V([.218*s,-.958,1.57 if jab else 1.55])
   if hook:
    target=V([-.074,-.586,1.53])
    dst[0]+=.289*wind;pole=mix(pole,V([1,0,.04]),trunk)
   if finish:
    dst[2]-=.28*wind;target=V([-.021,-.72,1.67])
    pole=mix(pole,V([-.38,.05,-1.]),trunk)
   if toss:
    target=V([s*.232,-.646,1.34]);pole+=V([s*.99,-.63,0])*trunk
    tug=bump(f,c+1,c+8,n)
    dst+=V([(-.155+.075*s)*tug,-.084*tug,-.38*tug])
   dst=mix(dst,target,impact)
   directionHand=mix(directionHand,V([-.91,-.28,0]) if hook else V([0,-.32,.94]) if finish else V([-.1*s,-1,.05]),impact)
  if kick and s==lead:dst+=V([s*.23,.19,-.32])*pivot
  if seated:
   dst=mix(dst,hip+V([s*.36,-.145,.179+.042*s*sway]),sit)
   directionHand=mix(directionHand,V([.21*s,-.92,-.15]),sit)
  errors.append(arm(side,s,dst,pole,directionHand,1-.86*max(sit,impact*toss)))
 return [0.,0.,*errors]
def contact(name):
 n,c,s=attacks[name];side='Left' if s==1 else 'Right'
 # Forward reach from origin to the foremost skinned vertex on the contacting limb.
 skin=np.load(tmp/(name+'.npz'))['skin'][c]
 parts=['Foot','Toes'] if name.startswith('kick') else ['Hand','Thumb','Index','Middle','Ring','Little']
 a=r.boots;verts=a['P'];weights=a['W'];bones=a['B']
 sel=np.isin(bones,[i for k,i in idx.items() if any(k.startswith(side+p) for p in parts)])
 use=(weights*sel).sum(1)>.45
 M=(skin[bones[use]]*weights[use,:,None,None]).sum(1)
 y=(M[:,1,:3]*verts[use]).sum(1)+M[:,1,3]
 return -y.min()
if __name__=='__main__':
 r.ground=pose
 for k in clips:
  if not sys.argv[1:] or k in sys.argv[1:]:r.make(k)
  elif not (tmp/(k+'.npz')).exists():continue
  if '_step_' in k:r.spec[k][3]='L5 R0' if k.endswith(('forward','left')) else 'R5 L0'
  if k in attacks:r.spec[k][3]=f'hit {attacks[k][1]} reach {contact(k):.3f}'
 (tmp/'spec.json').write_text(json.dumps(r.spec))

