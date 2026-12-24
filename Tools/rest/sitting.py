"""Bake Sheru sitting at 30 fps and inspect the posed skin.
Run from the repo root with blender -b -P Tools/rest/sitting.py
"""
from pathlib import Path
import bpy, sys, math
from mathutils import Matrix, Quaternion, Vector, Euler
ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / 'Tools'))
from retarget_bvh import load_rig, joint, chain, hand, set_rotations, aim
import export_clip


def start():
    rig = load_rig()
    for b in rig.pose.bones:
        for c in list(b.constraints):
            b.constraints.remove(c)
    old = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(ROOT / 'Art/Animations/sheru_idle.fbx'), anim_offset=0)
    src = next(o for o in bpy.data.objects if o not in old and o.type == 'ARMATURE')
    bpy.context.scene.frame_set(0)
    idle = {b.name: (src.matrix_world @ b.matrix).copy() for b in src.pose.bones}
    for o in set(bpy.data.objects) - old:
        bpy.data.objects.remove(o, do_unlink=True)
    return rig, idle

from math import radians as rad, sin, cos, pi

ANIM = ROOT / "Art/Animations"
CLIPS = {
    "seat_turn": (24, False, "turn 4 down 20"),
    "seat_slide": (18, False, "lift 4 down 14"),
    "sit_down": (39, False, "touch 31"),
    "sit_idle": (120, True, ""),
    "sit_relaxed": (150, True, ""),
    "throne_idle": (150, True, ""),
    "sit_nod": (150, True, ""),
    "sit_get_up": (33, False, "free 11"),
}


def ease(a, b, t):
    w = max(0, min(1, (t-a)/(b-a)))
    return w*w*(3-2*w)


def rot(x=0, y=0, z=0):
    return Euler(tuple(map(rad, (x, y, z)))).to_quaternion()


