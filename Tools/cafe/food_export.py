"""Shared food atlas. Called by Tools/to_unity.py cafe_food."""
from pathlib import Path
import shutil
import bpy

def export(root, out, details):
    root = Path(root)
    dest = Path(out)/'cafe_food'
    dest.mkdir(parents=True,exist_ok=True)
    for glb in sorted((root/'Art/Models/cafe_food').glob('*.glb')):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(glb))
        mesh, = [o for o in bpy.data.objects if o.type=='MESH']
        assert len(mesh.data.uv_layers)==1
        mesh.data.materials.clear()
        mesh.data.materials.append(bpy.data.materials.new('cafe_food'))
        mesh.name=mesh.data.name=glb.stem
        bpy.ops.export_scene.fbx(filepath=str(dest/(glb.stem+'.fbx')),
             object_types={'MESH'},apply_scale_options='FBX_SCALE_ALL',
             axis_forward='-Z',axis_up='Y',bake_space_transform=True,
             bake_anim=False,use_tspace=True,mesh_smooth_type='FACE',path_mode='STRIP')
    for picture in (root/'Art/UI/cafe').glob('food_*.png'):
        shutil.copy2(picture,dest/picture.name)
    details('cafe_food')
    print('PASS cafe_food export',len(list(dest.glob('*.fbx'))))
