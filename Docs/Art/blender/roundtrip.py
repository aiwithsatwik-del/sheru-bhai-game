import bpy,json,traceback
from pathlib import Path
from mathutils import Vector
out=Path(__file__).resolve().parents[3]/'Art'/'Models'
results={}
try:
 for model in ['bike_sport','car_gold_sport','fountain','palm']:
  spec=json.loads((out/(model+'.json')).read_text())
  for ext in ['blend','glb']:
   path=str(out/(model+'.'+ext))
   if ext=='blend':bpy.ops.wm.open_mainfile(filepath=path,load_ui=False)
   else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
   bpy.context.view_layer.update()
   objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
   assert set(o.name for o in objs)==set(spec['objects'])
   points=[]
   for o in objs:
    assert len(o.data.uv_layers)>0
    assert (o.matrix_world.translation-Vector(spec['objects'][o.name]['pivot'])).length<.0001, o.name
    assert max(abs(x-1) for x in o.scale)<.00001
    assert o.matrix_world.to_quaternion().angle<.0001
    assert o.data.color_attributes
    points.extend(o.matrix_world@v.co for v in o.data.vertices)
   dims=[round(max(v)-min(v),4) for v in zip(*points)]
   n=sum(len(o.data.loop_triangles) for o in objs)
   assert n==spec['triangles'] and n<=spec['limit']
   assert len(set(m.name for o in objs for m in o.data.materials))<=3
   results[model+'.'+ext]=dict(triangles=n,objects=len(objs),dimensions_m=dims,pivots_and_transforms='pass',color_and_uv='pass')
  assert results[model+'.blend']==results[model+'.glb']
except:
 results['errors']=traceback.format_exc()
finally:
 (out/'roundtrip.json').write_text(json.dumps(results,indent=2))

