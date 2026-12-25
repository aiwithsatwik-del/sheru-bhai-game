"""Generate the Coast staff in Blender. Metres, y up, +z forward.
blender -b -P Tools/cafe/person.py -- cafe_host
Requires Pillow in Blender's Python, plus the packages listed in lods.mjs.
"""
import sys, os, json, subprocess, tempfile
from pathlib import Path
from math import pi, sin, cos, radians
import numpy as np
import bpy
from mathutils import Vector
root = Path.cwd()
sys.path[:0] = [str(root/'Tools'), str(root/'Tools/cafe')]
import rig_biped as rig
from fabrics import maps

name = sys.argv[-1]
out = root/'Art/Models'
rigdir = root/'Art/Rig'
host = name == 'cafe_host'
chef = name == 'cafe_chef'
uncle = name == 'town_uncle'
girl = name == 'town_girl'
height = dict(cafe_host=1.65, cafe_chef=1.70, town_uncle=1.72, town_girl=1.63)[name]
scale = height/1.65
stocky = chef or uncle
wide = 1.38 if stocky else 1
J, fingers, extra = {}, {}, {}
V, F, U, W, charts = [], [], [], [], {}

def xyz(p):
    return [round(float(a)*scale,6) for a in p]

def mix(a,b,t):
    t = float(np.clip(t,0,1))
    return {a:1} if a==b else {a:1-t,b:t}

def chain(y,parts):
    for (low,a),(high,b) in zip(parts,parts[1:]):
        if y <= high:
            return mix(a,b,(y-low)/(high-low))
    return {parts[-1][1]:1}

def loft(key, box, rings, weight, n=12, mirror=1, tilt=0, arc=pi, sculpt=None):
    # Sweep elliptic rings. v follows mean arc length including rolled edges.
    # Tuple is (height, x radius, depth radius, forward offset, lateral offset).
    pts = []
    angles = np.linspace(-arc,arc,n+1) if isinstance(n,int) else n
    for row in rings:
        y,w,d,z,x = (*row,0,0)[:5]
        band = []
        for a in angles:
            p = (x+sin(a)*w*cos(tilt),y+sin(a)*w*sin(tilt),z+d*cos(a))
            if sculpt: p = sculpt(p,a,y)
            band.append(p)
        pts.append(band)
    pts = np.array(pts)
    length = np.linalg.norm(np.diff(pts,axis=0),axis=2).mean(axis=1)
    spans = np.linalg.norm(np.diff(pts,axis=1),axis=2)
    girth = spans.sum(axis=1)
    mean = (girth[1:]+girth[:-1])*.5
    length = (length/np.maximum(mean,girth.max()*.43)).cumsum()
    steps = np.r_[0,spans.sum(axis=0).cumsum()]
    steps /= steps[-1]
    v = np.r_[0,length/length[-1]]
    charts[key] = (box, steps,v,pts)
    x0,y0,width,depth = box
    rows = []
    for i,band in enumerate(pts):
        indices = []
        for j,p in enumerate(band):
            if j == len(band)-1 and arc == pi:
                indices.append(indices[0])
                continue
            indices.append(len(V))
            x,y,z = xyz(p)
            V.append((mirror*x,-z,y))
            W.append({weight:1} if isinstance(weight,str) else weight(p,i))
        rows.append(indices)
    for i in range(len(pts)-1):
        for j in range(len(angles)-1):
            quad = [(i,j),(i,j+1),(i+1,j+1),(i+1,j)]
            for tri in [(0,1,2),(0,2,3)]:
                ij = [quad[t] for t in tri[::mirror]]
                F.append([rows[r][c] for r,c in ij])
                U.extend([((x0+width*steps[c])/1024,(y0+depth*v[r])/1024) for r,c in ij])

    if key=='shoe':
        # Separate planar rubber sole
        for j in range(1,len(rows[0])-2):
            tri=[rows[0][i] for i in [0,j+1,j]][::mirror]
            F.append(tri)
            U.extend([((950+410*(mirror*V[idx][0]/scale-(.103 if stocky else .086)))/1024,(225-410*(V[idx][1]/scale+.055))/1024) for idx in tri])

