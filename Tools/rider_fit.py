"""Python twin of Game/Assets/Scripts/RiderFit.cs, to try the riding pose on the real models.
Usage: python Tools/rider_fit.py rider.png     Needs: pip install bpy numpy pillow
Unity axes: x right, y up, z forward. Change the numbers here first, then copy them to the C# file."""
import bpy,numpy as np,sys,math,os
from mathutils import Matrix,Vector,Quaternion
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C=Matrix(((-1,0,0),(0,0,-1),(0,1,0)))  # unity -> blender (x right=-x, z fwd=-y)
u2b=lambda v:C@Vector(v)
bpy.ops.wm.open_mainfile(filepath=ROOT+'/Art/Rig/sheru_rigged.blend')
S=bpy.context.scene;rig=bpy.data.objects['sheru_rig'];PB=rig.pose.bones
for pb in PB:
    for c in list(pb.constraints):pb.constraints.remove(c)
with bpy.data.libraries.load(os.path.join(ROOT,'Art/Models/bike_sport.blend')) as (a,b):b.objects=a.objects[:]
BK=list(b.objects)
for o in BK:S.collection.objects.link(o)
bpy.context.view_layer.update()
fork=bpy.data.objects['Fork_and_bars'];fr=fork.matrix_basis.copy()
bikeRoot=bpy.data.objects.new('visible',None);S.collection.objects.link(bikeRoot)
for o in BK:
    if o.parent is None:o.parent=bikeRoot
# fingers from the clip
oo=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=ROOT+'/Art/Animations/sheru_bike_ride.fbx',anim_offset=0);new=[o for o in bpy.data.objects if o not in oo];src=next(o for o in new if o.type=='ARMATURE');S.frame_set(0)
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
def ride(steer=0,lean=0,wheelie=0,tuck=0,stop=0):
    bikeRoot.matrix_world=Matrix();fork.matrix_basis=fr;up()
    fax=u2b((0,1,-.36)).normalized();fq=Quaternion(fax,math.radians(-steer*20))    # right turn = clockwise from above
    F0=fork.matrix_world.translation.copy();fork.matrix_world=Matrix.Translation(F0)@fq.to_matrix().to_4x4()@Matrix.Translation(-F0)@fork.matrix_world;up()
    for pb in PB:pb.matrix_basis=Matrix()
    up()
    side=lean*.004
    hip=Vector((-side*.6-stop*.03,.93-.02*stop,-.25-.03*tuck))
    for i in range(6):
        L=30+20*tuck-wheelie*.18+i*3
        roll=lean*.25
        m=frame(L*.55,0,roll*.3).to_matrix().to_4x4()@REST['Hips'].to_matrix().to_4x4();m.translation=u2b(hip);PB['Hips'].matrix=m;up()
        for n,k,r in(('Spine',.9,.5),('Chest',1.2,.8),('UpperChest',1.45,1)):setrot(n,frame(L*k,0,roll*r)@REST[n])
        reach=max((u2b((x*.30,1.005,.365))-pos(s+'UpperArm')).length/((pos(s+'LowerArm')-pos(s+'UpperArm')).length+(pos(s+'Hand')-pos(s+'LowerArm')).length) for s,x in(('Left',-1),('Right',1)))
        if reach<.965:break
    setrot('Neck',frame(L*.7,0,-lean*.1)@REST['Neck']);setrot('Head',frame(4+6*tuck-wheelie*.0,steer*12,-lean*.55)@REST['Head'])
    miss=[]
    for s,x in(('Left',-1),('Right',1)):
        fb=frame(L*1.45,0,roll)
        for n in('Shoulder','UpperArm','LowerArm','Hand'):setrot(s+n,fb@REST[s+n])
        t=F0+fq@(u2b((x*.305,1.005,.365))-F0)
        miss.append(ik(s+'UpperArm',s+'LowerArm',s+'Hand',t,u2b((x*.75,-.55,-.35))))
        d=pos(s+'MiddleProximal')-pos(s+'Hand');ac=pos(s+'IndexProximal')-pos(s+'LittleProximal')
        want=basis(fq@u2b((x*.12,-.42,.9)),fq@u2b((-x*.92,.22,-.30)));setrot(s+'Hand',(want@basis(d,ac).inverted()).to_quaternion()@PB[s+'Hand'].matrix.to_quaternion())
        for f in FI:
            if f.startswith(s):PB[f].rotation_mode='QUATERNION';PB[f].rotation_quaternion=FQ[f]
        dn=stop if s=='Left' else 0
        ank=Vector((x*.275,.525,-.30)).lerp(Vector((x*.37,.135,-.13)),dn)
        for n in('UpperLeg','LowerLeg','Foot'):setrot(s+n,frame(0,0,0)@REST[s+n])
        miss.append(ik(s+'UpperLeg',s+'LowerLeg',s+'Foot',u2b(ank),u2b((x*(.22+.1*dn),.45,.9))))
        setrot(s+'Foot',frame(12-4*dn,x*8,0)@REST[s+'Foot'])
        setrot(s+'Toes',frame(-2,x*8,0)@REST[s+'Toes'])
    print('ride',dict(steer=steer,lean=lean,wheelie=wheelie,tuck=tuck,stop=stop),'torso',L,'reach',round(reach,2),'miss mm',[round(m*1000) for m in miss],'knees',[tuple(round(v,2) for v in (C.inverted()@pos(s+'LowerLeg'))) for s in('Left','Right')])
