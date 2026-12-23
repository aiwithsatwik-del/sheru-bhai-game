"""Builds the mansion, lion gate and wall as light, reusable pieces.
Usage: python build_estate.py LION.npz OUT_DIR LOD      (LOD 0 close, 1 medium, 2 far)
Sizes are in metres. Fronts face -Y. Repeated pieces share one mesh."""
import bpy, sys, os, math, json, numpy as np
LION, OUT, LOD = sys.argv[-3], sys.argv[-2], int(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
COL = {'stone': (.80,.70,.56), 'marble': (.012,.011,.012), 'gold': (.83,.55,.16), 'glass': (.05,.09,.13),
       'wood': (.13,.045,.015), 'black': (.015,.015,.017), 'hedge': (.05,.13,.02)}
TILE = {'stone': 4, 'marble': 6}          # metres covered by one texture repeat
MAT = {}
for n, c in COL.items():
    m = bpy.data.materials.new(n); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Metallic'].default_value = 1. if n == 'gold' else 0.
    p.inputs['Roughness'].default_value = {'gold': .28, 'marble': .12, 'glass': .05, 'stone': .75, 'wood': .4, 'black': .4}.get(n, .9)
    MAT[n] = m

for t in (40, 100, 350, 1200):                       # lion heads carry a baked normal map
    m = MAT['gold'].copy(); m.name = f'gold_lion_{t}'; MAT[m.name] = m; N = m.node_tree
    i = N.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(f'{os.path.dirname(os.path.abspath(LION))}/lion_{t}_normal.png'); i.image.colorspace_settings.name = 'Non-Color'
    k = N.nodes.new('ShaderNodeNormalMap'); N.links.new(i.outputs[0], k.inputs['Color']); N.links.new(k.outputs[0], N.nodes['Principled BSDF'].inputs['Normal'])

class Piece:
    """Collects quads, then becomes one mesh with real-size UVs."""
    def __init__(s): s.v, s.f, s.m, s.smooth, s.uv = [], [], [], [], []
    def poly(s, pts, mat, smooth=False, uv=None):
        i = len(s.v); s.v += [tuple(p) for p in pts]; s.f.append(tuple(range(i, i+len(pts)))); s.m.append(mat); s.smooth.append(smooth); s.uv.append(uv)
    def box(s, x0, y0, z0, x1, y1, z1, mat, skip=''):
        a = {'f': [(x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1)], 'k': [(x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1)],
             'l': [(x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1)], 'r': [(x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1)],
             't': [(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)], 'b': [(x0,y1,z0),(x1,y1,z0),(x1,y0,z0),(x0,y0,z0)]}
        for k, q in a.items():
            if k not in skip: s.poly(q, mat)
    def lathe(s, prof, n, mat, x=0, y=0, cap=False):
        if n > 6: n = (n, 8, 6)[LOD]
        ring = lambda r, z: [(x+r*math.sin(2*math.pi*i/n), y-r*math.cos(2*math.pi*i/n), z) for i in range(n)]
        for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
            a, b = ring(r0, z0), ring(r1, z1)
            for i in range(n):
                j = (i+1) % n
                if r1 < 1e-6: s.poly([a[i], a[j], (x, y, z1)], mat, True)
                elif r0 < 1e-6: s.poly([(x, y, z0), b[j], b[i]], mat, True)
                else: s.poly([a[i], a[j], b[j], b[i]], mat, True)
        if cap: s.poly(ring(*prof[-1]), mat)
    def profile(s, prof, x0, x1, mat, ends=True):
        """Runs a (y, z) outline from x0 to x1. Outline goes bottom to top."""
        for (y0, z0), (y1, z1) in zip(prof, prof[1:]):
            s.poly([(x0,y0,z0),(x1,y0,z0),(x1,y1,z1),(x0,y1,z1)], mat)
        if ends:
            s.poly([(x1, y, z) for y, z in reversed(prof)], mat); s.poly([(x0, y, z) for y, z in prof], mat)
    def lion(s, size, x, y, z, t):
        t = {1200: (1200, 350, 100), 350: (350, 100, 40)}[t][LOD]; mat = f'gold_lion_{t}'
        L = np.load(LION); V, F = L[f'v{t}'], L[f'f{t}']; o = len(s.v)
        s.v += [(x+a*size, y+b*size*.6, z+c*size) for a, b, c in V.tolist()]
        for f in F.tolist():
            s.f.append(tuple(o+i for i in f)); s.m.append(mat); s.smooth.append(True); s.uv.append([(V[i][0]+.5, V[i][2]+.5) for i in f])
    def frame(s, x0, z0, x1, z1, w, y0, y1, mat):
        if LOD:                             # flat border only
            if LOD == 2 and (mat == 'black' or x1-x0 < 3): return
            for a, b in (((x0,z0),(x1,z0+w)),((x0,z1-w),(x1,z1)),((x0,z0+w),(x0+w,z1-w)),((x1-w,z0+w),(x1,z1-w))):
                s.poly([(a[0],y0,a[1]),(b[0],y0,a[1]),(b[0],y0,b[1]),(a[0],y0,b[1])], mat)
            return
        for a in ((x0,z0,x1,z0+w),(x0,z1-w,x1,z1),(x0,z0+w,x0+w,z1-w),(x1-w,z0+w,x1,z1-w)):
            s.box(a[0], y0, a[1], a[2], y1, a[3], mat, 'kb' if a[1] == z0 else 'k')
    def mesh(s, name):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f)
        used = sorted(set(s.m)); [me.materials.append(MAT[u]) for u in used]
        uv = me.uv_layers.new(name='UVMap').data
        for p, m, sm, u in zip(me.polygons, s.m, s.smooth, s.uv):
            p.material_index = used.index(m); p.use_smooth = sm
            ax = max(range(3), key=lambda i: abs(p.normal[i])); t = TILE.get(m, 1)
            for k, li in enumerate(p.loop_indices):
                c = me.vertices[me.loops[li].vertex_index].co
                uv[li].uv = u[k] if u else ((c.y, c.z) if ax == 0 else (c.x, c.z) if ax == 1 else (c.x, c.y))
                if not u: uv[li].uv = [q/t for q in uv[li].uv]
        import bmesh
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); b.to_mesh(me); b.free()
        return me

