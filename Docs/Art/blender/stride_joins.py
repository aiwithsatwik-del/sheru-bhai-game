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
   print(' ',side,'knee degrees',' '.join(f'{x:.1f}' for x in bend),file=log)

