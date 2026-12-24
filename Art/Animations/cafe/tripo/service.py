"""Café blocking and IK on the shared owner rig, 30 fps, -Y forward.
blender -b -P Art/Animations/cafe/tripo/service.py -- sprint skid_stop sprint_tray_one serve_one no_way cook_pan
Each performance is evaluated from all three angles. Retargeted for the supplied Tripo rigs.
"""
import bpy, csv, math, sys, io
import numpy as np
from pathlib import Path
from contextlib import redirect_stdout
from math import pi, sin, cos, tau, radians as rad
from mathutils import Vector, Quaternion, Euler, Matrix
ROOT=Path.cwd()
sys.path[:0]=[str(ROOT/'Tools'),str(ROOT/'Art/Animations/cafe/source')]
from retarget_bvh import aim, chain, joint, set_rotations
from export_clip import world, gap, save
from skin_sheet import points, model, render, png

folder=ROOT/'Art/Animations/cafe/tripo'
review=folder/'review'
review.mkdir(parents=True,exist_ok=True)
specs={
    'sprint':(18,True,4.5,'L0 R9'),
    'skid_stop':(24,False,0,'stand 12'),
    'sprint_tray_one':(18,True,4.5,'L0 R9'),
    'serve_one':(48,False,0,'put 24'),
    'no_way':(72,False,0,'drop 12 | pose 29'),
    'cook_pan':(96,True,0,'toss 36 | catch 48'),
}
def rot(x=0,y=0,z=0):
    return Euler(tuple(map(rad,(x,y,z)))).to_quaternion()

def ease(f,a,b):
    t=max(0,min(1,(f-a)/(b-a)))
    return t*t*(3-2*t)

def track(f,*keys):
    v=Vector(keys[0][1:])
    for a,b in zip(keys,keys[1:]):
        v=v.lerp(Vector(b[1:]),ease(f,a[0],b[0]))
    return v

def running_foot(t,m,scale):
    # A 150 mm ground advance per frame. Roll around the toe pad at release.
    x=m*.10*scale
    if t<=5:
        angle=[0,0,0,0,21.47,53.56][t]
        q=rot(angle,0,4*m)
        pivot=Vector((0,-.127,-.053))*scale
        ankle=Vector((x,-.277+t*.15,.097*scale))+rot(0,0,4*m)@pivot-q@pivot
        return ankle,q,rot(min(0,angle),0,4*m)
    y,h,angle=[(.453,.216,65.4),(.499,.268,66.4),(.476,.328,72.8),(.404,.386,76.3),
        (.289,.434,75.1),(.147,.463,63.5),(-.014,.448,39.8),(-.183,.383,27.3),
        (-.308,.311,18.8),(-.39,.251,16.7),(-.412,.19,12.1),(-.376,.141,7.9)][t-6]
    return Vector((x,y*scale,h*scale)),rot(angle,0,4*m),rot(angle,0,4*m)

def solve(bones,q,upper,lower,root,target,pole,strict=True):
    delta=target-joint(bones,q,upper,root)
    maxspan=(bones[upper].length+bones[lower].length)*.987
    if delta.length>maxspan:
        if strict: raise ValueError(f'{upper} reach {delta.length:.4f} > {maxspan:.4f} at {frame}')
        delta=delta.normalized()*maxspan
    chain(bones,q,upper,lower,delta,Vector(pole))

def fingers(b,q,side,m,support,curl):
    name=side+'Hand'
    down=(b[name].tail_local-b[name].head_local).normalized()
    across=(b[side+'LittleProximal'].head_local-b[side+'IndexProximal'].head_local).normalized()
    normal=across.cross(down).normalized()
    src=Matrix((normal,across,normal.cross(across))).transposed().to_quaternion()
    # Twist to palm up with fingertips directed forward.
    hand=rot(0,0,0)
    if support:
        point=Vector((0,-1,0))
        pinky=Vector((-m,0,0))
        target=Matrix((pinky.cross(point),pinky,point)).transposed().to_quaternion()
        hand=target@src.inverted()
    else:
        hand=q[side+'LowerArm']@rot(0,0,m*6)
    q[name]=hand
    for i,digit in enumerate(['Thumb','Index','Middle','Ring','Little']):
        for j,seg in enumerate(['Proximal','Intermediate','Distal']):
            key=side+digit+seg
            bend=[12,31,42][j]*curl
            q[key]=hand@b[key].matrix_local.to_quaternion()@rot(bend if i else bend*.42)@b[key].matrix_local.to_quaternion().inverted()

