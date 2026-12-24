"""Bake seated guest performances from the supplied town_uncle rig. Run from repository root."""
import bpy,sys,math,json,csv
from pathlib import Path
from mathutils import Vector, Euler, Quaternion, Matrix
from math import sin,cos,pi,tau,radians
import numpy as np
root=Path.cwd()
folder=root/'Art/Animations/people';folder.mkdir(exist_ok=True,parents=True)
sys.path[:0]=[str(root/'Tools'),str(root/'Art/Animations/cafe/source')]
from retarget_bvh import joint,chain,set_rotations
from export_clip import save,world,gap
from skin_sheet import render as raster,model,points,png
def rot(x=0,y=0,z=0):
 return Euler(tuple(map(radians,(x,y,z)))).to_quaternion()
def ease(a,b):
 u=max(0,min(1,(frame-a)/(b-a)));return u*u*(3-2*u)
def pulse(a,b,c,d):return ease(a,b)-ease(c,d)
def pose(rig,name,frame,end):
 b=rig.data.bones
 q={p.name:Quaternion() for p in b if p.use_deform}
 t=tau*frame/end
 inhale=.5-.5*cos(t)
 talk=name=='talk';look=name=='look';eat=name=='eat';drink=name=='drink'
 notice=pulse(8,23,61,87)*look
 answer=pulse(6,21,62,89)*talk
 reach=pulse(3,18,60,83)*(eat or drink)
 lift=pulse(21,40,52,72)*(eat or drink)
 chew=pulse(45,53,76,86)*eat
 glance=pulse(24,41,59,90)*(name=='idle')
 touch=pulse(25,39,55,74)*look
 pitch=6+2*inhale+12*reach-8*lift+4*answer-3*notice
 yaw=-27*notice+13*answer+5*glance
 centre=Vector((.008*sin(t)+.018*notice,.045,.577+.002*inhale))
 q['Hips']=rot(3,1.25*sin(t),.06*yaw)
 q['Spine']=rot(.36*pitch,.6*sin(t),.35*yaw)
 q['Chest']=rot(.7*pitch,1.3*sin(t),.64*yaw)
 q['UpperChest']=rot(pitch,3*notice+1.2*sin(t),yaw)
 nod=3.6*sin(3*t+.3)*answer+2.1*sin(6*t)*chew
 scan=-18*pulse(3,15,58,80)*look+8*glance+6*answer+1.7*sin(t)
 q['Neck']=rot(.7*pitch+nod*.4,2*sin(t),yaw+.42*scan)
 q['Head']=rot(3+1.6*sin(t)+nod+12*reach-lift*(26 if drink else 10)-6*notice,4*notice-3*answer+sin(t),yaw+scan)
 for side,m in [('Left',1),('Right',-1)]:
  foot=Vector((m*.164,-.339+.017*m,.089))
  chain(b,q,side+'UpperLeg',side+'LowerLeg',foot-joint(b,q,side+'UpperLeg',centre),Vector((.095*m,-1,.14)))
  # Keep both sandal soles fixed over the entire cycle.
  q[side+'Foot']=q[side+'Toes']=rot(0,0,3*m)
  wrist=Vector((m*(.189+.004*sin(t)),-.276+.015*m,.662+.003*cos(t)))
  curl=.52
  direction=Vector((-.22*m,-.96,-.19))
  if m<0:
   if eat or drink:
    wrist=wrist.lerp(Vector((-.179,-.408,.83 if drink else .797)),reach)
    wrist=wrist.lerp(Vector((-.128 if drink else -.101,-.417 if drink else -.41,1.066 if drink else 1.031)),lift)
    direction=direction.lerp(Vector((.63,-.73,-.19)),reach).lerp(Vector((.81,.38,.42)),lift)
    curl+=.8*pulse(14,23,64,75)
   if talk:
    wrist+=Vector((-.067+.045*sin(3*t),-.057+.025*cos(3*t),.216+.053*sin(3*t)))*answer
    direction=direction.lerp(Vector((.45,-.76,.32)),answer)
   if look:
    wrist=wrist.lerp(Vector((-.212,-.308,1.02)),touch)
    direction=direction.lerp(Vector((.57,.12,.75)),touch)
  else:
   if look:
    nudge=pulse(44,54,57,64)+.9*pulse(63,70,72,84)
    wrist+=Vector((.183,.042,.122))*nudge
   if talk:wrist+=Vector((.038,-.03,.055))*pulse(31,43,46,68)
  arm=side+'UpperArm';lo=side+'LowerArm';hand=side+'Hand'
  delta=wrist-joint(b,q,arm,centre)
  length=(b[arm].length+b[lo].length)*.985
  if delta.length>length:delta=delta.normalized()*length
  chain(b,q,arm,lo,delta,Vector((m*.98,.37,-.74)))
  # Parallel transport the wrist out of the forearm, avoiding Euler discontinuities.
  fwd=(b[hand].tail_local-b[hand].head_local).normalized()
  hand_q=q[lo]
  roll=1-max(lift,reach,answer,touch) if m<0 else (1-.85*nudge if look else 1)
  q[hand]=Quaternion(direction.normalized(),m*1.22*roll)@(hand_q@fwd).rotation_difference(direction.normalized())@hand_q
  for key in [n for n in q if n.startswith(side) and n.endswith(('Proximal','Intermediate','Distal'))]:
   u=b[key].matrix_local.to_quaternion()
   tilt=(12 if key.endswith('Proximal') else 24 if key.endswith('Intermediate') else 37)*curl
   q[key]=q[hand]@u@rot(tilt*(.3 if 'Thumb' in key else 1))@u.inverted()
 set_rotations(rig,q)
 rig.pose.bones['Hips'].location=b['Hips'].matrix_local.inverted()@centre
 bpy.context.view_layer.update()
spec={'idle':(120,''),'talk':(96,'gesture 32'),'look':(96,'notice 15 | nudge 54 | nudge 70'),'eat':(90,'take 18 | bite 41'),'drink':(90,'take 18 | sip 41 | back 72')}
rows=[]
for name,(end,events) in spec.items():
 bpy.ops.wm.open_mainfile(filepath=str(root/'Art/Rig/town_uncle_rigged.blend'))
 rig=bpy.data.objects['town_uncle'].parent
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
 print('TEST',name,'drift mm',worst*1000,'max wrist delta',delta,'seam',gap(initial,st),flush=True)
 assert worst<.001
 while len(pics)%6:pics.append(np.full_like(pics[0],237))
 (folder/'review').mkdir(exist_ok=True)
 png(folder/'review'/('sit_'+name+'.png'),np.vstack([np.hstack(pics[i:i+6]) for i in range(0,len(pics),6)]))
 clip='people_sit_'+name
 save(rig,str(folder/(clip+'.fbx')),0,end,True)
 rows.append((clip,end,end/30,'yes',events,round(worst*1000,5)))
with (folder/'clips.csv').open('w',newline='') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow('clip last_frame seconds loop events max_foot_drift_mm'.split());w.writerows(rows)
