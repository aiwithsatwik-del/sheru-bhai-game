"""Shows how Sheru holds his phone, his keys and a case, with the same numbers as Game/Assets/Scripts/HandHold.cs.
Usage: python Tools/hand_hold.py OUT.png     needs bpy and pillow. Change a number here, look, then copy it to HandHold.cs."""
import bpy,numpy as np,sys,math,os
from mathutils import Matrix,Vector,Quaternion
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C=Matrix(((-1,0,0),(0,0,-1),(0,1,0)))  # unity -> blender (x right=-x, z fwd=-y)
u2b=lambda v:C@Vector(v)
bpy.ops.wm.open_mainfile(filepath=ROOT+'/Art/Rig/sheru_rigged.blend')
S=bpy.context.scene;rig=bpy.data.objects['sheru_rig'];PB=rig.pose.bones
for pb in PB:
    for c in list(pb.constraints):pb.constraints.remove(c)
# fingers from the clip
FI=[n for n in PB.keys() if any(k in n for k in('Thumb','Index','Middle','Ring','Little'))]
def loadclip(c):
    oo=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=ROOT+f'/Art/Animations/sheru_{c}.fbx',anim_offset=0);new=[o for o in bpy.data.objects if o not in oo];src=next(o for o in new if o.type=='ARMATURE');f0,f1=(int(round(v)) for v in src.animation_data.action.frame_range);D=[]
    for f in range(f0,f1):
        S.frame_set(f);D.append({b.name:(src.matrix_world@b.matrix).copy() for b in src.pose.bones})
    for o in new:bpy.data.objects.remove(o)
    return D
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

LR={b.name:((b.parent.matrix_local.inverted() if b.parent else Matrix())@b.matrix_local).copy() for b in rig.data.bones}
def pose(d):
    for pb in PB:
        if pb.name in d:
            par=pb.parent.name if pb.parent else None
            loc=(d[par].inverted()@d[pb.name]) if par in d else d[pb.name];m=LR[pb.name].inverted()@loc;pb.rotation_mode='QUATERNION';pb.rotation_quaternion=m.to_quaternion();pb.location=m.translation if pb.name=='Hips' else (0,0,0);pb.scale=(1,1,1)
    up()
S.render.engine='CYCLES';S.cycles.samples=8
S.world=bpy.data.worlds.new('w');S.world.use_nodes=True;bg=S.world.node_tree.nodes.get('Background') or S.world.node_tree.nodes.new('ShaderNodeBackground');bg.inputs[0].default_value=(.75,.85,1,1);bg.inputs[1].default_value=1.0
l=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN'));l.data.energy=2.5;l.rotation_euler=(.8,.3,-.4);S.collection.objects.link(l)
from PIL import Image
c=bpy.data.objects.new('c',bpy.data.cameras.new('c'));S.collection.objects.link(c);S.camera=c;c.data.type='ORTHO'
for o in bpy.data.objects:
    if o.name.endswith(('LOD1','LOD2')):o.hide_render=True
def shot(frm,to,scale,w,h,T):
    c.data.ortho_scale=scale;c.location=Vector(frm);c.rotation_euler=(Vector(to)-Vector(frm)).to_track_quat('-Z','Y').to_euler();S.render.resolution_x=w;S.render.resolution_y=h;S.render.filepath=T;bpy.ops.render.render(write_still=True);return Image.open(T).convert('RGB')

def curl(deg):
    """Bends the four fingers towards the palm. Gives back: along the fingers, towards the index finger, out of the palm."""
    s='Right';f=(pos(s+'MiddleProximal')-pos(s+'Hand')).normalized();a=pos(s+'IndexProximal')-pos(s+'LittleProximal');a=(a-f*a.dot(f)).normalized();p=-f.cross(a);ax=f.cross(p)
    turn=PB[s+'Hand'].matrix.to_quaternion()@REST[s+'Hand'].inverted()
    for n in('Index','Middle','Ring','Little'):
        t=0
        for part,k in zip(('Proximal','Intermediate','Distal'),deg):t+=k;setrot(s+n+part,Quaternion(ax,math.radians(t))@turn@REST[s+n+part])
    return f,a,p