def clip_pose(rig, idle, clip, frame):
    bones = rig.data.bones
    end, loop, _ = CLIPS[clip]
    t = frame/end
    phase = t*2*pi if loop else 0
    down, up = clip == "sit_down", clip == "sit_get_up"
    relaxed, throne = clip == "sit_relaxed", clip == "throne_idle"
    turning, sliding = clip == "seat_turn", clip == "seat_slide"
    lift = ease(0, 6, frame) * (1-ease(18, 24, frame)) if turning else 0
    push = ease(0,5,frame) * (1-ease(13,18,frame)) if sliding else 0
    slide = .25 * ease(4,14,frame) if sliding else 0
    if loop or turning or sliding:
        w, bend, look = 1, 0, 0
    elif down:
        w = ease(8, 34, frame)
        bend = ease(5, 25, frame)*(1-ease(29, 39, frame))
        look = ease(0, 8, frame)*(1-ease(10, 21, frame))
    else:
        w = 1-ease(6, 28, frame)
        bend = ease(0, 9, frame)*(1-ease(10, 29, frame))
        look = 0

    # Build a single desired world frame per bone. Interpolate from the
    # exported idle so all the tiny asymmetries at both joins are retained.
    base = {n: m.to_quaternion() @ bones[n].matrix_local.to_quaternion().inverted()
            for n,m in idle.items()}
    pose = {n: q.copy() for n,q in base.items()}
    root = idle["Hips"].translation.copy()
    seated = Vector((.008, .451, .659))
    root = root.lerp(seated, w)
    root.x += slide
    root.z += .037 * push
    if down:
        root.z += .045 * ease(13,27,frame)*(1-ease(27,33,frame)) - .003*sin(pi*ease(32,38,frame))
    breath = sin(phase)
    lean = (-15 if relaxed else 1 if throne else 10) + 1.3*breath
    nod = 0
    if clip == 'sit_nod':
        nod = 29*(ease(0, .42, t)-ease(.42,.48,t)) + 17*(ease(.54,.86,t)-ease(.86,1,t))
    glance = 14*sin(phase)*sin(phase/2)**2 if clip == 'sit_idle' else 0
    move = ease(0, 10, frame) if down else 1-ease(22,33,frame) if up else 1
    shift = w * lean - lift * 12 + push * 4 + bend * (29 if up else 23)
    def point(name, q):
        pose[name] = base[name].slerp(q, move)
    point('Hips',rot(4*w + 8*bend))
    point('Spine',rot(.65*shift))
    point('Chest',rot(shift,0,-10*look))
    point('UpperChest',rot(shift,0,-16*look))
    for side in ('Left','Right'):
        point(side+'Shoulder',pose['UpperChest'])
    point('Neck',rot(shift*.47 + nod*.38,0,-31*look + .4*glance))
    point('Head',rot(shift*.25 + nod - (7 if throne else 0), 3*look, -53*look + glance))
    for i in (1,2):
        point('ManeBack'+str(i),rot(shift*.35 + nod*.45 + 2*sin(phase-i/4)*sin(phase/2)**2,
                                   0, -25*look + .55*glance))
    point('Pendant',rot(shift*.4,0,-13*look))

    for side, sign in [('Left',1),('Right',-1)]:
        thigh, shin, foot = [side+k for k in ('UpperLeg','LowerLeg','Foot')]
        ankle = idle[foot].translation.copy()
        ankle.z += lift*.12 + push*.035
        ankle.x += slide
        ankle.y -= lift*.18
        hip = joint(bones, pose, thigh, root)
        if relaxed and sign == -1:
            ankle = Vector((.237, .049, .757 + .008*sin(phase*3)))
            pose[foot] = rot(6, -20, 76)
            pole = Vector((-2,-1,.4))
        else:
            pole = Vector((sign*(.53 if throne else .39),-1,.05))
        span = ankle-hip
        # Match the IK plane to standing knees before bending.
        axis = span.normalized()
        initial = idle[shin].translation - idle[thigh].translation
        rest = (idle[foot].translation-idle[thigh].translation).normalized()
        standing = (initial - rest*initial.dot(rest)).normalized()
        pole = standing.lerp(pole, ease(0,.4,w))
        chain(bones,pose,thigh,shin,span,pole)
        for name in (thigh,shin):
            # Retain the original twist while solving for the new axis.
            v = bones[name].tail_local-bones[name].head_local
            pose[name] = (base[name] @ v).rotation_difference(pose[name] @ v) @ base[name]

        upper, lower, palm = [side+k for k in ('UpperArm','LowerArm','Hand')]
        shoulder = joint(bones,pose,upper,root)
        elbowPole = Vector((sign*.67,1,-.6))
        wrist = Vector((sign*.235,.122,.72))
        wrist = wrist.lerp(Vector((sign*.292,.378,.575)),push)
        wrist.x += slide
        if throne:
            wrist = Vector((sign*.564,.22,.865))
        if relaxed:
            if sign == 1:
                wrist = Vector((.687,.742,.966))
                elbowPole = Vector((.15,.31,-1))
            else:
                wrist = Vector((-.285,.26,.789))
        if down or up:
            hitch = (ease(0,10,frame)*(1-ease(12,26,frame)) if down else
                     ease(13,25,frame)*(1-ease(26,33,frame)))
            trouser = root+Vector((sign*.277,-.079,.018+.05*hitch))
            wrist = wrist.lerp(trouser,hitch)
            if up:
                wrist.y -= .068*bend
            wrist = idle[palm].translation.lerp(wrist,move)
        reach = wrist-shoulder
        if reach.length > bones[upper].length + bones[lower].length - .002:
            reach.length = bones[upper].length + bones[lower].length - .002
        chain(bones,pose,upper,lower,reach,elbowPole)
        if not loop:
            for name in (upper,lower):
                pose[name] = base[name].slerp(pose[name],move)
        hand(bones,pose,side,sign,-1.32 if throne else -1.17,0)
        turn = rot(0,-sign*(62+push*25),0)
        if relaxed and sign == 1:
            turn = rot(0,-38,65)
        for n in pose:
            if n.startswith(side) and n not in (thigh,shin,foot,side+'Toes',side+'Shoulder',upper,lower):
                q = turn @ pose[n]
                if throne and sign == -1 and ('Index' in n or 'Middle' in n):
                    q = rot(17*sin(pi*ease(.38,.51,t)),0,0) @ q
                pose[n] = base[n].slerp(q,move)
    if (down and frame == 0) or (up and frame == end):
        pose = base
    set_rotations(rig,pose)
    rig.pose.bones["Hips"].location = bones["Hips"].matrix_local.inverted() @ root
    bpy.context.view_layer.update()
# A small orthographic renderer for inspecting the evaluated LOD0 skin at every
# frame. Per-triangle albedo comes from Sheru's packed colour texture.
import numpy as np
import zlib
import struct


def png(path, image):
    def chunk(tag, data):
        return struct.pack('!I',len(data))+tag+data+struct.pack('!I',zlib.crc32(tag+data))
    h,w,_=image.shape
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!IIBBBBB',w,h,8,2,0,0,0))+
                     chunk(b'IDAT',zlib.compress(b''.join(b'\0'+row.tobytes() for row in image),4))+chunk(b'IEND',b''))


