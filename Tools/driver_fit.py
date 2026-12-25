"""Python twin of Game/Assets/Scripts/DriverFit.cs, to try the driving pose in a real car.
Usage: python Tools/driver_fit.py driver.png [car.glb]     Needs: pip install bpy numpy pillow
Unity axes, in car metres: x right, y up, z forward. Change the numbers in CARS first, then copy them to the Cabin of that car."""
import bpy,numpy as np,sys,math,os
from mathutils import Matrix,Vector,Quaternion
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=sys.argv[1] if len(sys.argv)>1 else 'driver.png'
CARFILE=sys.argv[2] if len(sys.argv)>2 else ROOT+'/Art/Kits/car_white_gold/car_white_gold_lod0.glb'
HEADP=6;TURN=60;GRIP=12;WR=(.03,.035,-.03);FD=(.9,.12,.4)
CARS={  # his size, seat, recline, hips, ankle, middle of the steering wheel, its axis towards him, its radius
    'car_white_gold':(.85,(.36,-.08,.17),13,(.3625,.27,.22),(.13,.235,.80),(.362,.678,.575),(0,.251,-.968),.156),
    'car_black_blue':(.74,(.345,.04,.07),12,(.345,.37,.17),(.12,.33,.64),(.337,.805,.413),(0,.246,-.969),.15),
    'car_bijli':(0.84,(0.344,-0.06,0.11),14,(0.344, 0.27, 0.19),(0.13, 0.235, 0.79),(0.344, 0.725, 0.541),(-0.0, 0.409, -0.912),0.178),
    'car_samrat':(0.85,(0.365,-0.08,0.16),14,(0.365, 0.25, 0.24),(0.13, 0.23, 0.8),(0.365, 0.75, 0.554),(-0.0, 0.765, -0.644),0.1845),
    'car_cheetah':(0.72,(0.424,-0.11,-0.02),20,(0.424, 0.225, 0.06),(0.115, 0.25, 0.56),(0.424, 0.603, 0.344),(0.0, 0.062, -0.998),0.157),
    'car_angaar':(0.86,(0.32,-0.07,0.14),13,(0.32, 0.265, 0.22),(0.12, 0.235, 0.82),(0.32, 0.709, 0.595),(0.0, 0.152, -0.988),0.1815),
    'car_badshah':(0.86,(0.369,0.08,-0.18),12,(0.369, 0.41, -0.1),(0.13, 0.33, 0.52),(0.369, 0.849, 0.241),(-0.0, 0.382, -0.924),0.1835),
    'car_nawab':(0.88,(0.389,0.25,0.01),12,(0.389, 0.58, 0.09),(0.13, 0.4, 0.65),(0.389, 0.956, 0.466),(0.0, 0.401, -0.916),0.19),
    'car_pahadi':(0.86,(0.384,0.63,0.04),10,(0.384, 0.96, 0.12),(0.13, 0.72, 0.62),(0.384, 1.317, 0.504),(-0.0, 0.323, -0.947),0.192),
    'car_roadster':(.8,(.375,-.05,.05),14,(.375,.265,.19),(.13,.235,.77),(.375,.721,.465),(0,.265,-.964),.16),
    'car_p1':(.74,(.319,-.03,.13),16,(.319,.30,.23),(.12,.24,.75),(.319,.691,.521),(0,.298,-.955),.14),
}
SC,SEAT,RECL,HIP,ANK,WC,AX,RAD=CARS[next((n for n in CARS if n in CARFILE),'car_white_gold')]
C=Matrix(((-1,0,0),(0,0,-1),(0,1,0)))  # unity -> blender (x right=-x, z fwd=-y)
u2b=lambda v:C@Vector(v)
bpy.ops.wm.open_mainfile(filepath=ROOT+'/Art/Rig/sheru_rigged.blend')
S=bpy.context.scene;rig=bpy.data.objects['sheru_rig'];PB=rig.pose.bones
for pb in PB:
    for c in list(pb.constraints):pb.constraints.remove(c)
SEAT=Vector(SEAT);WC=Vector(WC)
bpy.ops.import_scene.gltf(filepath=CARFILE);BK=[o for o in bpy.context.selected_objects]
car=bpy.data.objects.new('car',None);S.collection.objects.link(car)
for o in BK:
    if o.parent is None:o.parent=car
