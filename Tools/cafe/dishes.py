"""Coast Cafe: one shared 1024 atlas, small static meshes and transparent menu icons.
From the repo root, run in Blender with numpy, scipy and Pillow. Pass -- render
to include the Cycles pictures, then run Tools/to_unity.py cafe_food in a new Blender process.
"""
from pathlib import Path
import math, random, json, sys
from math import pi, sin, cos, tau
import bpy
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from mathutils import Vector, Euler

root=Path.cwd()
models=root/'Art/Models/cafe_food'
textures=root/'Art/Textures/cafe_food'
icons=root/'Art/UI/cafe'
docs=root/'Docs/Art/cafe_life/food'
for folder in [models,textures,icons,docs]: folder.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=np.random.default_rng(105)
random.seed(105)
# Each repeatable swatch occupies a separate, padded tile.
palette=dict(ivory='f8e3bb',teal='145559',brass='e8a94f',steel='c5c6c5',glass='d7eadf',
    chai='c47a45',foam='ffdd9b',coffee='97522c',cream='fff2d3',stick='773311',
    pastry='eb902b',green='699125',brown='79301c',leaf='537416',sambar='ce641a',
    dosa='f6b749',vada='d97718',laddu='ffab14',jalebi='f76b04',cashew='efcc9a',
    wood='833c1b',paper='ead5a8',iron='393335',cloth='386775',leather='6f251a')
def atlas():
    rgb=np.full((1024,1024,3),128.)
    rough,metal,ao,height=[np.full((1024,1024),p) for p in (.54,0.,.98,0.)]
    for idx,(key,color) in enumerate(palette.items()):
        y,x=divmod(idx,5)
        sl=np.s_[y*204+2:y*204+206,x*204+2:x*204+206]
        c,r,m,a,h=[p[sl] for p in (rgb,rough,metal,ao,height)]
        c[:]=list(bytes.fromhex(color))
        yy,xx=np.mgrid[0:204,0:204]
        grain=rng.normal(size=xx.shape)
        fine=gaussian_filter(grain,1)*3.2
        broad=gaussian_filter(grain,5)*17
        r[:]=.53+.065*fine+.07*broad
        h[:]=.042*grain+.053*fine
        c[:]+=(3*grain+5*broad)[...,None]
        if key in ('brass','steel','iron'):
            m[:]=1
            r[:]=(.39 if key=='iron' else .25)+.06*fine+.064*broad
            h[:]=.01*grain+.012*np.sin(2.4*xx)
            c[:]+=(14*np.sin(xx*.15)+7*grain)[...,None]
        if key in ('teal','ivory','glass','jalebi','chai','coffee'):
            r[:]=.19+.025*fine+.045*broad
            h[:]*=.27
            if key in ('glass','chai','coffee'):
                c[:]+=(13*np.cos(16*tau*xx/204)+6*np.cos(8*tau*xx/204))[...,None]
        if key in ('pastry','dosa','laddu','foam','vada','sambar','brown','green','cream','cashew','jalebi'):
            oil=key in ('sambar','green','brown','jalebi')
            r[:]=(.2 if oil else .53)+.043*fine+.06*broad
            puff=gaussian_filter(grain,2.1)*7.2
            spice=np.clip(.52*broad+.29*fine,-1,1)
            c[:]+=spice[...,None]*[21,30,17]
            h[:]+=(.025 if oil else .125)*puff
            if key=='cashew':
                foil=(yy>102)
                m[foil]=1
                c[foil]=np.array([242,237,228])+grain[foil,None]*10
                r[foil]=.34+.046*broad[foil]
            if key=='dosa':
                toast=1-np.clip(abs(yy-102)/90,0,1)
                c[:]-=toast[...,None]*[23,66,31]
            if key=='laddu':
                z=np.sqrt(((xx+3*np.sin(.15*yy))%15-7.5)**2+((yy+2*np.sin(.1*xx))%15-7.5)**2)
                h[:]+=np.clip(1-z/8,0,1)*.85
                c[:]-=np.maximum(z-6,0)[...,None]*[9,12,6]
            for j in range(360 if key in ('foam','dosa','pastry') else 67):
                i,k=rng.integers(6,198,2)
                d=rng.uniform(.65,4 if key=='foam' else 2.8)
                hole=np.hypot(xx[i-5:i+6,k-5:k+6]-k,yy[i-5:i+6,k-5:k+6]-i)
                q=np.s_[i-5:i+6,k-5:k+6]
                h[q]-=.25*(hole<d)
                c[q]-=(hole<d)[...,None]*[59,46,25]
                c[q]+=(abs(hole-d)<.7)[...,None]*[27,31,26]
            if key in ('sambar','green','vada'):
                c[(fine>1.18)&(broad<-.48)]=[47,75,22]
        if key in ('leaf','wood','paper','cloth','leather','stick'):
            r[:]=(.72 if key in ['cloth','paper'] else .45)+.085*fine+.06*broad
            if key=='cloth':
                h[:]+=.23*np.sin(xx*2)*np.cos(yy*2.4)
                c[(xx%32<3)|(yy%32<3)]=[224,196,151]
            if key=='leaf':
                vein=np.sin((xx-abs(yy-102)*.52)*.42)
                c[:]+=vein[...,None]*[11,22,5]
                c[abs(yy-102)<2]=[177,173,61]
                h[:]+=.16*vein
            if key in ('wood','stick'):
                line=np.sin(yy*.45+np.sin(xx*.04)+.08*broad)
                c[:]+=(line*11+gaussian_filter(grain,(.7,8))*65)[...,None]
                h[:]+=line*.15
        a[:]=.968+.05*broad+.054*fine
    dy,dx=np.gradient(height)
    n=np.dstack([-dx,-dy,np.ones_like(dx)])
    n=.5+.5*n/np.linalg.norm(n,axis=2)[...,None]
    for key,v in dict(basecolor=rgb/255,normal=n,ao=ao,roughness=rough,metallic=metal,orm=np.dstack([ao,rough,metal])).items():
        Image.fromarray(np.clip(v[::-1]*255,0,255).astype('uint8')).save(textures/f'cafe_food_{key}.png')

