from pathlib import Path
import numpy as np,bpy,os,shutil,traceback,sys,json
root=Path(__file__).resolve().parents[3];tmp=Path(os.environ['TEMP'])/'ride33';tmp.mkdir(exist_ok=True)
log=(tmp/'source.log').open('w')
def note(*s):print(*s,file=log,flush=True)
try:
 for model,path in [('rig','Rig/sheru_rigged'),('guard','Rig/gorilla_bodyguard_rigged')]:
  base=Path(os.environ.get('SHERU_SYNC',str(root)))
  dest=tmp/(model+'.blend');shutil.copyfile(base/'Art'/(path+'.blend'),dest)
  bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False)
  names=['world'];data={}
  if model!='bike':
   rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
   for b in rig.data.bones:
    if b.use_deform:
     names.append(b.name)
     data[b.name]=[b.parent.name if b.parent else '',np.array(b.matrix_local).tolist(),b.length]
   (tmp/('bones.json' if model=='rig' else 'guard_bones.json')).write_text(json.dumps(data))
   note(rig.matrix_world,names)
  sections=[]
  for o in bpy.context.scene.objects:
   if o.type!='MESH' or o.hide_render:continue
   m=o.data;m.calc_loop_triangles()
   note(o.name,len(m.vertices),len(m.loop_triangles),o.parent_bone,[a.name for a in m.materials])
   tris=np.array([t.vertices[:] for t in m.loop_triangles]);loop=np.array([t.loops[:] for t in m.loop_triangles]);pts=np.array([(o.matrix_world@v.co)[:] for v in m.vertices])
   skin=np.zeros((len(pts),4),int);wei=np.zeros_like(skin,dtype=float)
   vg=[v.name for v in o.vertex_groups]
   for i,v in enumerate(m.vertices):
    pairs=sorted([(g.weight,names.index(vg[g.group])) for g in v.groups if vg[g.group] in names],reverse=True)[:4]
    if not pairs:pairs=[(1.,names.index(o.parent_bone) if o.parent_bone in names else 0)]
    for j,(w,b) in enumerate(pairs):skin[i,j]=b;wei[i,j]=w
   wei/=np.maximum(wei.sum(1,keepdims=True),1e-8)
   uv=np.array([a.uv[:] for a in m.uv_layers[0].data])[loop] if m.uv_layers else np.zeros((len(loop),3,2))
   col=np.ones((len(loop),3,3))
   if model=='bike':col=np.array([a.color[:3] for a in m.color_attributes['Finish'].data])[loop]**.4545
   img=''
   if model!='bike':
    for mat in m.materials:
     if mat.node_tree:
      for n in mat.node_tree.nodes:
       if n.type=='TEX_IMAGE' and n.image:
        im=n.image;note(' tex',im.name,im.colorspace_settings.name)
        if im.colorspace_settings.name=='sRGB' and im.size[0] and not img:
         img=model+im.name;im.save(filepath=str(tmp/(img+'.png')))
   pieces=tmp/(model+str(len(sections))+'.npz')
   np.savez(pieces,P=pts,F=tris,B=skin,W=wei,U=uv,C=col,im=img,label=o.name)
   sections.append(pieces.name)
  (tmp/(model+'.json')).write_text(json.dumps(sections))
 note('DONE')
except:note(traceback.format_exc())