def points(o):
    mesh = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v = np.empty(3*len(mesh.vertices), np.float32)
    mesh.vertices.foreach_get('co',v)
    transform = np.asarray(o.matrix_world)
    return v.reshape(-1,3) @ transform[:3,:3].T + transform[:3,3]


def model():
    objects, faces, rgb = [], [], []
    offset = 0
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or o.hide_render:
            continue
        objects.append(o)
        mesh=o.data
        mesh.calc_loop_triangles()
        tri=mesh.loop_triangles
        ids=np.empty(len(tri)*3,np.int32)
        tri.foreach_get('vertices', ids)
        faces.append(ids.reshape(-1,3)+offset)
        offset+=len(mesh.vertices)
        mat=mesh.materials[0]
        node=next((n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and
                   n.image.colorspace_settings.name=='sRGB'),None)
        if node and mesh.uv_layers.active:
            image=node.image
            texels=np.empty(len(image.pixels),np.float32)
            image.pixels.foreach_get(texels)
            w,h=image.size
            uvdata=mesh.uv_layers.active.data
            uv=np.empty(len(uvdata)*2,np.float32)
            uvdata.foreach_get('uv',uv)
            tri.foreach_get('loops',ids)
            uv=uv.reshape(-1,2)[ids.reshape(-1,3)].mean(axis=1)%1
            rgb.append(texels.reshape(h,w,-1)[(uv[:,1]*h).astype(int),(uv[:,0]*w).astype(int),:3]*255)
        else:
            rgb.append(np.tile([90,91,98] if 'Body' in o.name else [205,159,77],(len(tri),1)))
    return objects,np.vstack(faces),np.vstack(rgb)


def furniture(throne=False):
    v,ids,colors=[],[],[]
    def box(x0,x1,y0,y1,z0,z1,color):
        base=len(v)
        v.extend([(x,y,z) for z in (z0,z1) for y in (y0,y1) for x in (x0,x1)])
        for a,b,c,d in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)]:
            ids.extend([(base+a,base+b,base+c),(base+a,base+c,base+d)])
            colors.extend([color,color])
    width=.59 if throne else .36
    box(-width,width,.08,.75,.075,.428,[36,78,86])
    box(-width,width,.06,.67,.428,.5,[72,135,139])
    box(-width,width,.64,.76,.5,.90,[54,112,121])
    v[-4:]=[(x,y+.1,z) for x,y,z in v[-4:]]
    for sign in [-1,1]:
        x=width*sign
        box(x-.043,x+.043,.10,.73,.08,.81 if throne else .62,[45,96,108])
    return np.array(v), np.array(ids), np.array(colors)


def render(v,ids,rgb,eye,w,h):
    # Project, then sample pixel centres by barycentric coordinates and
    # depth-sort overlapping fragments. Work from both sides of the triangles.
    d=Vector(eye).normalized()
    x=Vector((0,0,1)).cross(d).normalized()
    m=np.array([x,-d.cross(x),d])
    p=(v-(0,.17,1.02))@m.T*(h/2.2)+(w*.5,h*.5,0)
    a=p[ids]
    normal=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
    light=np.abs(normal@np.array([-.35,-.62,.7]))/np.maximum(np.linalg.norm(normal,axis=1),1.e-10)
    rgb=(rgb*(.57+light[:,None]*.58)).clip(0,255).astype(np.uint8)
    left,top=np.maximum(0,np.ceil(a[:,:,:2].min(axis=1))).astype(int).T
    right,bottom=np.minimum([w-1,h-1],np.floor(a[:,:,:2].max(axis=1))).astype(int).T
    count=(right-left+1).clip(0)*(bottom-top+1).clip(0)
    pix=np.repeat(np.arange(len(count)),count)
    i=np.arange(len(pix))-np.repeat(count.cumsum()-count,count)
    width=(right-left+1)[pix]
    x=left[pix]+i%width
    y=top[pix]+i//width
    u,v,z=a[pix,0].T
    du,dv,dz=(a[pix,1]-a[pix,0]).T
    eu,ev,ez=(a[pix,2]-a[pix,0]).T
    denom=du*ev-eu*dv
    with np.errstate(divide='ignore',invalid='ignore'):
        s=((x-u)*ev-(y-v)*eu)/denom
        t=((y-v)*du-(x-u)*dv)/denom
        ok=(s>=0)&(t>=0)&(s+t<=1)
    depth=z[ok]+s[ok]*dz[ok]+t[ok]*ez[ok]
    order=depth.argsort()
    canvas=np.full((h,w,3),(208,215,219),np.uint8)
    canvas[int(h*.945):]=(181,193,197)
    canvas[y[ok][order],x[ok][order]]=rgb[pix[ok][order]]
    return canvas