atlas()
mat=bpy.data.materials.new('cafe_food')
mat.use_nodes=True
tree=mat.node_tree
bs=tree.nodes.get('Principled BSDF')
def tex(key):
    t=tree.nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(str(textures/f'cafe_food_{key}.png'))
    if key!='basecolor': t.image.colorspace_settings.name='Non-Color'
    return t.outputs[0]
tree.links.new(tex('basecolor'),bs.inputs[0])
norm=tree.nodes.new('ShaderNodeNormalMap')
norm.inputs['Strength'].default_value=.78
tree.links.new(tex('normal'),norm.inputs[1])
tree.links.new(norm.outputs[0],bs.inputs['Normal'])
sep=tree.nodes.new('ShaderNodeSeparateColor')
tree.links.new(tex('orm'),sep.inputs[0])
tree.links.new(sep.outputs[1],bs.inputs['Roughness'])
tree.links.new(sep.outputs[2],bs.inputs['Metallic'])
V,F,U,S=[],[],[],[]
assets={}
slot=bpy.data.materials.new('Coast_service')
def vertex(p):
    V.append(tuple(p))
    return len(V)-1
def face(tile,vs,uv,smooth=False):
    if tile in ('foil','cashew'):
        uv=[(u,.53+v*.46 if tile=='foil' else v*.46) for u,v in uv]
        tile='cashew'
    j,i=divmod(list(palette).index(tile),5)
    for k in range(1,len(vs)-1):
        ids=[0,k,k+1]
        F.append([vs[t] for t in ids])
        U.extend([((i*204+8+188*uv[t][0])/1024,(j*204+8+188*uv[t][1])/1024) for t in ids])
        S.append(smooth)

def lathe(p,profile,n=12,rot=(0,0,0),stretch=(1,1,1),warp=0):
    """Profile in mm, material on each row applies to the strip below."""
    matrix=Euler(rot).to_matrix()
    last=None
    lengths=np.linalg.norm(np.diff(np.array([(r,z) for r,z,_ in profile]),axis=0),axis=1)
    dist=np.r_[0,lengths.cumsum()]/lengths.sum()
    for j,(r,z,key) in enumerate(profile):
        row=[]
        for i in range(n):
            a=tau*i/n
            rad=r*(1+random.uniform(-warp,warp))
            offset=Vector((rad*cos(a)*stretch[0],rad*sin(a)*stretch[1],(z+r*random.uniform(-warp,warp)*.44)*stretch[2]))
            row.append(vertex(Vector(p)+matrix@offset))
        if last:
            for i in range(n):
                k=(i+1)%n
                if r==0 or profile[j-1][0]==0:
                    circ=lambda q:(.5+.5*cos(tau*q/n),.5+.5*sin(tau*q/n))
                    if not r:face(key,[last[i],last[k],row[0]],[circ(i),circ(k),(.5,.5)])
                    else:face(key,[row[i],last[0],row[k]],[circ(i),(.5,.5),circ(k)])
                else:
                    s,t=i/n,(i+1)/n
                    v,w=dist[j-1],dist[j]
                    if key in ('dosa','chai','coffee','leaf'): v,w=0,1
                    face(key,[last[i],last[k],row[k],row[i]],[(s,v),(t,v),(t,w),(s,w)],True)
        last=row