def ball(key,box,c,r,bone,n=10,m=6,mirror=1,tilt=0):
    x,y,z = c
    w,h,d = r
    rings = [(y+h*sin(t)*cos(tilt),w*cos(t),d*cos(t),z,x-h*sin(t)*sin(tilt))
             for t in np.linspace(-1.54,1.54,m+1)]
    loft(key,box,rings,bone,n,mirror,tilt)

for bone,y,z in [('Hips',.877,0),('Spine',.985,-.012),('Chest',1.115,-.022),('UpperChest',1.227,-.018),
                 ('Neck',1.326,-.01),('Head',1.425,.004),('HeadEnd',1.625,0)]:
    J[bone] = xyz((0,y,z))
def core(p,i):
    return chain(p[1],[(.945,'Hips'),(1.05,'Spine'),(1.16,'Chest'),(1.26,'UpperChest'),(1.35,'Neck')])
def skirt(p,i):
    x,y,z = p
    k = float(np.clip((.935-y)/.095,0,1))
    l = float(np.clip(.5+x*7,0,1))
    return {'Hips':1-k,'LeftUpperLeg':k*l,'RightUpperLeg':k*(1-l)}

# Seamless throat and jaw. Localised snout, cheek and brow relief.
def face(p,a,y):
    x,y,z = p
    f = max(0,cos(a))
    z += f**8*np.interp(y,[1.38,1.405,1.422,1.442,1.46,1.491,1.525],[0,.013,.047,.063,.058,.016,0])
    z += f**2*.012*np.exp(-((abs(x)-.064)/.038)**2-((y-1.47)/.024)**2)
    z += f**2*.007*np.exp(-((abs(x)-.048)/.03)**2-((y-1.503)/.018)**2)
    if chef:
        x *= 1+.42*(1-f**4)*np.exp(-((y-1.449)/.099)**2)
        z += .013*(1-f**5)*np.cos(a)
    return x,y,z
edges = [0,.056,.109,.16,.21,.26,.31,.36,.41,.46,.51,.56,.62,.70,.81,.96,1.16,1.4,1.81,2.28,2.73,pi]
head = [(1.282,.052,.048,-.01),(1.368,.049,.05,-.009),(1.391,.054,.059,-.005),
        (1.404,.064,.073),(1.416,.078,.084),(1.426,.09,.089),(1.433,.097,.092),
        (1.439,.102,.094),(1.445,.107,.095),(1.451,.111,.096),(1.46,.114,.099),
        (1.48,.119,.105),(1.49,.118,.106),(1.497,.116,.107),(1.504,.115,.108),
        (1.511,.114,.109),(1.518,.114,.11),(1.526,.115,.111),(1.543,.116,.111),
        (1.573,.114,.106),(1.599,.094,.089),(1.621,.054,.06),(1.63,.001,.001)]
if chef:
    head.insert(6,(1.43,.093,.091))
    head.insert(8,(1.436,.10,.093))
loft('head',(7,7,480,407),head,lambda p,i: chain(p[1],[(1.285,'UpperChest'),(1.35,'Neck'),(1.404,'Head')]),
     [-v for v in edges[:0:-1]]+edges,sculpt=face)
ball('nose',(619,7,89,43),(0,1.46,.159),(.019,.014,.016),'Head',10)
if chef:
    def pleat(p,a,y):
        x,y,z = p
        k = .006*sin(a*14)*min(1,max(0,(y-1.598)/.012))
        return x+k*sin(a),y+.012*z,z+k*cos(a)
    loft('cap',(617,154,287,139),[(1.574,.08,.082,-.014),(1.59,.091,.096,-.014),
        (1.599,.09,.094,-.014),(1.606,.106,.11,-.021),(1.625,.106,.116,-.024),
        (1.641,.087,.1,-.022),(1.648,.045,.057,-.026),(1.649,.002,.004,-.025)],'Head',32,sculpt=pleat)
    for side in [-1,1]:
        loft('ear',(617,62,122,82),[(1.513,.03,.019,0,.096),(1.543,.049,.036,0,.115),
             (1.577,.038,.032,0,.132),(1.603,.025,.021,0,.145),(1.613,.009,.011,0,.154)],
             'Head',12,side)
        ball('ruff',(767,6,135,82),(.092,1.449,.002),(.069,.074,.083),'Head',12,6,side,-.72)