def bake(clip, preview=False):
    rig,idle=start()
    end,loop,event=CLIPS[clip]
    objects,ids,colors=model()
    vs,fs,cs=furniture(clip=='throne_idle')
    body=bpy.data.objects['Sheru_Body_LOD0']
    scene=bpy.context.scene
    scene.render.fps=30
    rest = rig.data.bones
    contacts=[]
    frames=[]
    first=last=None
    for f in range(end+1):
        scene.frame_set(f)
        clip_pose(rig,idle,clip,f)
        state=export_clip.world(rig)
        if f==0:
            first=state
        last=state
        # Compare world matrices, including each toe, against the imported idle.
        for side in ('Left','Right'):
            if clip in ("seat_slide","seat_turn") or (clip=="sit_relaxed" and side=="Right"):
                continue
            for n in ('Foot','Toes'):
                name=side+n
                if (state[name].translation-idle[name].translation).length>.0001:
                    raise RuntimeError(f'{clip} frame {f}: {name} moved')
        if clip == 'seat_turn':
            knee = max(state[side+'LowerLeg'].translation.z for side in ('Left','Right'))
            if knee>.66:
                raise RuntimeError(f'Knee too high at {f}: {knee}')
        for bone in rig.pose.bones:
            if not bone.bone.use_deform:
                continue
            bone.keyframe_insert('rotation_quaternion',frame=f,group=bone.name)
            if bone.name=='Hips':
                bone.keyframe_insert('location',frame=f,group=bone.name)
        x,y,z=points(body).T
        low=z[(abs(x)<.35)&(y>.27)&(y<.64)].min(initial=1)
        if low < .48 and clip not in ('seat_turn','seat_slide'):
            print('Deep',clip,f,low)
        if low<=.5:
            contacts.append(f)
        if f in (0,end):
            print(clip,'frame',f,'seat',round(low,4))
        # Keep all frames at review resolution, three views per tile.
        if not preview or f % 10 == 0 or f==end:
            v=np.vstack([points(o) for o in objects])
            frames.append(np.hstack([render(np.vstack([v,vs]),np.vstack([ids,fs+len(v)]),np.vstack([colors,cs]),eye,144,168)
                                    for eye in [(0,-6,.65),(-6,0,.65),(0,6,1)]]))
    if loop and export_clip.gap(first,last)[0]>.00001:
        raise ValueError('loop seam')
    if clip in ('sit_down','sit_get_up'):
        event='touch '+str(min(contacts)) if clip=='sit_down' else 'free '+str(max(contacts)+1)
        print('Event',event)
    review=ANIM/'review'
    review.mkdir(exist_ok=True)
    cols=5
    while len(frames)%cols:
        frames.append(np.full_like(frames[0],244))
    sheet=np.vstack([np.hstack(frames[i:i+cols]) for i in range(0,len(frames),cols)])
    png(review/('sheru_'+clip+'.png'),sheet)
    if preview:
        return
    import contextlib,io,csv
    stream=io.StringIO()
    with contextlib.redirect_stdout(stream):
        baked=export_clip.save(rig,str(ANIM/('sheru_'+clip+'.fbx')),0,end,loop=loop)
    print(stream.getvalue())
    if clip in ('sit_down','sit_get_up','sit_idle'):
        if clip!='sit_idle':
            stand=baked[0 if clip=='sit_down' else end]
            print('Idle seam',export_clip.gap(stand,idle))
        global reference
        join=baked[end if clip=='sit_down' else 0]
        if reference is None:
            reference=join
        else:
            diff=export_clip.gap(join,reference)
            print('Sit seam',diff)
            assert diff[0]<.0001
    checks=' | '.join(line for line in stream.getvalue().splitlines() if line.startswith(('loop gap','lowest toe','bake error')))
    table=ANIM/'clips.csv'
    rows=list(csv.reader(table.read_text(encoding='utf-8').splitlines()))
    rows=[r for r in rows if r and r[0]!=clip]
    rows.append([clip,end,round(end/30,4),'yes' if loop else 'no',0,event,checks])
    with table.open('w',encoding='utf-8',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows(rows)


reference=None
if __name__=='__main__':
    for name in CLIPS:
        if '--' in sys.argv and name not in sys.argv[sys.argv.index('--')+1:]:
            continue
        bake(name, '--preview' in sys.argv)