def pose(rig,clip,f,chef):
    b=rig.data.bones
    q={x.name:Quaternion() for x in b if x.use_deform}
    scale=b['Hips'].head_local.z/.877
    sprint=clip.startswith('sprint')
    serve=clip=='serve_one'
    skid=clip=='skid_stop'
    pan=clip=='cook_pan'
    shock=clip=='no_way'
    phi=f*tau/specs[clip][0]
    beat=f*tau/18
    dip=ease(f,6,25)-ease(f,27,40) if serve else 0
    stop=ease(f,0,5)-ease(f,5,15) if skid else 0
    amazed=ease(f,9,22)-ease(f,36,49) if shock else 0
    push=ease(f,28,37)-ease(f,37,48) if pan else 0
    breath=sin(phi)*.004
    height=.820+breath-.094*dip-.144*stop-.04*amazed
    lean=5+23*dip-14*stop-10*amazed+7*push
    yaw=(ease(f,0,17)-ease(f,32,54))*49 if shock else 3*sin(phi)
    if pan:
        height-=.015*(1-cos(phi*4))
        lean+=7
    root=Vector((.008*sin(phi),-.013,height))*scale
    if sprint:
        root=Vector((.008*sin(beat),0,.8208-.03145*cos(2*beat+.536)))*scale
        lean=13+2*cos(2*beat)
        yaw=-8*cos(beat)
    elif skid:
        # The game translates the actor 0.60 m along the floor until stand.
        root.y+=.043*stop
    q['Hips']=rot(2,1.5*sin(beat) if sprint else 0,4*cos(beat) if sprint else .16*yaw)
    q['Spine']=rot(.56*lean,0,.41*yaw)
    q['Chest']=rot(.82*lean,0,.73*yaw)
    q['UpperChest']=rot(lean,-3*amazed,yaw)
    q['Neck']=rot(.65*lean,0,.77*yaw)
    q['Head']=rot(3+14*dip+14*pan-12*amazed+2*sin(phi*2),3*amazed,.82*yaw if shock else .26*yaw)
    for i in range(4):
        key='Tail'+str(i+1)
        if key in q:q[key]=rot(24+10*cos(2*beat-i*.56) if sprint else 7+5*sin(phi-i*.53),14*sin((beat if sprint else phi)-i*.55),0)
    props=[]
    for m,side in [(1,'Left'),(-1,'Right')]:
        t=(f+(9 if m<0 else 0))%18
        if sprint:
            target,q[side+'Foot'],q[side+'Toes']=running_foot(t,m,scale)
        else:
            z=b[side+'Foot'].head_local.z
            target=Vector((m*(.182 if chef else .125),.042*m if not skid else m*.101,z))
            q[side+'Foot']=q[side+'Toes']=rot(0,0,7*m)
        solve(b,q,side+'UpperLeg',side+'LowerLeg',root,target,(.11*m,-1,0))
        shoulder=joint(b,q,side+'UpperArm',root)
        w=.369 if chef else .254
        target=Vector((m*w,-.12,.796))
        palm=False
        curl=.74+.08*sin(phi)
        if sprint:
            stride=m*cos(beat-.33)
            target=Vector((m*(w-.046+.154*ease(stride,-.94,.15)),-.176+.236*stride,1.038-.149*stride+.052*cos(2*beat)))
            if clip=='sprint_tray_one' and m>0:
                target=Vector((w+.039,-.384,1.065))
                palm=True
            else:curl=1.76
        elif skid:
            target=track(f,(0,m*w,-.28,1.06),(6,m*(w+.197),-.185,1.11),
                (12,m*(w+.046),-.153,.86),(16,m*.151,-.26,.94),
                (20,m*.181,-.29,.836),(24,m*(w+.04),-.18,.796))
        elif serve:
            if m>0:
                target=track(f,(0,w+.039,-.384,1.065),(11,w+.026,-.424,1.035),
                    (20,.214,-.34,.816),(24,.21,-.29,.721/scale),
                    (29,.296,-.32,.817),(38,w+.115,-.377,.976),(48,w,-.173,.865))
                palm=True
            else:
                target=track(f,(0,-w-.092,-.22,.88),(19,-w-.113,-.152,.878),
                    (29,-w-.096,-.268,.875),(38,-w-.092,-.379,.976),(48,-w,-.173,.865))
                palm=True
        elif shock:
            target=track(f,(0,m*w,-.32,1.028),(12,m*w,-.26,1.158),
                (20,m*.325,-.201,1.38),(27,m*.244,-.058,1.532),
                (35,m*.245,-.062,1.526),(40,m*.327,-.119,1.44),
                (46,m*w,-.319,1.136))
            # Reach across to the opposite cuff. Lift the working wrist clear
            # of the extended forearm, then draw it back towards the elbow.
            if f>=46 and m>0:
                target=track(f,(46,w,-.319,1.136),
                    (53,.035,-.459,1.19),(58,-.024,-.474,1.226),
                    (61,.239,-.359,1.071),(64,.215,-.449,1.04),
                    (68,.274,-.421,1.065),(72,w,-.31,1.05))
            elif f>=46:
                target=track(f,(46,-w,-.319,1.136),
                    (53,-.214,-.449,1.04),(58,-.273,-.421,1.065),
                    (61,-.237,-.397,1.223),(64,.032,-.452,1.19),
                    (68,.024,-.474,1.226),(72,-w,-.31,1.05))
            curl=.37+1.14*ease(f,44,52)
        elif pan:
            if m<0:
                target=Vector((-.333+.024*sin(phi*4),-.338-.044*sin(phi*4)+push*.035,
                    1.01+.02*cos(phi*4)+push*.085))
                curl=1.8
            else: target=Vector((w,-.175+.031*cos(phi*3),.945+.05*sin(phi*2)))
        target*=scale
        pole=Vector((m*.65,.7,-.83))
        if pan or serve:pole=Vector((m*.97,.28,-.65))
        if shock:pole=pole.lerp(Vector((m*.97,-.31,-.6)),ease(f,40,48))
        solve(b,q,side+'UpperArm',side+'LowerArm',root,target,pole,palm and sprint)
        fingers(b,q,side,m,palm,.19 if palm else curl)
        wrist=joint(b,q,side+'Hand',root)
        if m>0 and (serve or clip=='sprint_tray_one'):
            plate=wrist+Vector((0,-.074,.029))
            if serve:
                plate.y-=.158*ease(f,17,24)
                if f>=24:
                    plate=Vector((.21*scale,-.29*scale-.232-.077*ease(f,24,28),.75))
            props.append(('plate_small',plate))
        if pan and m<0:
            pan_pos=wrist+Vector((0,-.151,-.06))
            props.append(('pan',pan_pos))
            h=.2*max(0,1-((f-42)/6)**2)
            props.append(('pakora',pan_pos+Vector((0,-.09,.015+h))))
    set_rotations(rig,q)
    rig.pose.bones['Hips'].location=b['Hips'].matrix_local.inverted()@root
    bpy.context.view_layer.update()
    return props