else:
    for side in [-1,1]:
        ball('ear',(617,62,122,82),(.105,1.576,.001),(.039,.053,.026),'Head',10,6,side,-.33)
    ball('hair',(619,154,256,137),(0,1.566,-.046),(.122,.078,.094),'Head',12,6)
    for i in range(3):
        ball('wave',(767,6,130,82),(-.033+i*.034,1.611-abs(i-1)*.009,.031),
             (.039,.038,.069),'Head',7,4,1,-.64)
if host:
    for i in range(5):
        a = i*2*pi/5
        ball('petals',(719,6,39,46),(.103-.023*sin(a),1.55+.023*cos(a),.082),
             (.012,.019,.009),'Head',7,4,1,a)
    ball('gold',(766,99,79,43),(.103,1.55,.094),(.011,.011,.009),'Head',8,4)
    ball('badge',(854,96,92,47),(.075,1.26,.083),(.027,.013,.008),'UpperChest',10,5)
# Shirt, apron and folded hem.
def shape(p,a,y):
    x,y,z = p
    if stocky:
        k = np.exp(-((y-1.083)/.1)**2)
        x *= 1+.30*k
        z += .115*k*max(0,cos(a))**1.5
    return x,y,z
loft('top',(7,789,428,224),[(y,w*wide,d*wide,z) for y,w,d,z in [
    (.965,.118,.089,0),(1.011,.111,.085,0),(1.031,.116,.092,.001),(1.05,.11,.088,0),
    (1.1,.111,.086,.003),(1.16,.128,.1,.007),(1.204,.143,.114,.01),
    (1.241,.149,.104,.006),(1.281,.16,.084,0),(1.302,.135,.074,-.005),
    (1.32,.067,.058,-.008),(1.341,.06,.056,-.008),(1.345,.05,.049,-.008)]],core,20 if stocky else 16,sculpt=shape)

def flare(p,a,y):
    x,y,z = p
    fold = .008*sin(a*11)*max(0,(.9-y)/.4)
    if stocky: z += .044*np.clip((y-.84)/.15,0,1)*max(0,cos(a))
    if chef:
        x *= 1+.09*np.exp(-((y-.895)/.1)**2)
        z += .022*np.exp(-((y-.925)/.07)**2)*max(0,cos(a))
    return x+fold*sin(a),y,z+fold*cos(a)
loft('hem',(7,428,525,318),[(y,w*wide,d*wide) for y,w,d in [
    (.548,.202,.141),(.543,.212,.151),(.557,.21,.15),(.62,.202,.149),
    (.703,.192,.145),(.798,.183,.14),(.841,.178,.133),(.89,.164,.121),(.932,.144,.105),(.99,.117,.089)]],
    skirt,22,arc=1.45 if chef else pi,sculpt=flare)
if chef:
    loft('seat',(525,304,310,72),[(.769,.237,.162),(.785,.235,.159),(.854,.222,.155),
        (.936,.19,.126),(.986,.161,.116)],skirt,18)
if host or chef:
    loft('tie',(14,755,445,24),[(.98,.13*wide,.104*wide),(.984,.131*wide,.105*wide),
        (1.009,.121*wide,.1*wide),(1.014,.12*wide,.098*wide)],'Hips',16,sculpt=shape)
    for side in [1,-1]:
        ball('bow',(541,435,82,48),(.039, .996,(.139*wide if chef else -.11*wide)),(.041,.021,.018),'Hips',8,4,side,.37)

