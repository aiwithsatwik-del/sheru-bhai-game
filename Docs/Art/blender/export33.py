"""Bake solved joint tracks on the unmodified shared rig with Claude's exporter."""
from pathlib import Path
import sys,os,csv,bpy,numpy as np,json,re,contextlib,io,traceback
root=Path(__file__).resolve().parents[3];tmp=Path(os.environ['TEMP'])/'ride33'
dest=root/'Art/Animations'
sys.path.insert(0,str(root/'Tools'));sys.dont_write_bytecode=True
import export_clip
spec=json.loads((tmp/'spec.json').read_text())
order=['world']+list(json.loads((tmp/'bones.json').read_text()))
log=(tmp/'export.log').open('w')
def note(*s):print(*s,file=log,flush=True)
def scrub(path):
 buf=bytearray(path.read_bytes())
 for match in re.finditer(rb'(?i)[A-Z]:[\\/][^\x00\n\r]{1,270}?rig\.blend|/foobar\.fbx|Blender \(stable FBX IO\)(?: - [\d.]+ - [\d.]+)?|Blender Foundation',buf):
  off=match.start();n=len(match[0])
  if int.from_bytes(buf[off-4:off],'little')==n:buf[off:off+n]=b' '*n
 assert not re.search(rb'(?i)[a-z]:[\\/]Users[\\/]',buf)
 path.write_bytes(buf)
def bake(name):
 bpy.ops.wm.open_mainfile(filepath=str(tmp/'rig.blend'),load_ui=False)
 rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
 assert [b.name for b in rig.data.bones if b.use_deform]==order[1:]
 rig.animation_data_clear()
 for ob in list(bpy.context.scene.objects):
  if ob!=rig:ob.hide_set(True)
 n,loop,speed,events=spec[name];d=np.load(tmp/(name+'.npz'))
 rot,loc=d['rot'],d['loc']
 for i,k in enumerate(order[1:],1):
  b=rig.pose.bones[k];b.rotation_mode='QUATERNION'
  for con in b.constraints:con.influence=0
  for f in range(n+1):
   b.rotation_quaternion=rot[f,i].tolist();b.keyframe_insert('rotation_quaternion',frame=f)
   if i==1:
    b.location=loc[f].tolist();b.keyframe_insert('location',frame=f)
 buf=io.StringIO();path=tmp/('sheru_'+name+'.fbx')
 with contextlib.redirect_stdout(buf):frames=export_clip.save(rig,str(path),0,n,loop)
 actual=np.array([[np.array(frame[k]) for k in order[1:]] for frame in frames.values()])
 err=np.max(np.abs(actual-d['W'][:,1:]))
 stats=[v for v in buf.getvalue().splitlines() if v.startswith(('bake error','loop gap','lowest toe'))]
 note(name,*stats,'source delta',round(err,6))
 assert err<.0002 and float(next(v for v in stats if v.startswith('bake error')).split()[2])<.1
 scrub(path);(dest/path.name).write_bytes(path.read_bytes())
 return [name,n,round(n/30,4),'yes' if loop else 'no',speed,events,' | '.join(stats)]
try:
 path=dest/'clips.csv';head,*records=list(csv.reader(path.open()));rows={row[0]:row for row in records}
 for name in sys.argv[sys.argv.index('--')+1:] or spec:
  rows[name]=bake(name)
  with path.open('w',newline='') as file:
   writer=csv.writer(file);writer.writerow(head);writer.writerows(rows.values())
 note('DONE')
except BaseException:note(traceback.format_exc());raise