K=1/SC;car.matrix_world=Matrix.Translation(u2b(-SEAT*K))@Matrix.Scale(K,4)
def cs(v):return (Vector(v)-SEAT)*K      # car metres to Sheru's own metres
# fingers from the clip
oo=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=ROOT+'/Art/Animations/sheru_car_drive.fbx',anim_offset=0);new=[o for o in bpy.data.objects if o not in oo];src=next(o for o in new if o.type=='ARMATURE');S.frame_set(0)
FI=[n for n in PB.keys() if any(k in n for k in('Thumb','Index','Middle','Ring','Little'))]
LR={b.name:((b.parent.matrix_local.inverted() if b.parent else Matrix())@b.matrix_local).copy() for b in rig.data.bones}
FQ={}
for n in FI:
    q=src.pose.bones[n];FQ[n]=(LR[n].inverted()@(q.parent.matrix.inverted()@q.matrix)).to_quaternion()
for o in new:bpy.data.objects.remove(o)
REST={b.name:b.matrix_local.to_quaternion() for b in rig.data.bones}   # rest orientation when facing forward
def up():bpy.context.view_layer.update()
def pos(n):return PB[n].head.copy()
def setrot(n,q):
    m=q.to_matrix().to_4x4();m.translation=PB[n].head;PB[n].matrix=m;up()
def frame(px=0,py=0,pz=0):
    """Unity-style: pitch forward px, turn right py, roll to the left pz, as a Blender rotation"""
    f=Matrix.Rotation(math.radians(px),3,'X')      # leaning forward about Blender +X (left axis): top goes to -y
    return (Matrix.Rotation(math.radians(-py),3,'Z')@f@Matrix.Rotation(math.radians(pz),3,'Y')).to_quaternion()
def ik(a,b,c,t,pole):
    A,B,D=pos(a),pos(b),pos(c);la=(B-A).length;lb=(D-B).length;v=t-A;d=min(max(v.length,abs(la-lb)+.001),(la+lb)*.998);u=v.normalized();p=(pole-u*pole.dot(u)).normalized();ca=max(-1,min(1,(la*la+d*d-lb*lb)/(2*la*d)));M=A+u*(la*ca)+p*(la*math.sqrt(1-ca*ca))
    setrot(a,(B-A).rotation_difference(M-A)@PB[a].matrix.to_quaternion());B,D=pos(b),pos(c);setrot(b,(D-B).rotation_difference((A+u*d)-B)@PB[b].matrix.to_quaternion());return (pos(c)-t).length
def basis(f,s):
    f=f.normalized();s=(s-f*s.dot(f)).normalized();n=f.cross(s);return Matrix((f,s,n)).transposed()