for m,s in [(1,'Left'),(-1,'Right')]:
    ax = .149*wide
    for n,x,y,z in [('Shoulder',.062,1.263,-.002),('UpperArm',ax,1.258,0),('LowerArm',ax+.133,1.012,-.027),
            ('Hand',ax+.258,.802,.013),('UpperLeg',.083,.865,0),('LowerLeg',.085,.49,.027),
            ('Foot',.086,.097,0),('Toes',.086,.044,.127),('ToesEnd',.086,.042,.184)]:
        J[s+n] = xyz(((x+(.017 if stocky and n in ('Foot','Toes','ToesEnd','UpperLeg','LowerLeg') else 0))*m,y,z))
    def arm(p,i):
        if p[1]>1.145:
            return mix(s+'UpperArm',s+'Shoulder',(p[1]-.41*(p[0]-ax)-1.205)/.087)
        return chain(p[1],[(.785,s+'Hand'),(.835,s+'LowerArm'),(.976,s+'LowerArm'),(1.045,s+'UpperArm'),
                     (1.222,s+'UpperArm'),(1.30,s+'Shoulder')])
    def leg(p,i):
        return chain(p[1],[(.09,s+'Foot'),(.14,s+'LowerLeg'),(.45,s+'LowerLeg'),(.535,s+'UpperLeg'),(.84,s+'UpperLeg'),(.91,'Hips')])
    def sleeve(p,a,y):
        if not stocky: return p
        x,y,z = p
        size = 1.05 if y<.835 else 1.26 if y<1.107 else 1.22
        return (x+(size-1)*.06*sin(a),y,z*size)
    loft('sleeve',(717,386,139,106),[(1.009,.049,.048,-.026,ax+.131),(1.004,.057,.056,-.026,ax+.132),
        (1.025,.057,.056,-.025,ax+.121),(1.075,.061,.061,-.018,ax+.096),
        (1.108,.065,.065,-.018,ax+.082),(1.122,.061,.065,-.017,ax+.073),
        (1.205,.069,.072,0,ax+.029),(1.248,.069,.077,0,ax+.006),
        (1.277,.055,.06,0,ax-.01),(1.289,.033,.044,0,ax-.031),(1.29,.003,.003,0,ax-.057)],arm,10,m,.47,sculpt=sleeve)
    loft('arm',(867,300,126,141),[(.779,.025,.024,.016,ax+.268),(.801,.026,.026,.013,ax+.258),
        (.872,.032,.033,-.003,ax+.217),(.94,.046,.046,-.019,ax+.17),(.982,.046,.045,-.026,ax+.148),
        (1.013,.043,.041,-.027,ax+.132),(1.036,.044,.044,-.024,ax+.12),(1.066,.046,.046,-.02,ax+.105)],arm,10,m,.52,sculpt=sleeve)
    loft('palm',(880,451,87,59),[(.716,.009,.029,.018,ax+.288),(.726,.018,.046,.019,ax+.287),
        (.749,.022,.05,.016,ax+.285),(.783,.022,.036,.015,ax+.267),(.804,.023,.027,.013,ax+.256)],
        s+'Hand',10,m,.25)
    for k,f in enumerate(['Index','Middle','Ring','Little','Thumb']):
        thumb = k==4
        base = np.array([ax+.285,.735,.051-k*.022]) if not thumb else np.array([ax+.271,.767,.044])
        delta = np.array([-.006,-[.078,.087,.081,.066][k],(1.5-k)*.006]) if not thumb else np.array([-.039,-.06,.032])
        q = [base+delta*t+np.array([.007*sin(t*pi),0,0]) for t in (0,.43,.74,1)]
        fingers[s+f] = [xyz(p*[m,1,1]) for p in q]
        def digit(p,i):
            ns = [s+'Hand']+[s+f+a for a in rig.FINGER]
            return chain(i,[(0,ns[0]),(1,ns[1]),(3,ns[2]),(5,ns[3])])
        rows = []
        for t,r in [(0,.011),(.17,.0105),(.39,.0102),(.51,.009),(.73,.009),(.88,.008),(1,.003)]:
            x,y,z = base+delta*t+np.array([.007*sin(t*pi),0,0])
            rows.append((y,r*(1.58 if chef else 1),r*(1.5 if chef else 1),z,x))
        loft('digit',(632,412,43,68),rows[::-1],lambda p,i:digit(p,6-i),5,m,-.44 if thumb else 0)
    loft('pants',(544,501,208,479),[(y,r*(1.31 if stocky else 1),r*d*(1.36 if stocky else 1),z,.103 if stocky else .086) for y,r,d,z in [
        (.07,.034,1,0),(.128 if stocky else .177,.044,1,0),(.143 if stocky else .18,.055 if stocky else .047,1.04,0),(.164 if stocky else .192,.062 if stocky else .048,1.06,0),
        (.18 if stocky else .211,.055 if stocky else .046,1.05,.002),(.327,.058,1.04,.003),(.408,.059,1.04,.013),(.456,.056,1.06,.022),
        (.47,.062,1.03,.026),(.482,.059,1,.027),(.497,.064,1,.027),(.53,.066,1.03,.023),
        (.606,.074,1.08,.016),(.746,.076 if stocky else .085,1.13,.01),(.843,.069 if stocky else .086,1.11,0),(.879,.063,1,0)]],leg,10,m)
    loft('shoe',(765,550,247,94),[(y,w*(1.2 if stocky else 1),d,z,.103 if stocky else .086) for y,w,d,z in [
        (0,.052,.124,.055),(.009,.057,.129,.055),(.025,.058,.13,.055),
        (.031,.055,.127,.055),(.05,.056,.124,.053),(.064,.054,.113,.043),(.08,.051,.093,.028),
        (.111,.049,.062,.003),(.12,.046,.057,-.002),(.114,.038,.044,0)]],
        lambda p,i:mix(s+'Foot',s+'Toes',(p[2]-.105)/.05),14,m)