def grip(wrist,elbow,fingers,index,deg):
    s='Right';ik('RightUpperArm','RightLowerArm','RightHand',u2b(wrist),u2b(elbow))
    d=pos(s+'MiddleProximal')-pos(s+'Hand');a=pos(s+'IndexProximal')-pos(s+'LittleProximal')
    setrot(s+'Hand',(basis(u2b(fingers),u2b(index))@basis(d,a).inverted()).to_quaternion()@PB[s+'Hand'].matrix.to_quaternion());return curl(deg)
def thing(boxes):
    parent=bpy.data.objects.new('thing',None);S.collection.objects.link(parent);parent.rotation_mode='QUATERNION'
    for at,size,colour in boxes:
        bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;m=bpy.data.materials.new('m');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*colour,1);o.data.materials.append(m)
        o.data.transform(Matrix.Diagonal((*size,1)));o.location=at;o.parent=parent
    return parent
def put(o,p,up_,face):
    face=(face-up_*face.dot(up_)).normalized();o.rotation_quaternion=Matrix((up_.cross(face),up_,face)).transposed().to_quaternion();o.location=p
DARK,GOLD,LEATHER=(.02,.02,.025),(.83,.6,.2),(.13,.06,.03)
phone=thing([((0,0,0),(.085,.18,.011),DARK),((0,0,.0055),(.077,.168,.0014),(.45,.75,1)),((-.021,.066,-.006),(.032,.034,.003),GOLD)])
keys=thing([((0,0,0),(.034,.062,.014),DARK),((0,.008,0),(.02,.02,.016),GOLD),((0,.055,0),(.009,.05,.003),(.75,.76,.78))])
case=thing([((0,-.2,0),(.11,.31,.44),LEATHER),((0,-.13,0),(.114,.008,.444),GOLD),((0,-.09,.16),(.116,.05,.035),GOLD),((0,-.09,-.16),(.116,.05,.035),GOLD),((0,0,0),(.02,.018,.13),LEATHER),((0,-.024,.06),(.02,.05,.014),GOLD),((0,-.024,-.06),(.02,.05,.014),GOLD)])
idle=loadclip('idle');picture=Image.new('RGB',(1720,1560))
for row,item in enumerate(('phone','keys','case')):
    for o in(phone,keys,case):o.location=(0,0,-50)
    pose(idle[0])
    if item=='phone':
        setrot('Neck',frame(8,5,0)@REST['Neck']);setrot('Head',frame(20,8,0)@REST['Head'])
        f,a,p=grip((.15,1.27,.36),(.55,-.8,-.25),(-.75,.25,.45),(.2,.85,.38),(12,52,38));up_=(a*.97+f*.2).normalized();put(phone,pos('RightHand')+f*.085+p*.036+up_*.035,up_,p)
    elif item=='keys':
        f,a,p=grip((.3,1.12,.27),(.5,-.6,-.6),(-.12,.25,1),(-.35,1,-.2),(55,70,40));put(keys,pos('RightHand')+f*.105+p*.045+a*.045,(f*.75+a*.65).normalized(),p)
    else:
        f,a,p=grip((.36,.9,.03),(.4,0,-1),(.03,-1,.06),(-.1,.06,1),(68,88,50));put(case,pos('RightHand')+f*.1+p*.035,Vector((0,0,1)),Vector((0,-1,0)))
    for i,(eye,at) in enumerate((((0,-5,1.2),(0,0,1.2)),((-3.4,-3.4,1.6),(0,0,1.2)),((-5,0,1.2),(0,0,1.2)))):picture.paste(shot(eye,at,1.7,400,520,'/tmp/_hand.png'),(i*400,row*520))
    h=pos('RightHand');picture.paste(shot(h+Vector((-1,-1.5,.5)),h+Vector((0,-.05,-.02)),.45,520,520,'/tmp/_hand.png'),(1200,row*520))
picture.save(sys.argv[1])