def bake(clip,chef,quick):
    global frame
    who='cafe_chef_tripo' if chef else 'cafe_host_tripo'
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/f'Art/Rig/{who}_rigged.blend'))
    rig=bpy.data.objects[who].parent
    scene=bpy.context.scene
    scene.render.fps=30
    for o in scene.objects:
        if o.type=='MESH':o.hide_render=o.name!=who
    objects,ids,rgb=model()
    end,loop,speed,events=specs[clip]
    frames=[]
    previous={}
    trays=[]
    worst=0
    for frame in range(end+1):
        scene.frame_set(frame)
        props=pose(rig,clip,frame,chef)
        if clip=='sprint_tray_one': trays.append(props[0][1].z)
        state=world(rig)
        if frame==0:initial=state
        if loop and frame==end: assert gap(initial,state)[0]<.00001
        for side,offset in [('Left',0),('Right',9)]:
            t=(frame+offset)%18
            key=side+'Foot'
            # Front pad from the toe joint, in local metres.
            toe=side+'Toes'
            pos=state[toe].translation
            if previous and (not speed or 1<=t<=5):
                error=(pos-previous[toe].translation-Vector((0,speed/30,0))).length
                worst=max(worst,error)
        previous=state
        for bone in rig.pose.bones:
            if not bone.bone.use_deform:continue
            bone.keyframe_insert('rotation_quaternion',frame=frame,group=bone.name)
            if bone.name=='Hips':bone.keyframe_insert('location',frame=frame,group=bone.name)
        if not quick:
            v=np.vstack([points(o) for o in objects])
            fs,cs=ids,rgb
            if clip in ('cook_pan','serve_one','no_way'):
                height=.75 if clip=='serve_one' else .90
                y=-.47 if clip=='serve_one' else -.25
                top=[(x,d,height) for x,d in [(-.53,y),(-.53,y-.33),(.53,y-.33),(.53,y)]]
                fs=np.vstack([fs,np.array([[0,1,2],[2,3,0]])+len(v)])
                cs=np.vstack([cs,[[144,110,78],[144,110,78]]])
                v=np.vstack([v,top])
            for tag,p in props:
                key='flat' if tag=='plate_small' else tag
                x,y,z=p
                radius={'pan':.119,'pakora':.042,'flat':.11}[key]
                thick=.039 if tag=='pan' else .016
                tint={'pan':[54,47,42],'pakora':[217,126,34],'flat':[181,118,54]}[key]
                ring=[[x+radius*cos(i*pi/6),y+radius*sin(i*pi/6),z+j] for j in (0,thick) for i in range(12)]
                tris=[[i,(i+1)%12,i+12] for i in range(12)]+[[(i+1)%12,12+(i+1)%12,12+i] for i in range(12)]
                tris+=[[12,12+i,13+i] for i in range(1,11)]
                fs=np.vstack([fs,np.array(tris)+len(v)])
                cs=np.vstack([cs,np.tile(tint,(len(tris),1))])
                v=np.vstack([v,ring])
            frames.append(np.hstack([render(v,fs,cs,d,128,165) for d in [(0,-5,.55),(-5,0,.55),(0,5,1)]]))
    print('TEST',clip,who,'toe deviation mm',worst*1000,'tray vertical mm',np.ptp(trays)*1000 if trays else 0,flush=True)
    if worst>.005 or (trays and np.ptp(trays)>.02):raise RuntimeError('Contact error')
    if quick:return
    while len(frames)%5:frames.append(np.full_like(frames[0],239))
    png(review/(clip+'_'+who+'.png'),np.vstack([np.hstack(frames[i:i+5]) for i in range(0,len(frames),5)]))
    if chef==(clip in ['no_way','cook_pan']):
        result=io.StringIO()
        with redirect_stdout(result):save(rig,str(folder/f'cafe_{clip}.fbx'),0,end,loop)
        audit=' | '.join(l for l in result.getvalue().splitlines() if l.startswith(('loop gap','lowest toe','bake error')))
        print(audit,flush=True)
        return [clip,end,round(end/30,4),'yes' if loop else 'no',speed,events,audit]

args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
quick='quick' in args
clips=[n for n in args if n in specs] or list(specs)
path=folder/'clips.csv'
manifest={}
if path.exists():
    with path.open() as f:
        manifest.update((row[0],row) for row in list(csv.reader(f))[1:])
for clip in clips:
    for chef in [clip in ['no_way','cook_pan']]:
        row=bake(clip,chef,quick)
        if row:manifest[clip]=row
if not quick:
    with path.open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('clip last_frame seconds loop speed_mps events bake_check'.split())
        writer.writerows(manifest.values())

if not quick:
 import check_overlap as check
 for who,clips in [('cafe_host_tripo',['sprint','skid_stop','sprint_tray_one','serve_one']),('cafe_chef_tripo',['no_way','cook_pan'])]:
  check.main(str(ROOT/f'Art/Rig/{who}_rigged.blend'),[str(folder/f'cafe_{clip}.fbx') for clip in clips])