tail = [(0,.862,-.115*wide),(.025,.79,-.192),(.053,.708,-.22),(.047,.636,-.244),(-.004,.575,-.241)]
if chef:
    tail = [(0,.91,-.112),(.024,.842,-.2),(.035,.758,-.239),(.04,.695,-.256),(.018,.644,-.26)]
for i in range(4):
    extra['Tail'+str(i+1)] = dict(head=xyz(tail[i]),tail=xyz(tail[i+1]),parent='Tail'+str(i) if i else 'Hips')
rows = []
for t in np.linspace(4,0,13):
    a = min(3,int(t))
    x,y,z = np.array(tail[a])+(np.array(tail[a+1])-tail[a])*(t-a)
    r = .043 if t<3.6 else .027 if t<3.9 else .002
    rows.append((y,r*(1.58 if chef else 1),r*(1.5 if chef else 1),z,x))
loft('tail',(779,675,177,294),rows,lambda p,i:chain(i,[(1,'Tail4'),(5,'Tail3'),(8,'Tail2'),(11,'Tail1')]),10)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
folder = maps(name,charts,root/'Art/Textures')
mat = bpy.data.materials.new(name)
mat.use_nodes = True
tree = mat.node_tree
shader = tree.nodes.get('Principled BSDF')
def tex(key):
    node = tree.nodes.new('ShaderNodeTexImage')
    node.image = bpy.data.images.load(str(folder/(name+'_'+key+'.png')))
    if key!='basecolor': node.image.colorspace_settings.name='Non-Color'
    return node.outputs[0]