if __name__=='__main__':
    OUT=sys.argv[1] if len(sys.argv)>1 else 'rider.png'
    def shot(c,frm,to,scale,w,h,out):
        c.data.type='ORTHO';c.data.ortho_scale=scale;c.location=Vector(frm);c.rotation_euler=(Vector(to)-Vector(frm)).to_track_quat('-Z','Y').to_euler();S.render.resolution_x=w;S.render.resolution_y=h;S.render.filepath=out;bpy.ops.render.render(write_still=True);return Image.open(out).convert('RGB')
    from PIL import Image
    S.render.engine='CYCLES';S.cycles.samples=8;S.view_settings.view_transform='Standard';S.world=bpy.data.worlds.new('w');S.world.use_nodes=True;b=S.world.node_tree.nodes.get('Background') or S.world.node_tree.nodes.new('ShaderNodeBackground');b.inputs[0].default_value=(.75,.85,1,1);b.inputs[1].default_value=.9
    l=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN'));l.data.energy=3;l.rotation_euler=(.8,.6,-.6);S.collection.objects.link(l);c=bpy.data.objects.new('c',bpy.data.cameras.new('c'));S.collection.objects.link(c);S.camera=c
    for o in bpy.data.objects:
        if o.name.endswith(('LOD1','LOD2')):o.hide_render=True
    CASES=[dict(),dict(tuck=1),dict(steer=.8,lean=-32),dict(wheelie=45),dict(stop=1),dict(steer=-1)]
    W=Image.new('RGB',(480*len(CASES),1440))
    for i,k in enumerate(CASES):
        ride(**k)
        # lean the whole bike with rider for the picture
        T=(Matrix.Rotation(math.radians(k.get('lean',0)),4,'Y')@Matrix.Rotation(math.radians(-k.get('wheelie',0)),4,'X')) if k else Matrix()
        bikeRoot.matrix_world=T;rig.matrix_world=T;up()
        for j,(p,q,sc) in enumerate((((5,0,1),(0,0,.9),2.3),((0,-5,1.2),(0,0,.95),2.0),((2.5,2,2.2),(.3,-.4,.95),.5))):W.paste(shot(c,p,q,sc,480,480,os.path.abspath(OUT)),(i*480,j*480))
        rig.matrix_world=Matrix()
    W.save(OUT)