def bead(p,r,key,n=7,warp=.06,s=(1,1,1)):
    lathe(p,[(0,-r,key),(.79*r,-.62*r,key),(r,0,key),(.75*r,.65*r,key),(0,r,key)],n,stretch=s,warp=warp)

def block(p,size,key,angle=0,top=None):
    x,y,z=p
    w,d,h=size
    corners=[(-1,-1),(1,-1),(1,1),(-1,1)]
    ids=[vertex((x+sx*w*.5*cos(angle)-sy*d*.5*sin(angle),y+sy*d*.5*cos(angle)+sx*w*.5*sin(angle),z+dz))
         for dz in [0,h] for sx,sy in corners]
    for k,order in enumerate([[3,2,1,0],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,6,7]]):
        face(top if top and k==5 else key,[ids[i] for i in order],[(0,0),(1,0),(1,1),(0,1)])

def strand(points,r,key,n=5,loop=False,warp=0):
    rows=[]
    for i,p in enumerate(points):
        prev=points[i-1] if loop or i>0 else p
        after=points[(i+1)%len(points)] if loop or i+1<len(points) else p
        axis=(Vector(after)-Vector(prev)).normalized()
        side=axis.cross(Vector((0,0,1))).normalized()
        up=axis.cross(side)
        rows.append([vertex(Vector(p)+(side*cos(tau*k/n)+up*sin(tau*k/n))*r*(1+warp*random.uniform(-1,1))) for k in range(n)])
    for i in range(len(rows) if loop else len(rows)-1):
        a,b=rows[i],rows[(i+1)%len(rows)]
        for j in range(n):
            t=(j+1)%n
            u,v=i/len(rows),(i+1)/len(rows)
            face(key,[a[j],a[t],b[t],b[j]],[(j/n,u),((j+1)/n,u),((j+1)/n,v),(j/n,v)],True)
    if not loop:
        uv=[(.5+.5*cos(tau*k/n),.5+.5*sin(tau*k/n)) for k in range(n)]
        face(key,rows[0][::-1],uv)
        face(key,rows[-1],uv)

def save(name,limit):
    assert len(F)<=limit,(name,len(F))
    mesh=bpy.data.meshes.new(name)
    verts=np.array(V)
    low=verts.min(axis=0)
    centre=(verts.max(axis=0)+low)/2
    centre[2]=low[2]
    mesh.from_pydata((verts-centre)/1000,[],F)
    mesh.validate()
    assert len(mesh.polygons)==len(F)
    mesh.uv_layers.new(name='UVMap').data.foreach_set('uv',np.array(U,dtype=np.float32).flatten())
    mesh.polygons.foreach_set('use_smooth',S)
    mesh.materials.append(slot)
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob
    # Swatches are shared, so keep maps beside the whole set, never embedded 31 times.
    bpy.ops.export_scene.gltf(filepath=str(models/(name+'.glb')),use_selection=True,
        export_format='GLB',export_materials='EXPORT')
    mesh.materials[0]=mat
    print('DISH',name,len(F),flush=True)
    assets[name]=ob
    V.clear()
    F.clear()
    U.clear()
    S.clear()
def plate(r=82,key='ivory',rim='teal',n=14):
    lathe((0,0,0),[(0,0,key),(r*.65,0,key),(r,11,key),(r*.98,15,rim),(r*.92,14,rim),(r*.74,6,key),(0,6,key)],n)

def dip(x,y,r,sauce,empty):
    lathe((x,y,6),[(r*.67,0,'brass'),(r,18,'brass'),(.88*r,17,'brass'),
        (.67*r,3 if empty else 14,'brass'),(0,3 if empty else 14,sauce)],8)

