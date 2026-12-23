import bpy,os,traceback
from pathlib import Path
root=Path(__file__).resolve().parents[3]
with (Path(os.environ['TEMP'])/'sheru_reimport.txt').open('w') as log:
 try:
  for path in sorted((root/'Art/Animations').glob('sheru_*.fbx')):
   bpy.ops.wm.read_factory_settings(use_empty=True)
   bpy.context.scene.render.fps=30
   bpy.ops.import_scene.fbx(filepath=str(path),anim_offset=0)
   arm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
   assert len(arm.data.bones)==55 and not any(o.type=='MESH' for o in bpy.context.scene.objects)
   a=arm.animation_data.action
   print(path.name,len(arm.data.bones),tuple(a.frame_range),file=log)
  print('PASS',file=log)
 except BaseException:traceback.print_exc(file=log)
