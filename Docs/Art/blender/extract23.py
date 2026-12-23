"""Blender G23 extraction and official UV checks. No mesh edits."""
from pathlib import Path
import bpy,numpy as np,sys,os,traceback,contextlib,subprocess
root=Path(__file__).resolve().parents[3];tmp=Path(os.environ['TEMP'])
models=root/'Art/Models'
sys.path.append(os.environ['PIL_SITE'])
log=(tmp/'extract23.log').open('w')
def note(*s):print(*s,file=log,flush=True)
try:
 check=(root/'Tools/check_uv.py').read_text(encoding='utf-8-sig')
 if '--machine' not in check:check=subprocess.check_output(['git','show','7386b84:Tools/check_uv.py'],cwd=root).decode('utf-8-sig')
 for name,tex,lim in [('bike_sport',1024,160),('car_gold_sport',2048,120),('fountain',1024,40),('palm',512,0)]:
  dest=root/'Art/Textures'/name;dest.mkdir(exist_ok=True)
  bpy.ops.wm.open_mainfile(filepath=str(models/(name+'.blend')),load_ui=False)
  ps=[];ns=[];cols=[];uv=[];detail=[];part=[];mat=[];smooth=[]
  for ob in bpy.context.scene.objects:
   if ob.type!='MESH':continue
   me=ob.data;me.calc_loop_triangles()
   note(name,ob.name,[a.name for a in me.uv_layers],[m.name for m in me.materials],[a.name for a in me.color_attributes])
   a=me.color_attributes['Finish']
   for t in me.loop_triangles:
    verts=t.vertices
    ps.append([tuple(ob.matrix_world@me.vertices[i].co) for i in verts])
    ns.append([tuple((ob.matrix_world.to_3x3()@me.corner_normals[i].vector).normalized()) for i in t.loops])
    cols.append(a.data[t.loops[0] if a.domain=='CORNER' else verts[0]].color[:3])
    uv.append([me.uv_layers[0].data[i].uv[:] for i in t.loops])
    detail.append([me.uv_layers[-1].data[i].uv[:] for i in t.loops])
    part.append(ob.name);mat.append(me.materials[t.material_index].name)
  note('images',[(im.name,im.size[:]) for im in bpy.data.images if im.users])
  np.savez(tmp/(name+'_tri.npz'),P=ps,N=ns,C=cols,U=uv,D=detail,O=part,M=mat)
  if lim:
   sys.argv=['check_uv.py',str(models/(name+'.glb')),'--tex',str(tex),'--max-islands',str(lim),'--machine']
   import io
   with contextlib.redirect_stdout(io.StringIO()) as stream:exec(compile(check,'check_uv.py','exec'),{'__name__':'__main__'})
   report='\n'.join(x for x in stream.getvalue().splitlines() if x.startswith(('ok ','FIX ','PASS','FAIL','     ')))
   note(report)
   (dest/'uv_report.txt').write_text(report+'\n')
 note('DONE')
except BaseException:note(traceback.format_exc())