def crumbs(z=6):
    for i in range(7):
        xy=random.uniform(-32,32),random.uniform(-22,22)
        bead((*xy,z+1.1),random.uniform(1.3,3),'pastry',4,.28,(1.2,.8,.6))

def beverage(item,empty):
    tea=item=='chai'
    hot=item!='cold_coffee'
    steel=item=='coffee'
    h=95 if hot else 155
    top=37 if hot else 40
    skin='steel' if steel else 'glass'
    liquid='chai' if tea else 'coffee'
    base=5 if steel else 0
    if steel:
        lathe((0,0,0),[(0,0,skin),(46,0,skin),(57,25,skin),(53,25,skin),(43,5,skin),(0,5,skin)],10)
    lathe((0,0,base),[(0,0,skin),(26,0,skin),(27,8,skin),(top-2,h-9,skin if steel or empty else liquid),
        (top,h,skin),(top-3,h,skin),(24 if empty else top-4,10 if empty else h-6,skin),
        (0,10 if empty else h-6,liquid)],14)
    if empty: return
    z=h+base
    if hot:
        lathe((0,0,z),[(top-3,-6,'foam'),(top-5,2,'foam'),(24,8 if steel else 3,'foam'),
             (0,17 if steel else 4,'foam')],12,warp=.034)
        if tea:
            lathe((9,8,z-12),[(5,0,'stick'),(6,47,'stick'),(3,47,'pastry'),(0,41,'stick')],8,(.23,.45,0))
    else:
        for x,y in [(-25,0),(19,15),(0,-25),(19,-17)]:
            block((x,y,z-9),(14,14,19),'glass',x)
        lathe((0,0,z),[(26,1,'cream'),(24,14,'cream'),(19,12,'cream'),(22,19,'cream'),
            (13,25,'cream'),(8,24,'cream'),(9,30,'cream'),(0,37,'cream')],10,warp=.097)

menu={'chai':20,'coffee':30,'cold_coffee':60,'samosa':15,'dosa':50,'vada':20,'pakora':40,'laddu':15,'jalebi':20,'kaju_katli':40}
for item in menu:
    for empty in [False,True]:
        if item in ('chai','coffee','cold_coffee'): beverage(item,empty)
        if item=='samosa':
            plate()
            for x,sauce in [(-25,'green'),(25,'brown')]:dip(x,-40,20,sauce,empty)
            if not empty:
                for j in [-1,1]:
                    lathe((j*34,19,6),[(0,0,'pastry'),(34,0,'pastry'),(42,7,'pastry'),(31,26,'pastry'),
                        (19,45,'pastry'),(4,68,'pastry'),(0,70,'pastry')],7,(0,0,j*.43),(.94,1,1),.18)
        if item=='vada':
            plate(88,n=12)
            dip(0,40,25,'sambar',empty)
            if not empty:
                for x in [-34,34]:
                    strand([(x+22*cos(a),-14+22*sin(a),19+1.1*sin(3*a)) for a in np.arange(10)*tau/10],
                            13,'vada',6,True,.127)
        if item=='dosa':
            block((0,0,0),(193,139,6),'leaf')
            for x,sauce in zip([-68,-23,20,66],['green','cream','pastry','sambar']):
                dip(x,-42,21 if x<65 else 24,sauce,empty)
            if not empty:
                lathe((0,23,39),[(0,-87,'laddu'),(28,-86,'laddu'),(30,-93,'dosa'),
                    (33,-93,'dosa'),(32,91,'dosa'),(28,91,'dosa'),(0,84,'laddu')],12,(0,pi/2,0),warp=.03)
                bead((-88,23,34),13,'laddu',6,.15,(.49,1.2,.85))
        if item=='pakora':
            plate(78,n=10)
            lathe((0,0,6),[(18,0,'paper'),(51,76,'paper'),(49,77,'paper'),(14,5,'paper'),
                  (0,5,'paper')],8,warp=.03)
            if not empty:
                for i in range(7):
                    a=i*tau/6
                    bead((25*cos(a) if i<6 else 0,25*sin(a) if i<6 else 0,86+random.uniform(-2,4) if i<6 else 104),
                         20,'vada',6,.31,(1,.97,1.1))
        if item=='laddu':
            plate(73,'brass','brass',12)
            if not empty:
                for x,y in [(-31,-16),(31,-16),(0,32)]:
                    bead((x,y,35),29,'laddu',10,.071)
                    bead((x,y,63),4,'green',4,.075,(1.7,1,.49))
        if item=='jalebi':
            plate(80,n=12)
            if not empty:
                for x,y,z in [(-30,-14,13),(21,13,25)]:
                    strand([(x+(6+i*1.57)*cos(i*.69),y+(6+i*1.57)*sin(i*.69),z+1.5*sin(i)) for i in range(21)],6.5,'jalebi',4)
        if item=='kaju_katli':
            plate(82)
            if not empty:
                for i in range(6):
                    a=i*tau/6
                    ring=[]
                    for h,ratio in [(6,1),(20,1),(22,.93)]:
                        ring.append([vertex(((35+x*ratio)*cos(a)-y*ratio*sin(a),(35+x*ratio)*sin(a)+y*ratio*cos(a),h))
                                     for x,y in [(30,0),(0,17),(-30,0),(0,-17)]])
                    uv=[(0,0),(1,0),(1,1),(0,1)]
                    for lower,upper in zip(ring,ring[1:]):
                        for j in range(4):
                            k=(j+1)%4
                            face('cashew',[lower[j],lower[k],upper[k],upper[j]],uv)
                    face('foil',ring[-1],uv)
                    face('cashew',ring[0][::-1],uv)
        if empty and item not in ('chai','coffee','cold_coffee','pakora'): crumbs()
        if empty and item=='pakora': crumbs(6)
        save(item+('_empty' if empty else ''),450)