AX=Vector(AX).normalized()    # turning axis of the wheel, towards the driver and up
def drive(steer=0,side=0,brake=0,gas=0,recl=RECL):
    for pb in PB:pb.matrix_basis=Matrix()
    up();q=lambda f:f
    L=-recl+brake*7-gas*2;roll=-side*5        # side: + when he is pushed to his right
    hip=cs(HIP);m=frame(-recl*.9,0,roll*.2).to_matrix().to_4x4()@REST['Hips'].to_matrix().to_4x4();m.translation=u2b(hip);PB['Hips'].matrix=m;up()
    for n,k,r in(('Spine',.9,.4),('Chest',.75,.8),('UpperChest',.55,1)):setrot(n,frame(L*k,steer*5*r,roll*r)@REST[n])
    setrot('Neck',frame(L*.2+4,steer*6,roll*.6)@REST['Neck']);setrot('Head',frame(HEADP+brake*3,steer*16,roll*.1)@REST['Head'])
    miss=[]
    rot=Quaternion(u2b(AX),math.radians(-steer*TURN))   # sign checked in the picture
    ux=Vector((1,0,0));uy=AX.cross(ux).normalized();uy=uy if uy.y>0 else -uy
    for s,x in(('Left',-1),('Right',1)):
        fb=frame(L*.5,steer*5,roll)
        for n in('Shoulder','UpperArm','LowerArm','Hand'):setrot(s+n,fb@REST[s+n])
        ang=math.radians(GRIP);radial=ux*(x*math.cos(ang))+uy*math.sin(ang);tang=(uy*math.cos(ang)-ux*(x*math.sin(ang)))
        R=lambda v:C.inverted()@(rot@u2b(v))
        g=WC+R(radial*RAD)
        # wrist sits behind and outside the rim
        w=g+R(radial*WR[0]+AX*WR[1]+tang*WR[2])
        miss.append(ik(s+'UpperArm',s+'LowerArm',s+'Hand',u2b(cs(w)),u2b((x*.62,-.75,-.1))))
        d=pos(s+'MiddleProximal')-pos(s+'Hand');ac=pos(s+'IndexProximal')-pos(s+'LittleProximal')
        fw=R(-AX*FD[0]-radial*FD[1]+tang*FD[2]);acr=R(tang*1.0-AX*.1)
        want=basis(u2b(fw),u2b(acr));setrot(s+'Hand',(want@basis(d,ac).inverted()).to_quaternion()@PB[s+'Hand'].matrix.to_quaternion())
        for f in FI:
            if f.startswith(s):PB[f].rotation_mode='QUATERNION';PB[f].rotation_quaternion=FQ[f]
        ank=Vector(ANK);ank.x=HIP[0]+x*ank.x
        if s=='Right':ank.x+=-.10*brake
        for n in('UpperLeg','LowerLeg','Foot'):setrot(s+n,frame(-60 if n=='UpperLeg' else 0,0,0)@REST[s+n])
        miss.append(ik(s+'UpperLeg',s+'LowerLeg',s+'Foot',u2b(cs(ank)),u2b((x*.25,1,.2))))
        press=(max(brake,gas) if s=='Right' else 0)
        setrot(s+'Foot',frame(-38+14*press,x*6,0)@REST[s+'Foot']);setrot(s+'Toes',frame(-38+14*press,x*6,0)@REST[s+'Toes'])
    print('drive',steer,'miss mm',[round(m*1000) for m in miss],'head top z',round(max((rig.matrix_world@pb.tail).z for pb in PB)*SC+SEAT.y,2),'elbow',[round(math.degrees((pos(s+'LowerArm')-pos(s+'UpperArm')).angle(pos(s+'Hand')-pos(s+'LowerArm')))) for s in('Left','Right')])

S.render.engine='CYCLES';S.cycles.samples=10
S.world=bpy.data.worlds.new('w');S.world.use_nodes=True;b=S.world.node_tree.nodes.get('Background') or S.world.node_tree.nodes.new('ShaderNodeBackground');b.inputs[0].default_value=(.75,.85,1,1);b.inputs[1].default_value=1.2
from PIL import Image
c=bpy.data.objects.new('c',bpy.data.cameras.new('c'));S.collection.objects.link(c);S.camera=c;c.data.type='ORTHO'
for o in bpy.data.objects:
    if o.name.endswith(('LOD1','LOD2')):o.hide_render=True
def shot(frm,to,scale,clip,out,w=420,h=420):
    c.data.ortho_scale=scale*K;f=u2b(cs(frm));t=u2b(cs(to));c.location=f;c.rotation_euler=(t-f).to_track_quat('-Z','Y').to_euler();c.data.clip_start=clip*K;S.render.resolution_x=w;S.render.resolution_y=h;S.render.filepath=out;bpy.ops.render.render(write_still=True);return Image.open(out).convert('RGB')
bpy.ops.mesh.primitive_torus_add(major_radius=RAD*K,minor_radius=.014*K,major_segments=40);tor=bpy.context.object;tor.rotation_mode='QUATERNION';tor.rotation_quaternion=Vector((0,0,1)).rotation_difference(u2b(AX));tor.location=u2b(cs(WC))
S.view_settings.exposure=1
V=[dict(),dict(steer=1,side=-1),dict(steer=-1,side=1),dict(brake=1),dict(steer=.5,side=-.5,gas=1)]
W=Image.new('RGB',(420*len(V),1260));T=os.path.abspath(OUT)
for i,v in enumerate(V):
    drive(**v)
    for o in BK:o.hide_render=False
    W.paste(shot((3,.72,.25),(.3,.72,.25),1.5,2.25,T),(i*420,0))             # door cut away
    W.paste(shot((1.2,1.05,2.6),(.3,.85,.2),1.3,.1,T),(i*420,420))           # through the glass
    for o in BK:o.hide_render=True
    W.paste(shot((.9,1.05,1.7),(.36,.72,.45),.95,.1,T),(i*420,840))          # Sheru alone, with a ring for the wheel
W.save(OUT)
