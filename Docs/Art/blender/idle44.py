"""Read the actual idle entry for clean local-rotation blends, no changes to the rig."""
import bpy,numpy as np,os,json
from pathlib import Path
root=Path(__file__).resolve().parents[3]/'Art/Animations'
tmp=Path(os.environ['TEMP'])/'ride33'
def read(name):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.context.scene.render.fps=30
 bpy.ops.import_scene.fbx(filepath=str(root/('sheru_'+name+'.fbx')),anim_offset=0)
 rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
 keys=list(json.loads((tmp/'bones.json').read_text()))
 frames=[]
 for f in range(round(rig.animation_data.action.frame_range[1])+1):
  bpy.context.scene.frame_set(f)
  frames.append(np.array([np.eye(4)]+[np.array(rig.matrix_world@rig.pose.bones[k].matrix) for k in keys]))
 return np.array(frames)
if '--' not in __import__('sys').argv:
 np.save(tmp/'idle44.npy',read('idle')[0])
else:
 files=__import__('sys').argv
 with (tmp/'joins44.log').open('w') as log:
  for name in files[files.index('--')+1:]:
   W=read(name)
   raw=np.load(tmp/(name+'.npz'))['W']
   gap=abs(W-raw).max()
   print(name,len(W),'FBX reimport matrix error',round(gap,7),file=log,flush=True)
   assert gap<.00006
