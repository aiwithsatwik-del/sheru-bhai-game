"""Paint-over pictures for a texture kit: each material in one flat colour, straight-on views.
Usage: python kit_views.py MODEL.glb OUT_DIR [MATERIAL_MAP.png]"""
import bpy, sys, os, json
from mathutils import Vector
glb, out = sys.argv[1:3]; mp = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(out, exist_ok=True)
FLAT = {'stone': (230,200,150), 'marble': (120,40,160), 'gold': (255,200,0), 'glass': (0,190,230), 'wood': (150,75,20), 'black': (60,60,60), 'hedge': (40,170,40), 'glasses_black': (255,0,200)}
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); S = bpy.context.scene
for m in bpy.data.materials:
    n = m.node_tree; e = n.nodes.new('ShaderNodeEmission'); c = FLAT.get('gold' if m.name.startswith('gold') else m.name)
    if c: e.inputs[0].default_value = [((x/255+.055)/1.055)**2.4 if x > 10 else x/255/12.92 for x in c]+[1]
    elif mp: t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(mp); t.interpolation = 'Closest'; n.links.new(t.outputs[0], e.inputs[0])
    n.links.new(e.outputs[0], [x for x in n.nodes if x.type == 'OUTPUT_MATERIAL'][0].inputs[0])
P = [o.matrix_world@Vector(c) for o in S.objects if o.type == 'MESH' for c in o.bound_box]
lo, hi = [Vector([f(p[i] for p in P) for i in range(3)]) for f in (min, max)]; c = (lo+hi)/2; d = hi-lo
S.render.engine = 'CYCLES'; S.cycles.samples = 4; S.render.film_transparent = True; S.view_settings.view_transform = 'Standard'; info = {}
for v, a, w, h in (('front',(0,-1,0),d.x,d.z),('back',(0,1,0),d.x,d.z),('left',(1,0,0),d.y,d.z),('right',(-1,0,0),d.y,d.z),('top',(0,-.0001,1),d.x,d.y)):
    cam = bpy.data.cameras.new(v); cam.type = 'ORTHO'; cam.ortho_scale = max(w, h)*1.04; cam.clip_end = 1000; o = bpy.data.objects.new(v, cam); S.collection.objects.link(o)
    o.location = c+Vector(a)*200; o.rotation_euler = (-Vector(a)).to_track_quat('-Z', 'Y').to_euler(); S.camera = o; k = 2048/max(w, h)
    S.render.resolution_x, S.render.resolution_y = int(w*k*1.04), int(h*k*1.04); cam.sensor_fit = 'AUTO'
    S.render.filepath = f'{out}/view_{v}.png'; bpy.ops.render.render(write_still=True); info[v] = {'centre': list(o.location), 'metres_across_long_side': cam.ortho_scale}
json.dump(info, open(f'{out}/views.json', 'w'), indent=1)
