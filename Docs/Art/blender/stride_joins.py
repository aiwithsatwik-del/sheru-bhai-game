"""Run in Blender after export. Compare both ends of the transitions after FBX reimport."""
import bpy,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[3]/'Art/Animations'
def poses(name):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 scene=bpy.context.scene
 scene.render.fps=30
 bpy.ops.import_scene.fbx(filepath=str(root/('sheru_'+name+'.fbx')),anim_offset=0)
 rig=next(o for o in scene.objects if o.type=='ARMATURE')
 first,last=map(round,rig.animation_data.action.frame_range)
 out=[]
 for i in range(first,last+1):
  scene.frame_set(i)
  out.append({b.name:np.array(rig.matrix_world@b.matrix) for b in rig.pose.bones})
 return out
def compare(a,b):
 assert set(a)==set(b)
 delta=max(np.max(abs(a[k]-b[k])) for k in a)
 assert delta<.00005,delta
 return delta
with (root/'review/stride_joins.txt').open('w') as log:
 entry={}
 for k in ('walk','run','sprint','walk_start','walk_stop','run_start','run_stop','walk_to_run','run_to_walk'):
  frames=poses(k)
  if k=='walk_start':entry['idle']=frames[0]
  if '_' not in k:entry[k]=frames[0];a=b=k
  elif '_to_' in k:a,b=k.split('_to_')
  elif k.endswith('start'):a,b='idle',k.split('_')[0]
  else:a,b=k.split('_')[0],'idle'
  diff=max(compare(frames[0],entry[a]),compare(frames[-1],entry[b]))
  print(k,len(frames),'samples including endpoint,',len(frames[0]),'bones, max join matrix delta',f'{diff:.7f}','PASS',file=log)
  for side in ['Left','Right']:
   u,v=[np.array([frame[side+part+'Leg'][:3,1] for frame in frames]) for part in ['Upper','Lower']]
   bend=np.degrees(np.arccos(np.clip(np.sum(u*v,axis=1)/(np.linalg.norm(u,axis=1)*np.linalg.norm(v,axis=1)),-1,1)))
   if k in ['walk','run','sprint']:
    speed,last,width={'walk':(1.5,18,.11),'run':(4.9,6,.07),'sprint':(7.5,4,.07)}[k]
    phase=0 if side=='Left' else (len(frames)-1)//2
    group=[frames[(j+phase)%(len(frames)-1)] for j in range(last+1)]
    ankle=np.array([frame[side+'Foot'][:3,3] for frame in group])
    toe=np.array([frame[side+'Toes'][:3,3] for frame in group])
    # The rest toe pivots differ slightly on the two boots.
    fore=.170 if side=='Left' else .163
    yaw=np.radians({'walk':(4.3,-.92),'run':(1.2,2.1),'sprint':(.5,2.7)}[k][int(side=='Right')])
    fore_axis=(ankle[:,1]-toe[:,1])*np.cos(yaw)-(ankle[:,0]-toe[:,0])*np.sin(yaw)
    pitch=np.arctan2(ankle[:,2]-toe[:,2],fore_axis)-np.arctan2(.075,fore)
    lever=np.where(pitch<0,.056*(1-np.cos(pitch))-.103*np.sin(pitch),-fore*(1-np.cos(pitch))-.075*np.sin(pitch))
    anchor=ankle[:,1]-np.cos(yaw)*lever
    drift=np.ptp(anchor-np.arange(len(group))*speed/30)
    print(' ',side,'anchor m/s range',np.round([min(np.diff(anchor))*30,max(np.diff(anchor))*30],5),'travel-space drift mm',round(drift*1000,4),'stance cm',round(np.mean(abs(ankle[:,0]+np.sin(yaw)*lever))*100,2),file=log)
    assert drift<.00005 and max(abs(abs(ankle[:,0]+np.sin(yaw)*lever)-width))<.00005
   print(' ',side,'knee degrees',' '.join(f'{x:.1f}' for x in bend),file=log)