for name,d in [('plate_small',220),('tray_medium',340),('tray_large',460),('tray_feast',600)]:
    radius=d/2
    plate(radius,'wood','brass',16)
    if name=='tray_feast':
        for k in [-1,1]:
            strand([(k*(radius-33+27*cos(a)),57*sin(a),8+35*cos(a)) for a in np.linspace(-1.5,1.5,5)],6,'brass',4)
    save(name,250)
for name in ['order_pad','bill_folder']:
    book=name=='bill_folder'
    w,d=(137,201) if book else (85,122)
    block((0,0,0),(w,d,6),'leather')
    block((2,0,6),(w-9,d-9,6),'paper')
    if book:
        block((0,0,12),(w,d,4),'leather')
        block((-w*.45,0,16),(6,d,1),'brass')
        block((25,0,16),(50,10,1),'brass')
    else:
        block((0,51,12),(46,12,4),'brass')
        for i in range(7):block((0,32-i*11,12),(61,1,.4),'teal')
        lathe((49,-55,8),[(0,0,'brass'),(4,8,'brass'),(4,108,'teal'),(0,109,'brass')],7,(-pi/2,0,0))
    save(name,250)
lathe((0,0,0),[(0,0,'iron'),(93,0,'iron'),(122,44,'iron'),(118,44,'steel'),(88,6,'iron'),(0,6,'iron')],16)
lathe((107,0,29),[(9,0,'steel'),(9,42,'steel'),(14,49,'wood'),(15,196,'wood'),(0,199,'brass')],8,(0,1.38,0))
save('pan',250)
lathe((0,0,0),[(0,0,'steel'),(25,7,'steel'),(40,34,'steel'),(38,34,'steel'),(24,10,'steel'),(0,3,'steel')],12)
lathe((35,0,27),[(5,0,'steel'),(6,202,'steel'),(10,211,'wood'),(11,305,'wood'),(0,309,'brass')],7,(0,1.05,0))
save('ladle',250)
block((-54,0,0),(110,22,16),'wood')
for x in [-84,-48,-18]:
    lathe((x,0,16),[(3,0,'brass'),(0,.8,'brass')],8)
blade=[(0,-20),(96,-20),(146,12),(0,12)]
lo=[vertex((x,y,6)) for x,y in blade]
hi=[vertex((x,y,11)) for x,y in blade]
uv=[(0,0),(1,0),(1,1),(0,1)]
face('steel',hi,uv)
face('steel',lo[::-1],uv)
for j in range(4):
    k=(j+1)%4
    face('steel',[lo[j],lo[k],hi[k],hi[j]],uv)