tree.links.new(tex('basecolor'),shader.inputs[0])
normal = tree.nodes.new('ShaderNodeNormalMap')
tree.links.new(tex('normal'),normal.inputs['Color'])
tree.links.new(normal.outputs[0],shader.inputs['Normal'])
sep = tree.nodes.new('ShaderNodeSeparateColor')
tree.links.new(tex('orm'),sep.inputs[0])
tree.links.new(sep.outputs[1],shader.inputs['Roughness'])
tree.links.new(sep.outputs[2],shader.inputs['Metallic'])
mesh = bpy.data.meshes.new(name)
mesh.from_pydata(V,[],F)
mesh.validate()
assert len(mesh.polygons)==len(F)
uv = mesh.uv_layers.new(name='UVMap')
uv.data.foreach_set('uv',np.array(U,dtype=np.float32).flatten())
mesh.shade_smooth()
mesh.materials.append(mat)
obj = bpy.data.objects.new(name,mesh)
bpy.context.collection.objects.link(obj)
rig.activate(obj)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out/(name+'.blend')),compress=True)
glb = out/(name+'.glb')
bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB')
print('Base triangles',len(F),flush=True)
d = dict(name=name,joints=J,fingers=fingers,extra_bones=extra)
jf = rigdir/(name+'_joints.json')
jf.write_text(json.dumps(d,indent=1)+'\n')
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['node','Tools/lods.mjs',str(glb),tmp,*(['1610' if chef else '1780','460'] if stocky or host else ['1410','365'])], check=True)
    # Skin original points with the artist weights. rig_biped copies them to
    # both simplified meshes by closest triangle, retaining four influences.
    def bind(ob,arm,d,root):
        from mathutils.kdtree import KDTree
        tree = KDTree(len(V))
        for i,p in enumerate(V): tree.insert(p,i)
        tree.balance()
        bones = [b.name for b in arm.data.bones if b.use_deform]
        weights = np.zeros((len(ob.data.vertices),len(bones)))
        for v in ob.data.vertices:
            _,idx,dist = tree.find(v.co)
            assert dist < .00001
            for b,w in W[idx].items(): weights[v.index,bones.index(b)] = w
        rig.set_weights(ob,weights,bones)
        ob.parent = arm
        ob.modifiers.new('Armature','ARMATURE').object = arm
    rig.skin_body = bind
    sys.argv = ['rig_biped',str(jf),str(rigdir),str(glb),str(Path(tmp)/'lod1.glb'),str(Path(tmp)/'lod2.glb')]
    rig.main()
# Angles around the jaw, measured on the closed mouth. The lower right
# edge of the face chart stays clear for a 100 px mouth interior.
eyes = {}
for side,m in [('left',1),('right',-1)]:
    eye = dict(deep=.018,above=.013)
    for part,k in [('upper',1),('lower',-1)]:
        curve = []
        for t in np.linspace(-1,1,11):
            x = .046+t*.023
            y = 1.506+.2*(x-.046)-5*(x-.046)**2+k*.0145*np.sqrt(max(0,1-t*t))
            curve.append([round(m*x*scale,6),round(y*scale,6)])
        eye[part] = sorted(curve)
    eyes[side] = eye
face_data = dict(name=name,rigged='Art/Rig/'+name+'_rigged',bodies=[name,name+'.001'],whole=[[name],[name+'.001']],
    axis=[0,-.055*scale],mouth=[[a,round((1.433+.007*(a/35)**2)*scale,6)] for a in range(-35,36,5)],
    chin=1.408*scale,hinge=[-.025*scale,1.466*scale],jaw_degrees=12,jaw_back=92,throat=.018,
    size=.77*scale,lip_edge=.007,lip_edge_medium=.008 if chef else .012,lid_edge=.007,lid_above=.015,
    brow_from=.006,cheek=93,face_front_of=-.056*scale,eyes=eyes,teeth=dict(fang=.005,small=.0025),
    patch=[550,958,50],patch_margin=5,colours=dict(lip=[52,27,21],mouth=[124,53,45]),
    maps_to='Art/Kits/'+name,image_names={kind:name+'_'+kind for kind in ('basecolor','normal','orm')})
face_data['maps'] = {key:'Art/Textures/'+name+'/'+value+'.png' for key,value in face_data['image_names'].items()}
(rigdir/(name+'_face.json')).write_text(json.dumps(face_data,indent=1)+'\n')
