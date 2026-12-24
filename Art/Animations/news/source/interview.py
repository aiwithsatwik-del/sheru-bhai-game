"""Bake on the owner-supplied interview crew. Run from repository root."""
import bpy,sys,math,json,csv
from pathlib import Path
from mathutils import Vector, Euler, Quaternion, Matrix
from math import sin,cos,pi,tau,radians
import numpy as np
root=Path.cwd()
folder=root/'Art/Animations/news';folder.mkdir(exist_ok=True,parents=True)
sys.path[:0]=[str(root/'Tools'),str(root/'Art/Animations/cafe/source')]
from retarget_bvh import joint,chain,set_rotations
from export_clip import save,world,gap
from skin_sheet import render as raster,model,points,png
def rot(x=0,y=0,z=0):
 return Euler(tuple(map(radians,(x,y,z)))).to_quaternion()
def ease(a,b):
 u=max(0,min(1,(frame-a)/(b-a)));return u*u*(3-2*u)
def pulse(a,b,c,d):return ease(a,b)-ease(c,d)
def pose(rig,name,frame_number,end):
 global frame
 frame=frame_number
 b=rig.data.bones
 q={p.name:Quaternion() for p in b if p.use_deform}
 t=tau*frame/end
 inhale=.5-.5*cos(t)
 film=name=='camera_film';wow=name=='reporter_wow';fix=name=='reporter_hair';talk=name=='reporter_ask'
 reach=pulse(9,25,61,83)*talk
 surprise=pulse(3,10,22,39)*wow
 tidy=pulse(0,16,20,36)*fix
 pan=sin(t-.68)*film
 pitch=5+1.85*inhale+8*reach-10*surprise+2*tidy
 yaw=-9*reach+8*surprise+7*pan-15*tidy
 height=b['Hips'].head_local.z
 centre=Vector((.012*sin(t)-.022*reach,.014-.036*reach,height-.040-.005*inhale-.013*reach+.018*surprise))
 q['Hips']=rot(1,1.15*sin(t),.18*yaw)
 q['Spine']=rot(.36*pitch,.6*sin(t),.35*yaw)
 q['Chest']=rot(.7*pitch,1.3*sin(t),.64*yaw)
 q['UpperChest']=rot(pitch,2*surprise+1.2*sin(t),yaw)
 nod=(3.3*sin(3*t+.3)+.8*sin(6*t))*talk-7*surprise
 scan=-5*tidy+1.7*sin(t)
 q['Neck']=rot(.55*pitch+nod*.4,2*sin(t),.64*yaw+.42*scan)
 q['Head']=rot(1+1.6*sin(t)+nod-6*reach,4*surprise-3*reach+sin(t)-8*tidy,.27*yaw+scan+5*pan)
 for side,m in [('Left',1),('Right',-1)]:
  foot=Vector((m*abs(b[side+'Foot'].head_local.x),.044*m,b[side+'Foot'].head_local.z))
  chain(b,q,side+'UpperLeg',side+'LowerLeg',foot-joint(b,q,side+'UpperLeg',centre),Vector((.095*m,-1,.14)))
  q[side+'Foot']=q[side+'Toes']=rot(0,0,3*m)
  wrist=Vector((m*(.255+.011*sin(t)),-.152+.011*m,height-.073+.008*cos(t)))
  curl=.64
  direction=Vector((-.17*m,-.67,-.73))
  roll=.29
  if film:
   # rear grip and lens cradle follow the same shoulder pan.
   anchor=joint(b,q,'RightUpperArm',centre)
   grip=Vector((.19,-.268,.073)) if m>0 else Vector((-.063,-.207,.059))
   wrist=anchor+rot(0,0,yaw)@grip
   direction=rot(0,0,yaw)@Vector((-.82,-.53,.235) if m>0 else (.19,-.77,.61))
   curl=1.06 if m>0 else 1.35
  elif m<0:
   # Speak into the mic then offer it, holding for an answer.
   wrist=Vector((-.143,-.32,height+.284+.012*sin(2*t)))
   wrist+=Vector((.03,-.173,.038))*reach+Vector((-.095,.043,-.074))*surprise
   direction=Vector((.42,-.78,.43-.3*reach));curl=1.43
  else:
   gesture=pulse(4,14,19,35)*talk
   wrist+=Vector((.048,-.183,.283))*gesture
   wrist+=Vector((.071,-.149,.414))*surprise
   comb=pulse(12,21,24,32)
   wrist=wrist.lerp(Vector((.205+.065*comb,-.154+.153*comb,height+.49+.02*sin(t))),tidy)
   direction=direction.lerp(Vector((-.29,-.76,.43)),surprise+gesture).lerp(Vector((-.48,-.52,.88)),tidy)
   curl-=.41*(surprise+tidy+gesture)
  if who in ['news_bear','news_jackal','news_tigress']:
   wrist.x+=m*(.035 if who=='news_bear' else .015)
  if who=='news_bear' and m>0:
   wrist.x+=.073+.012*tidy
   wrist.y-=.054*tidy
   direction.x+=.21*tidy
  arm=side+'UpperArm';lo=side+'LowerArm';hand=side+'Hand'
  delta=wrist-joint(b,q,arm,centre)
  length=(b[arm].length+b[lo].length)*.985
  if delta.length>length:delta=delta.normalized()*length
  chain(b,q,arm,lo,delta,Vector((m*.98,.37,-.74)))
  # Parallel transport the wrist out of the forearm, avoiding Euler discontinuities.
  fwd=(b[hand].tail_local-b[hand].head_local).normalized()
  hand_q=q[lo]
  # Define the palm frame from the finger fan so the roll remains stable at full reach.
  lateral=b[side+'LittleProximal'].head_local-b[side+'IndexProximal'].head_local
  def axes(y,x):
   y=y.normalized()
   z=x.cross(y).normalized()
   return Matrix((y.cross(z),y,z)).transposed().to_quaternion()
  pole=Vector((0,0,-1)) if film or m<0 else Vector((1,0,.07))
  if film and m>0:pole=Vector((.05,1,0))
  q[hand]=Quaternion(direction.normalized(),m*.38*roll)@axes(direction,pole*m)@axes(fwd,lateral).inverted()
  for key in [n for n in q if n.startswith(side) and n.endswith(('Proximal','Intermediate','Distal'))]:
   u=b[key].matrix_local.to_quaternion()
   tilt=(12 if key.endswith('Proximal') else 24 if key.endswith('Intermediate') else 37)*curl
   q[key]=q[hand]@u@rot(tilt*(.3 if 'Thumb' in key else 1))@u.inverted()
 set_rotations(rig,q)
 rig.pose.bones['Hips'].location=b['Hips'].matrix_local.inverted()@centre
 bpy.context.view_layer.update()