G = 4.6; H = 9.2                           # floor height, wing height
P = {}
def piece(name):
    def w(fn): p = Piece(); fn(p); P[name] = p.mesh(name); return fn
    return w
def flat(p, w, h, x0, z0, x1, z1):          # far version: window drawn on the wall
    p.poly([(0,0,0),(w,0,0),(w,0,h),(0,0,h)], 'stone'); p.poly([(x0,-.03,z0),(x1,-.03,z0),(x1,-.03,z1),(x0,-.03,z1)], 'glass')
def hole(p, w, h, x0, z0, x1, z1, d, mat='stone'):
    p.poly([(0,0,0),(x0,0,0),(x0,0,h),(0,0,h)], mat); p.poly([(x1,0,0),(w,0,0),(w,0,h),(x1,0,h)], mat)
    if z0 > 0: p.poly([(x0,0,0),(x1,0,0),(x1,0,z0),(x0,0,z0)], mat)
    p.poly([(x0,0,z1),(x1,0,z1),(x1,0,h),(x0,0,h)], mat)
    p.poly([(x0,0,z0),(x0,d,z0),(x0,d,z1),(x0,0,z1)], mat); p.poly([(x1,d,z0),(x1,0,z0),(x1,0,z1),(x1,d,z1)], mat)
    if z0 == 0: p.poly([(x0,0,z0),(x1,0,z0),(x1,d,z0),(x0,d,z0)], mat)      # windows get a sill instead
    p.poly([(x0,d,z1),(x1,d,z1),(x1,0,z1),(x0,0,z1)], mat)

@piece('wall_plain')
def _(p): p.poly([(0,0,0),(4,0,0),(4,0,G),(0,0,G)], 'stone')
@piece('wall_window')
def _(p):
    if LOD == 2: return flat(p, 4, G, .8, .9, 3.2, 3.7)
    hole(p, 4, G, .8, .9, 3.2, 3.7, .3); p.poly([(.8,.28,.9),(3.2,.28,.9),(3.2,.28,3.7),(.8,.28,3.7)], 'glass')
    p.frame(.8, .9, 3.2, 3.7, .09, .16, .28, 'black'); p.box(1.96, .18, .99, 2.04, .28, 3.61, 'black', 'ktb')
    p.box(.65, -.1, .78, 3.35, .3, .9, 'stone', 'k')
