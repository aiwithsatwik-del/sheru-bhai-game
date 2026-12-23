"""Bakes the 8,000-triangle lion head's detail into normal maps for its light versions.
Usage: python bake_lion.py LION.npz OUT_DIR"""
import bpy, sys, os, numpy as np
src, out = sys.argv[-2:]; os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
S.render.engine = 'CYCLES'; S.cycles.samples = 4
L = np.load(src)
def obj(t):
    V, F = L[f'v{t}'], L[f'f{t}']; me = bpy.data.meshes.new(str(t)); me.from_pydata(V.tolist(), [], F.tolist())
    uv = me.uv_layers.new(name='UVMap').data
    for i, l in enumerate(me.loops): c = me.vertices[l.vertex_index].co; uv[i].uv = (c.x+.5, c.z+.5)
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(str(t), me); S.collection.objects.link(o); return o
hi = obj(8000); hi.data.materials.append(bpy.data.materials.new('h'))
for t in (40, 100, 350, 1200):
    lo = obj(t); m = bpy.data.materials.new('b'); m.use_nodes = True; lo.data.materials.append(m)
    im = bpy.data.images.new(f'lion_{t}_normal', 512, 512); im.colorspace_settings.name = 'Non-Color'
    n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = im; m.node_tree.nodes.active = n
    bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
    bpy.ops.object.bake(type='NORMAL', use_selected_to_active=True, cage_extrusion=.08, max_ray_distance=.2, margin=8)
    im.filepath_raw = f'{out}/lion_{t}_normal.png'; im.file_format = 'PNG'; im.save(); lo.hide_render = True