spec={'reporter_ask':(90,'offer 25 | return 61',True),'reporter_wow':(45,'surprise 10',False),'reporter_hair':(36,'sweep 15',False),'camera_film':(96,'pan 10 | settle 75',True)}
rows=[]
for name,who in [(n,person) for n in spec for person in (['news_camera','news_leopard'] if n.startswith('camera') else ['news_reporter','news_tigress','news_bear','news_jackal'])]:
 end,events,loop=spec[name]
 clip=name if who in ['news_camera','news_reporter'] else name+'_'+who[5:]
 bpy.ops.wm.open_mainfile(filepath=str(root/f'Art/Rig/{who}_rigged.blend'))
 rig=bpy.data.objects[who].parent
 scene=bpy.context.scene;scene.render.fps=30
 obj,ids,rgb=model()
 pics=[];worst=0;delta=0
 for frame in range(end+1):
  scene.frame_set(frame)
  pose(rig,name,frame,end)
  st=world(rig)
  if not frame:initial=st
  for side in ['Left','Right']:
   for k in ['Foot','Toes']:
    key=side+k;worst=max(worst,(st[key].translation-initial[key].translation).length)
   if frame:
    key=side+'Hand'
    angle=math.degrees(st[key].to_quaternion().rotation_difference(prev[key].to_quaternion()).angle)
    delta=max(delta,min(angle,360-angle))
  prev=st
  for p in rig.pose.bones:
   if not p.bone.use_deform:continue
   p.keyframe_insert('rotation_quaternion',frame=frame,group=p.name)
   if p.name=='Hips':p.keyframe_insert('location',frame=frame,group=p.name)
  if frame<end:
   v=np.vstack([points(ob) for ob in obj])
   pics.append(np.hstack([raster(v,ids,rgb,d,104,134) for d in [(0,-5,.55),(-5,0,.55),(0,5,1)]]))
 print('TEST',clip,'drift mm',worst*1000,'max wrist delta',delta,'seam',gap(initial,st),flush=True)
 assert worst<.001 and (not loop or gap(initial,st)[0]<1e-5)
 while len(pics)%6:pics.append(np.full_like(pics[0],237))
 (folder/'review').mkdir(exist_ok=True)
 png(folder/'review'/(clip+'.png'),np.vstack([np.hstack(pics[i:i+6]) for i in range(0,len(pics),6)]))
 save(rig,str(folder/(clip+'.fbx')),0,end,loop)
 rows.append((clip,who,end,end/30,'yes' if loop else 'no',events,round(worst*1000,5)))
with (folder/'clips.csv').open('w',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow('clip rig last_frame seconds loop events max_foot_drift_mm'.split());w.writerows(rows)

import check_overlap as check
for actor in sorted(set(row[1] for row in rows)):
 print('TEST checking',actor,flush=True)
 if check.main(str(root/f'Art/Rig/{actor}_rigged.blend'),[str(folder/(row[0]+'.fbx')) for row in rows if row[1]==actor]):raise RuntimeError(actor)