@piece('wall_french_door')
def _(p):
    if LOD == 2: return flat(p, 4, G, 1.1, 0, 2.9, 3.4)
    hole(p, 4, G, 1.1, 0, 2.9, 3.4, .3); p.poly([(1.1,.28,0),(2.9,.28,0),(2.9,.28,3.4),(1.1,.28,3.4)], 'glass')
    p.frame(1.1, 0, 2.9, 3.4, .2, .1, .28, 'wood'); p.box(1.92, .14, .2, 2.08, .28, 3.2, 'wood', 'ktb')
@piece('wall_arch')
def _(p):
    w, h, d, x0, x1, z0, zs, n = 6, H, .5, 1., 5., .8, 5.6, (10, 8, 6)[LOD]; r = 2.
    arc = [(3-r*math.cos(math.pi*i/n), zs+r*math.sin(math.pi*i/n)) for i in range(n+1)]
    p.poly([(0,0,0),(w,0,0),(w,0,z0),(0,0,z0)], 'stone'); p.poly([(0,0,z0),(x0,0,z0),(x0,0,zs),(0,0,zs)], 'stone'); p.poly([(x1,0,z0),(w,0,z0),(w,0,zs),(x1,0,zs)], 'stone')
    p.poly([(0,0,zs),(x0,0,zs)]+[(a,0,b) for a, b in arc[1:n//2+1]]+[(3,0,h),(0,0,h)], 'stone')
    p.poly([(3,0,h)]+[(a,0,b) for a, b in arc[n//2:n]]+[(x1,0,zs),(w,0,zs),(w,0,h)], 'stone')
    path = [(x0,z0)]+arc+[(x1,z0)]
    for (a, b), (c, e) in zip(path, path[1:]): p.poly([(a,0,b),(a,d,b),(c,d,e),(c,0,e)], 'stone')
    p.poly([(x0,0,z0),(x1,0,z0),(x1,d,z0),(x0,d,z0)], 'stone')
    p.poly([(x0,d-.02,z0),(x1,d-.02,z0)]+[(a,d-.02,b) for a, b in reversed(arc)], 'glass')
    if LOD == 2: return
    for x in (2.3, 3.7): p.box(x-.05, d-.15, z0, x+.05, d-.02, zs+1.87, 'black', 'ktb')
    for z in (2.4, 4., 5.6): p.box(x0, d-.12, z-.05, x1, d-.02, z+.05, 'black', 'klr')
    for (a, b), (c, e) in zip(arc, arc[1:]):    # raised stone rim
        o = lambda x, z, k=1.14: (3+(x-3)*k, zs+(z-zs)*k)
        (A, B), (C, E) = o(a, b), o(c, e)
        p.poly([(a,-.1,b),(c,-.1,e),(C,-.1,E),(A,-.1,B)], 'stone'); p.poly([(A,-.1,B),(C,-.1,E),(C,0,E),(A,0,B)], 'stone'); p.poly([(c,-.1,e),(a,-.1,b),(a,0,b),(c,0,e)], 'stone')
    for a, b in ((.72, 1.), (5., 5.28)): p.poly([(a,0,zs),(b,0,zs),(b,-.1,zs),(a,-.1,zs)], 'stone')
@piece('cornice')
def _(p): p.profile([[(0,0),(-.12,.05),(-.12,.3),(-.3,.45),(-.42,.7),(-.42,.95),(0,.95)],[(0,0),(-.12,.3),(-.42,.7),(-.42,.95),(0,.95)],[(0,.2),(-.42,.7),(-.42,.95),(0,.95)]][LOD], 0, 4, 'stone', LOD == 0)
@piece('band')
def _(p): LOD < 2 and p.profile([(0,0),(-.1,.04),(-.1,.26),(0,.3)], 0, 4, 'stone', LOD == 0)
@piece('plinth')
def _(p): LOD < 2 and p.profile([(-.12,0),(-.12,.5),(0,.6)], 0, 4, 'stone', LOD == 0)
@piece('column')
def _(p):
    p.box(-.48, -.48, 0, .48, .48, .42, 'marble', 'b')
    p.lathe([[(.42,.42),(.42,.52),(.34,.62),(.31,2.2),(.28,3.9),(.36,4.02),(.42,4.15)],[(.42,.42),(.34,.62),(.28,3.9),(.42,4.15)],[(.35,.42),(.3,4.15)]][LOD], 12, 'stone'); p.box(-.46, -.46, 4.15, .46, .46, 4.3, 'stone', 't')
@piece('pillar')
def _(p):
    p.box(-.5, -.5, 0, .5, .5, .35, 'stone', 'b'); p.box(-.42, -.42, .35, .42, .42, 3.8, 'stone', 'tb'); p.box(-.5, -.5, 3.8, .5, .5, 4., 'stone', 't')
@piece('railing')
def _(p):
    p.box(0, -.05, .98, 2, .05, 1.08, 'gold', 'lr'); p.box(0, -.035, .1, 2, .035, .16, 'gold', 'lr')
    p.box(-.05, -.06, 0, .05, .06, 1.16, 'gold', 'b')
    if LOD:                                 # thin flat bars, seen from both sides
        for i in range(1, (0, 7, 3)[LOD]):
            x, h = 2*i/(0, 7, 3)[LOD], (0, .022, .03)[LOD]
            p.poly([(x-h,0,.16),(x+h,0,.16),(x+h,0,.98),(x-h,0,.98)], 'gold'); LOD == 1 and p.poly([(x+h,.004,.16),(x-h,.004,.16),(x-h,.004,.98),(x+h,.004,.98)], 'gold')
        return
    for i in range(1, 12):
        x = 2*i/12; p.lathe([(.016,.16),(.034,.5),(.016,.98)] if i % 3 == 0 else [(.018,.16),(.018,.98)], 4, 'gold', x)
@piece('marble_panel_tall')
def _(p):
    p.box(0, -.25, 0, 4, 0, 8.5, 'marble', 'kb'); p.frame(0, 0, 4, 8.5, .1, -.31, -.25, 'gold'); p.lion(3., 2, -.25, 4.7, 1200)
@piece('crown')
def _(p):
    pts = [(-.9,0),(.9,0),(1.05,.85),(.5,.4),(0,1.1),(-.5,.4),(-1.05,.85)]
    f, k = [(x,-.14,z) for x, z in pts], [(x,0,z) for x, z in pts]
    for t in ((0,5,6),(0,1,3),(0,3,5),(1,2,3),(3,4,5)): p.poly([f[i] for i in t], 'gold')
    for i in range(7): j = (i+1) % 7; p.poly([f[i], k[i], k[j], f[j]], 'gold')
    p.box(-.95, -.2, -.22, .95, 0, -.04, 'gold', 'k')
    for x, z in ((-1.05,.95),(0,1.22),(1.05,.95))[:0 if LOD else 3]: p.lathe([(0,z-.12),(.12,z),(0,z+.12)], 6, 'gold', x, -.08)
@piece('front_door')
def _(p):
    p.box(-1.75, -.1, 0, 1.75, .1, 3.75, 'marble', 'kb'); p.frame(-1.75, 0, 1.75, 3.75, .1, -.16, -.1, 'gold')
    for s in (-1, 1):
        a, b = sorted((s*.03, s*1.4)); p.box(a, -.18, .05, b, -.1, 3.4, 'wood', 'kb')
        for z0, z1 in ((.3,1.35),(2.55,3.2))[:(2, 2, 0)[LOD]]: p.frame(a+.18, z0, b-.18, z1, .07, -.22, -.18, 'gold')
        LOD < 2 and p.lion(.72, s*.715, -.18, 1.95, 350); p.box(s*.12-.03, -.3, 1.3, s*.12+.03, -.24, 2.4, 'gold', '')
@piece('car_porch')
def _(p):
    p.box(0, 0, 4., 16, 10.5, 4.9, 'stone', 'k'); p.box(-.2, -.2, 4.75, 16.2, 10.5, 5., 'stone', 'k'); p.box(.5, .5, 5., 15.5, 1.6, 5.6, 'hedge', 'b')
@piece('steps')
def _(p):
    for i in range(3): p.box(-6-.4*i, -4.4-.4*i, .45-.15*(i+1), 6+.4*i, 0, .45-.15*i, 'stone', 'kb')

def letters():
    c = bpy.data.curves.new('sign', 'FONT'); c.body = 'SHERU BHAI'; c.size = 2.0; c.extrude = (.07, .07, 0)[LOD]; c.resolution_u = (2, 1, 1)[LOD]; c.align_x = 'CENTER'; c.space_character = 1.08
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'):
        if os.path.exists(f): c.font = bpy.data.fonts.load(f); break
    o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o); bpy.data.objects.remove(o); me.name = 'sign_letters'; me.materials.clear(); me.materials.append(MAT['gold'])
    if LOD:                                 # drop the hidden backs, merge flat areas
        import bmesh
        b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=.02 if LOD == 1 else .05)
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.z < -.9], context='FACES_ONLY')
        bmesh.ops.dissolve_limit(b, angle_limit=.2 if LOD == 1 else .35, verts=b.verts, edges=b.edges); b.to_mesh(me); b.free()
    me.transform(__import__('mathutils').Matrix.Rotation(math.pi/2, 4, 'X')); return me
P['sign_letters'] = letters()

# ---- gate and wall ----
@piece('gate_pillar')
def _(p):
    p.box(-.8, -.8, 0, .8, .8, .5, 'stone', 'bt'); 
    a, b = [(-.8,-.8,.5),(.8,-.8,.5),(.8,.8,.5),(-.8,.8,.5)], [(-.7,-.7,.6),(.7,-.7,.6),(.7,.7,.6),(-.7,.7,.6)]
    for i in range(4): j = (i+1) % 4; p.poly([a[i], a[j], b[j], b[i]], 'stone')
    p.box(-.7, -.7, .5, .7, .7, 3.7, 'stone', 'bt'); p.box(-.8, -.8, 3.7, .8, .8, 3.85, 'stone', 't'); p.box(-.92, -.92, 3.85, .92, .92, 4.05, 'stone', 't')
    a, b = [(-.92,-.92,4.05),(.92,-.92,4.05),(.92,.92,4.05),(-.92,.92,4.05)], [(-.7,-.7,4.2),(.7,-.7,4.2),(.7,.7,4.2),(-.7,.7,4.2)]
    for i in range(4): j = (i+1) % 4; p.poly([a[i], a[j], b[j], b[i]], 'stone')
    p.poly(b, 'stone')
    p.box(-.46, -.78, 2.05, .46, -.7, 3.1, 'marble', 'klrtb' if LOD == 2 else 'k'); p.frame(-.46, 2.05, .46, 3.1, .05, -.81, -.78, 'gold'); p.lion(.8, 0, -.78, 2.57, 350)
@piece('gate_leaf')
def _(p):                                   # hinge at x=0, 4.2 m wide
    W = 4.2
    p.box(0, -.05, .08, .1, .05, 3.25, 'black', 'b'); p.box(W-.1, -.05, .08, W, .05, 3.25, 'black', 'b')
    for z in (.12, .55, 2.85)[LOD//2:]: p.box(.1, -.035, z, W-.1, .035, z+.08, 'black', 'lr')
    n = (24, 24, 10)[LOD]
    for i in range(1, n):
        x = .05+(W-.1)*i/n
        if LOD:
            h = (0, .022, .034)[LOD]; f = lambda y, s, z0, z1, h, m: p.poly([(x-s*h,y,z0),(x+s*h,y,z0),(x+s*h,y,z1),(x-s*h,y,z1)] if z1 < 3.3 else [(x-s*h,y,z0),(x+s*h,y,z0),(x,y,z1)], m)
            f(-.02, 1, .2, 3.2, h, 'black'); f(-.016, -1, .2, 3.2, h, 'black')
            if LOD == 1: f(-.02, 1, 3.2, 3.5, .05, 'gold'); f(-.016, -1, 3.2, 3.5, .05, 'gold')
            continue
        p.box(x-.02, -.02, .2, x+.02, .02, 3.2, 'black', 'tb')
        p.lathe([(.02,3.2),(.05,3.28),(0,3.5)], 4, 'gold', x)
    NR = (16, 12, 8)[LOD]
    c = [(W/2+.62*math.sin(2*math.pi*i/NR), 1.72+.62*math.cos(2*math.pi*i/NR)) for i in range(NR)]
    k = [(W/2+.56*math.sin(2*math.pi*i/NR), 1.72+.56*math.cos(2*math.pi*i/NR)) for i in range(NR)]
    p.poly([(x,-.09,z) for x, z in reversed(k)], 'black'); p.poly([(x,.07,z) for x, z in c], 'black')
    for i in range(NR):
        j = (i+1) % NR; p.poly([(c[j][0],-.09,c[j][1]),(c[i][0],-.09,c[i][1]),(k[i][0],-.09,k[i][1]),(k[j][0],-.09,k[j][1])], 'gold')
        if LOD < 2: p.poly([(c[i][0],-.09,c[i][1]),(c[j][0],-.09,c[j][1]),(c[j][0],.07,c[j][1]),(c[i][0],.07,c[i][1])], 'gold')
    p.lion(.95, W/2, -.09, 1.7, 350)
@piece('wall_piece')
def _(p):                                   # pier plus 4 m of wall, repeat every 5 m
    if LOD == 2:
        p.box(-.5, -.5, 0, .5, .5, 3., 'stone', 'b'); p.box(.5, -.25, 0, 4.5, .25, 2.6, 'stone', 'lrb'); p.poly([(.85,-.27,.75),(4.15,-.27,.75),(4.15,-.27,2.15),(.85,-.27,2.15)], 'marble'); return
    p.box(-.5, -.5, 0, .5, .5, 2.75, 'stone', 'tb'); p.box(-.6, -.6, 2.75, .6, .6, 2.95, 'stone'); p.box(-.5, -.5, 2.95, .5, .5, 3.05, 'stone', 'b')
    p.box(.5, -.32, 0, 4.5, .32, .45, 'stone', 'lrb'); p.box(.5, -.22, .45, 4.5, .22, 2.4, 'stone', 'lrtb'); p.box(.5, -.32, 2.4, 4.5, .32, 2.6, 'stone', 'lr')
    p.box(.85, -.27, .75, 4.15, -.22, 2.15, 'marble', 'k')

SCN = bpy.context.scene
def coll(n): c = bpy.data.collections.new(n); SCN.collection.children.link(c); return c
def put(c, name, x=0, y=0, z=0, rot=0, sx=1): 
    o = bpy.data.objects.new(name, P[name]); o.location = (x, y, z); o.rotation_euler[2] = math.radians(rot); o.scale[0] = sx; c.objects.link(o); return o
M = coll('mansion')
B = .45                                     # raised floor of the centre block
def bay(x, y, low, up, rot=0):
    put(M, low, x, y, 0, rot); put(M, up, x, y, G, rot)
for i, (lo, up) in enumerate([('wall_plain','wall_window'),('wall_window','wall_window'),('wall_french_door','wall_french_door'),('wall_window','wall_window')]): bay(-26+4*i, 0, lo, up)
put(M, 'wall_plain', -10, 0, 0); put(M, 'wall_plain', -10, 0, G); put(M, 'marble_panel_tall', -10, 0, 0)
for i, (lo, up) in enumerate([('wall_window','wall_window'),('wall_french_door','wall_french_door'),('wall_window','wall_window')]): bay(6+4*i, 0, lo, up)
put(M, 'wall_arch', 18, -1.2)
for x in (-26, -22, -18, -14, -10, 6, 10, 14):
    put(M, 'cornice', x, 0, H-.5)
    if x != -10: put(M, 'band', x, 0, G-.15); put(M, 'plinth', x, 0)
put(M, 'cornice', 18, -1.2, H-.5, sx=1.5); put(M, 'plinth', 18, -1.2, sx=1.5)
for i in range(4):                          # sides, front to back
    for z, n in ((0, 'wall_plain'), (G, 'wall_window' if i % 2 else 'wall_plain')): put(M, n, 24, 4*i, z, 90); put(M, n, -26, 4*i+4, z, -90)
    put(M, 'cornice', 24, 4*i, H-.5, 90); put(M, 'cornice', -26, 4*i+4, H-.5, -90)
for i in range(12):                         # back
    x = 22-4*i+2
    for z in (0, G): put(M, 'wall_window' if i % 2 else 'wall_plain', x, 16, z, 180)
    put(M, 'cornice', x, 16, H-.5, 180)
put(M, 'cornice', -24, 16, H-.5, 180, .5)
bx = Piece()
for x, y in ((-26.42, -.42), (24, -1.62), (-26.42, 16), (24, 16)):       # cornice corners
    bx.box(x, y, H+.2, x+.42, y+.42, H+.45, 'stone')
    bx.box(x+(.12 if x < 0 else 0), y+(.12 if y < 0 else 0), H-.2, x+(.42 if x < 0 else .3), y+(.42 if y < 0 else .3), H+.2, 'stone')
bx.poly([(-26,0,H+.45),(24,0,H+.45),(24,16,H+.45),(-26,16,H+.45)], 'stone')
bx.box(18, -1.2, 0, 24, 0, H+.45, 'stone', 'ftb'); bx.poly([(18,-1.2,H+.45),(24,-1.2,H+.45),(24,0,H+.45),(18,0,H+.45)], 'stone'); bx.box(-26, 15.9, 0, -24, 16, H, 'stone', 'ftblr')
bx.box(-6, -2, 0, 6, 8, G+.3, 'stone', 'ktbf'); bx.poly([(-6,-2,B),(-1.75,-2,B),(-1.75,-2,G+.3),(-6,-2,G+.3)], 'stone'); bx.poly([(1.75,-2,B),(6,-2,B),(6,-2,G+.3),(1.75,-2,G+.3)], 'stone'); bx.poly([(-1.75,-2,B+3.75),(1.75,-2,B+3.75),(1.75,-2,G+.3),(-1.75,-2,G+.3)], 'stone')
bx.box(-6.1, -2.1, G+.3, 6.1, 8, 13.6, 'marble'); bx.frame(-6.1, G+.3, 6.1, 13.6, .16, -2.2, -2.1, 'gold')
bx.box(-6.4, -5.8, G+.15, 6.4, -2, G+.6, 'stone', 'k'); bx.box(-6.55, -5.95, G+.45, 6.55, -2, G+.62, 'stone', 'k')   # balcony floor
bx.box(9.4, -1.7, G-.1, 14.6, 0, G+.15, 'stone', 'k')
bx.frame(-1.1, G+.62, 1.1, G+3.5, .16, -2.24, -2.1, 'wood'); bx.poly([(-.95,-2.13,G+.62),(.95,-2.13,G+.62),(.95,-2.13,G+3.4),(-.95,-2.13,G+3.4)], 'glass'); bx.box(-.07, -2.2, G+.7, .07, -2.12, G+3.4, 'wood', 'ktb')
P['mansion_core'] = bx.mesh('mansion_core'); put(M, 'mansion_core')
put(M, 'steps', 0, -2); put(M, 'front_door', 0, -2, B)
for x in (-5.4, -2.6, 2.6, 5.4): put(M, 'column', x, -5.2, B)
for i in range(6): put(M, 'railing', -6+2*i, -5.7, G+.62)
for i in range(2):
    put(M, 'railing', 6.2, -5.7+1.85*i, G+.62, 90, .925); put(M, 'railing', -6.2, -5.7+1.85*i, G+.62, 90, .925)
for i in range(2): put(M, 'railing', 9.6+2.4*i, -1.55, G+.15, 0, 1.2)
for x in (9.6, 14.4): put(M, 'railing', x, -1.55, G+.15, 90, .77)
L = Piece(); L.lion(2.3, 0, 0, 0, 1200); P['lion_emblem'] = L.mesh('lion_emblem')
put(M, 'lion_emblem', 0, -2.1, 9.55); put(M, 'sign_letters', 0, -2.18, 11.05); c = put(M, 'crown', 0, -2.1, 12.55); c.scale = (.62, 1, .62)
put(M, 'car_porch', -28, -10.5)
for x in (-27.3, -22.4, -17.6, -12.7): put(M, 'pillar', x, -9.8); 
for x in (-27.3, -12.7): put(M, 'pillar', x, -4.6)

GA = coll('gate_lion')
put(GA, 'gate_pillar', -4.95); put(GA, 'gate_pillar', 4.95)
put(GA, 'gate_leaf', -4.22); r = put(GA, 'gate_leaf', 4.22); r.scale[0] = -1
W = coll('wall_piece'); put(W, 'wall_piece')

tris = lambda me: (me.calc_loop_triangles(), len(me.loop_triangles))[1]
P = {n: m for n, m in P.items() if len(m.polygons)}
for o in list(bpy.data.objects):
    if not len(o.data.polygons): bpy.data.objects.remove(o)
rep = {c.name: sum(tris(o.data) for o in c.objects) for c in (M, GA, W)}
rep['pieces'] = {n: tris(m) for n, m in P.items()}; rep['unique_mansion'] = sum(tris(m) for m in {o.data for o in M.objects})
print(json.dumps(rep)); json.dump(rep, open(f'{OUT}/report_lod{LOD}.json', 'w'), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/estate_lod{LOD}.blend')
for c in (M, GA, W):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in c.objects]
    bpy.ops.export_scene.gltf(filepath=f'{OUT}/{c.name}_lod{LOD}.glb', use_selection=True, export_apply=False)