block((0,0,0),(9,29,17),'iron')
save('knife_kitchen',250)
for i in range(3):
    block((0,0,i*7),(140-i*5,103,8),'cloth',i*.028)
    lathe((-67+i*3,-51,4+i*7),[(0,0,'cloth'),(4,0,'cloth'),(4,102,'cloth'),(0,102,'cloth')],6,(-pi/2,0,0))
save('cloth',250)
lathe((0,0,0),[(0,0,'steel'),(58,0,'steel'),(62,10,'steel'),(49,143,'steel'),
     (51,152,'steel'),(47,152,'steel'),(45,132,'steel'),(0,132,'cream')],12)
strand([(50,0,30),(81,0,32),(93,0,61),(89,0,107),(48,0,126)],7,'steel',6)
save('milk_jug',250)
rows=[]
for name,ob in assets.items():
    rows.append([name,len(ob.data.polygons),*np.round(np.array(ob.dimensions)*1000,2),menu.get(name,'')])
(docs/'counts.csv').write_text('id,triangles,width_mm,depth_mm,height_mm,rupees\n'+''.join(','.join(map(str,r))+'\n' for r in rows))
assert len(rows)==31
if 'render' in sys.argv:
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.samples=10
    scene.cycles.use_denoising=True
    scene.render.film_transparent=True
    scene.cycles.film_transparent_glass=True
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.world=bpy.data.worlds.new('Bounce')
    scene.world.color=(.68,.64,.58)
    scene.world.use_nodes=True
    scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.38,.36,.34,1)
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    bpy.ops.object.light_add(type='AREA',location=(-.53,-.38,.82))
    light=bpy.context.object
    light.data.energy=12
    light.data.size=.63
    light.rotation_euler=(-light.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add()
    camera=bpy.context.object
    scene.camera=camera
    camera.data.type='ORTHO'
    camera.data.clip_start=.01
    scene.render.resolution_x=scene.render.resolution_y=256
    for ob in assets.values():ob.hide_render=True
    for name in menu:
        ob=assets[name]
        ob.hide_render=False
        camera.location=(-.42,-.83,.75)
        camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler()
        bpy.context.view_layer.update()
        local=camera.matrix_world.inverted()
        points=np.array([local@v.co for v in ob.data.vertices])
        centre=(points.max(0)+points.min(0))/2
        camera.location+=camera.rotation_euler.to_matrix()@Vector((centre[0],centre[1],0))
        camera.data.ortho_scale=max(np.ptp(points,axis=0)[:2])*1.17
        scene.render.filepath=str(icons/('food_'+name+'.png'))
        bpy.ops.render.render(write_still=True)
        ob.hide_render=True
    camera.data.type='PERSP'
    camera.data.lens=39
    camera.location=(0,-.81,.885)
    camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.film_transparent=False
    scene.render.resolution_x,scene.render.resolution_y=1480,800
    scene.cycles.samples=5
    scene.cycles.use_denoising=True
    light.data.size=1.5
    light.data.energy=24
    bpy.ops.mesh.primitive_plane_add(size=8,location=(0,0,-.0001))
    floor=bpy.context.object
    table=bpy.data.materials.new('Teak')
    table.use_nodes=True
    table.node_tree.nodes.get('Principled BSDF').inputs[0].default_value=(.12,.052,.023,1)
    floor.data.materials.append(table)
    for group,items in [('served',list(menu)),('cleared',[n+'_empty' for n in menu]),('tools',list(assets)[20:])]:
        for ob in assets.values():ob.hide_render=True
        if group=='tools':
            camera.location=(0,-1.04,1.98)
            camera.data.lens=34
            camera.rotation_euler=(-camera.location).to_track_quat('-Z','Y').to_euler()
            places=[(-.89,.33),(-.57,.33),(-.12,.33),(.467,.33),(-.88,-.04),(-.66,-.056),(-.25,-.18),(.27,-.16),(.74,-.16),(-.77,-.31),(.947,.24)]
        else:
            places=[(-.386,.16),(-.206,.16),(-.03,.16),(.169,.16),(.391,.16),(-.36,-.091),(-.177,-.091),(0,-.091),(.175,-.091),(.355,-.091)]
        for key,(x,y) in zip(items,places):
            obj=assets[key]
            obj.location=(x,y,0)
            obj.hide_render=False
        scene.render.filepath=str(docs/(group+'.png'))
        bpy.ops.render.render(write_still=True)
print('PASS cafe food')
