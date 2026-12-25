"""Python twin of the car door: how he opens it, gets in, and gets out. Same numbers as CarDoor.cs, HandHold.cs and DriverFit.cs.
Usage: python Tools/car_door_fit.py CAR_lod0.glb OUT_DIR [film]     Needs: pip install bpy numpy pillow
Prints how far his palm is from the handle, how far the door stays away from him, and how much room his head has.
Unity axes, in car metres: x right, y up, z forward."""
import bpy,sys,os,math,json,numpy as np
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));CAR=os.path.abspath(sys.argv[1]);OUT=os.path.abspath(sys.argv[2]);FILM=len(sys.argv)>3
NAME=os.path.basename(CAR).split('_lod')[0];os.makedirs(OUT,exist_ok=True)
src=open(ROOT+'/Tools/driver_fit.py').read();env={};exec(src[src.index('CARS={'):src.index('SC,SEAT')],env)
SC,SEAT,RECL,HIP,ANK,WC,AX,RAD=[Vector(v) if isinstance(v,tuple) else v for v in env['CARS'][NAME]]
DOORS={'car_white_gold':((.83,-.55,0),(-.006,-.027,-.975)),'car_roadster':((1,-.12,0),(.002,0,-1.065)),'car_black_blue':((.9,-.4,0),(-.11,.02,-1.048))}
if NAME in DOORS:DAX,HAN=map(Vector,DOORS[NAME])
else:
    j=json.load(open(CAR.split('_lod')[0]+'.json'));DAX,HAN=Vector(j['door_axis']),Vector(j['door_handle'])
DAX.normalize();UP=abs(DAX.y)<.7;ANGLE=70 if UP else 60
C=Matrix(((-1,0,0),(0,0,-1),(0,1,0)));u2b=lambda v:C@Vector(v);b2u=lambda v:C.inverted()@Vector(v)
bpy.ops.wm.open_mainfile(filepath=ROOT+'/Art/Rig/sheru_rigged.blend')
S=bpy.context.scene;rig=bpy.data.objects['sheru_rig'];PB=rig.pose.bones
for pb in PB:
    for c in list(pb.constraints):pb.constraints.remove(c)
LR={b.name:((b.parent.matrix_local.inverted() if b.parent else Matrix())@b.matrix_local).copy() for b in rig.data.bones}
REST={b.name:b.matrix_local.to_quaternion() for b in rig.data.bones}
def clip(c):
    oo=set(bpy.data.objects);bpy.ops.import_scene.fbx(filepath=ROOT+f'/Art/Animations/sheru_{c}.fbx',anim_offset=0);new=[o for o in bpy.data.objects if o not in oo];a=next(o for o in new if o.type=='ARMATURE');S.frame_set(0)
    d={b.name:(a.matrix_world@b.matrix).copy() for b in a.pose.bones}
    for o in new:bpy.data.objects.remove(o)
    return d
IDLE,DRIVE=clip('idle'),clip('car_drive')
FING=[n for n in PB.keys() if any(k in n for k in('Thumb','Index','Middle','Ring','Little'))]
def up():bpy.context.view_layer.update()
def pose(d,only=None):
    for pb in PB:
        if pb.name in d and (only is None or pb.name in only):
            par=pb.parent.name if pb.parent else None;loc=(d[par].inverted()@d[pb.name]) if par in d else d[pb.name];m=LR[pb.name].inverted()@loc
            pb.rotation_mode='QUATERNION';pb.rotation_quaternion=m.to_quaternion();pb.location=m.translation if pb.name=='Hips' else (0,0,0);pb.scale=(1,1,1)
    up()
# his place: metres in the car, a turn to the right in degrees, and his size
def place(p,yaw,size):
    rig.matrix_world=Matrix.Translation(u2b(p))@Matrix.Rotation(math.radians(-yaw),4,'Z')@Matrix.Scale(size,4);up()
W=lambda n:b2u(rig.matrix_world@PB[n].head)
L=lambda p:rig.matrix_world.inverted()@u2b(p)                       # car metres to his own space
D=lambda v:(rig.matrix_world.to_quaternion().inverted()@u2b(v)).normalized()
def pos(n):return PB[n].head.copy()
def setrot(n,q):
    m=q.to_matrix().to_4x4();m.translation=PB[n].head;PB[n].matrix=m;up()
def turned(px=0,py=0,pz=0,yaw=0):
    """Forward, right, onto his left side. The yaw is his body's in the car."""
    q=(Matrix.Rotation(math.radians(-yaw),3,'Z')@Matrix.Rotation(math.radians(-py),3,'Z')@Matrix.Rotation(math.radians(px),3,'X')@Matrix.Rotation(math.radians(pz),3,'Y')).to_quaternion()
    return rig.matrix_world.to_quaternion().inverted()@q
def ik(a,b,c,t,pole):
    t=L(t);pole=D(pole);A,B,E=pos(a),pos(b),pos(c);la=(B-A).length;lb=(E-B).length;v=t-A;d=min(max(v.length,abs(la-lb)+.001),(la+lb)*.998);u=v.normalized();p=(pole-u*pole.dot(u)).normalized();ca=max(-1,min(1,(la*la+d*d-lb*lb)/(2*la*d)));M=A+u*(la*ca)+p*(la*math.sqrt(1-ca*ca))
    setrot(a,(B-A).rotation_difference(M-A)@PB[a].matrix.to_quaternion());B,E=pos(b),pos(c);setrot(b,(E-B).rotation_difference((A+u*d)-B)@PB[b].matrix.to_quaternion());return (W(c)-b2u(rig.matrix_world@t)).length
def basis(f,s):
    f=f.normalized();s=(s-f*s.dot(f)).normalized();n=f.cross(s);return Matrix((f,s,n)).transposed()
def hand(s,f,a):
    d=pos(s+'MiddleProximal')-pos(s+'Hand');ac=pos(s+'IndexProximal')-pos(s+'LittleProximal');setrot(s+'Hand',(basis(D(f),D(a))@basis(d,ac).inverted()).to_quaternion()@PB[s+'Hand'].matrix.to_quaternion())
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(max(0,min(1,(x-a)/(b-a))))
V=Vector
bpy.ops.import_scene.gltf(filepath=CAR);PARTS={o.name.split('_LOD')[0]:o for o in bpy.context.selected_objects if o.type=='MESH'}
up();HINGE=b2u(PARTS['Door_right'].matrix_world.translation);DREST=PARTS['Door_right'].matrix_world.copy()
def door(k):
    q=Quaternion(u2b(DAX),math.radians(-ANGLE*k));R=q.to_matrix().to_4x4();h=u2b(HINGE);PARTS['Door_right'].matrix_world=Matrix.Translation(h)@R@Matrix.Translation(-h)@DREST;up()
    return HINGE+b2u(R.to_3x3()@u2b(HAN)),b2u(R.to_3x3()@u2b((-1,0,0)))      # the handle, and the way into the door
def tree(names):
    vs=[];ps=[]
    for n in names:
        o=PARTS[n];b=len(vs);vs+=[b2u(o.matrix_world@v.co) for v in o.data.vertices];ps+=[[b+i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(vs,ps)
ARM=lambda s:(W(s+'LowerArm')-W(s+'UpperArm')).length+(W(s+'Hand')-W(s+'LowerArm')).length
def bow(k):
    """He bends his knees and his back, both feet stay where they are. The same as HandHold.Bow."""
    feet={s:(W(s+'Foot'),PB[s+'Foot'].matrix.to_quaternion().copy()) for s in('Left','Right')};fw=b2u(rig.matrix_world.to_quaternion()@Vector((0,-1,0)))
    m=PB['Hips'].matrix.copy();m.translation=L(W('Hips')-Vector((0,BEND*k,0))-fw*(.12*k));PB['Hips'].matrix=m;up()
    ax=Vector((1,0,0))
    for n,a in(('Spine',.45),('Chest',.35),('UpperChest',.2)):setrot(n,Quaternion(ax,math.radians(BOW*a*k))@PB[n].matrix.to_quaternion())
    setrot('Head',Quaternion(ax,math.radians(-BOW*.45*k))@PB['Head'].matrix.to_quaternion())
    for s,x in(('Left',-1),('Right',1)):
        ik(s+'UpperLeg',s+'LowerLeg',s+'Foot',feet[s][0],fw+V((0,0,0)));setrot(s+'Foot',feet[s][1])
MOVE=(.02,.35) if UP else (.12,.5);HOLD=.34 if UP else .24;BEND=.42;BOW=60
STEP=HINGE+HAN;STEP=V((STEP.x+.42,0,STEP.z-(.24 if UP else .36)));BACK=STEP+(V((.06,0,-.08)) if UP else V((.17,0,-.27)))
YAW=-42
def stand(at,yaw,k,w=1,grip=True):
    """Outside: k is how far the door is open, w how much his hand holds the handle."""
    place(at,yaw,1);pose(IDLE);h,way=door(k)
    if w<=0:return None
    wrist=h-way*.1;n=0
    for i in range(1,11):
        if (W('RightUpperArm')-wrist).length<=ARM('Right')*.94:break
        pose(IDLE);bow(i/10);n=i
    f=rig.matrix_world.to_quaternion();miss=ik('RightUpperArm','RightLowerArm','RightHand',wrist,b2u(f@Vector((-.5,.3,-.8))))
    hand('Right',way*.85+way.cross(V((0,1,0)))*.4,V((0,1,0)));return miss,n/10
def ride(u,size0=1):
    """Between standing beside the car (0) and sitting (1). The same as DriverFit.Enter."""
    size=size0+(SC-size0)*sm(.15,.85,u);yaw=YAW*(1-sm(0,.3,u))
    root=BACK.lerp(SEAT,sm(.25,.95,u));place(root,yaw,size);pose(IDLE if u<.5 else DRIVE);door(1)
    if u<=0:return {}
    first={n:PB[n].matrix_basis.copy() for n in PB.keys()};w=sm(0,.22,u)
    s0=V((BACK.x,W('Hips').y,BACK.z));side=HIP+V((GO[0],GO[1],GO[2]));low=HIP+V((.17,.09,.0))
    pts=[(0,s0),(.42,side),(.70,low),(.88,V(HIP)),(1,V(HIP))]
    for (a,p),(b,q) in zip(pts,pts[1:]):
        if a<=u<=b:i=pts.index((a,p));break
    def tang(i):
        if i==0 or i>=3:return V((0,0,0))
        return (pts[i+1][1]-pts[i-1][1])/(pts[i+1][0]-pts[i-1][0])
    a,p=pts[i];b,q=pts[i+1];h=b-a;t=(u-a)/h;t2,t3=t*t,t*t*t
    hip=p*(2*t3-3*t2+1)+tang(i)*h*(t3-2*t2+t)+q*(-2*t3+3*t2)+tang(i+1)*h*(t3-t2)
    lean=LEAN*sm(.08,.4,u)*(1-sm(.62,.95,u));tip=TIP*sm(.12,.42,u)*(1-sm(.6,.9,u));sit=sm(.6,1,u);r=-RECL*sit
    m=turned(r*.9+lean*.35,0,tip*.3,yaw).to_matrix().to_4x4()@REST['Hips'].to_matrix().to_4x4();m.translation=L(hip);PB['Hips'].matrix=m;up()
    for n,k,g in(('Spine',.9,.55),('Chest',.75,.8),('UpperChest',.55,1)):setrot(n,turned(r*k+lean*g,0,tip*g,yaw)@REST[n])
    setrot('Neck',turned(r*.2+4*sit+lean*.9,0,tip*.9,yaw)@REST['Neck']);setrot('Head',turned(6*sit+lean*.55,0,tip*.6,yaw)@REST['Head'])
    miss={}
    ankle=lambda x:V((HIP.x+x*ANK.x,ANK.y,ANK.z))
    out0={'Left':b2u(rig.matrix_world@Vector((0,0,0))),}
    lift=max(SILL+.12,ANK.y)
    gl,gr=GROUND['Left'],GROUND['Right'];near=V((SX+.17,gr.y,HIP.z+(0 if UP else .1)))
    k=sm(.12,.5,u);fl=gl.lerp(ankle(-1),k);fl.y=(gl.y+(ankle(-1).y-gl.y)*k)+(lift-min(gl.y,ANK.y))*math.sin(math.pi*k)*.75
    k1=sm(.08,.32,u);k=sm(OFF,OFF+.33,u);fr=gr.lerp(near,k1);fr.y+=.07*math.sin(math.pi*k1);fr=fr.lerp(ankle(1),k);fr.y+=(lift-gr.y)*math.sin(math.pi*k)*.75
    AXN=AX.normalized();ux=V((1,0,0));uy=(V((0,1,0))-AXN*AXN.y).normalized()
    for s,x in(('Left',-1),('Right',1)):
        for n in('Shoulder','UpperArm','LowerArm','Hand'):setrot(s+n,turned(r*.5+lean,0,tip,yaw)@REST[s+n])
        rad=ux*(x*.978)+uy*.208;al=uy*.978-ux*(x*.208);g=WC+rad*(RAD+.03)+AXN*.035-al*.03
        hang=W(s+'UpperArm')+V((x*.1,-.42*size,.16));hold=V((SX-.12,TOP+.02,HIP.z+.2))
        if s=='Left':k=sm(.3,.62,u);tgt=hang.lerp(g,k);kk=k
        else:tgt=hang.lerp(hold,sm(.08,.3,u));k=sm(.66,.95,u);tgt=tgt.lerp(g,k);kk=k
        miss[s+'Hand']=ik(s+'UpperArm',s+'LowerArm',s+'Hand',tgt,V((x*.62,-.75,-.1-.4*(1-kk))))
        fw=(al*.4-AXN*.9-rad*.12);ac=al-AXN*.1
        if s=='Right':fw=V((-.8,-.2,.3)).lerp(fw,kk);ac=V((.3,0,1)).lerp(ac,kk)
        else:fw=V((0,-.8,.5)).lerp(fw,kk);ac=V((.4,.3,.8)).lerp(ac,kk)
        hand(s,fw,ac)
        ft=fl if s=='Left' else fr;kf=sm(.25,.5,u) if s=='Left' else sm(OFF,OFF+.33,u)
        for n in('UpperLeg','LowerLeg','Foot'):setrot(s+n,turned(-60*kf if n=='UpperLeg' else 0,0,0,yaw)@REST[s+n])
        pole=V((x*.12,.1,1)).lerp(V((x*.25,1,.2)),kf)
        miss[s+'Foot']=ik(s+'UpperLeg',s+'LowerLeg',s+'Foot',ft,pole)
        for n in('Foot','Toes'):setrot(s+n,turned(-38*kf,x*6,0,yaw)@REST[s+n])
    if w<1:
        for n in PB.keys():
            if n in FING:continue
            l0,q0,_=first[n].decompose();l1,q1,_=PB[n].matrix_basis.decompose();PB[n].rotation_mode='QUATERNION';PB[n].rotation_quaternion=q0.slerp(q1,w)
            if n=='Hips':PB[n].location=l0.lerp(l1,w)
        up()
    return miss
def pull(k):
    """He sits and his right hand is on the inner side of the door. The same as DriverFit.Pose with doorPull 1."""
    ride(1);door(k);R=Quaternion(u2b(DAX),math.radians(-ANGLE*k));f=max(.35,min(1,(HINGE.z-HIP.z-.2)/-HAN.z));at=HINGE+b2u(R@u2b(HAN*f+V((-.12,.0,0))))
    for i in range(11):
        q=i/10
        for n,b,g in(('Spine',.9,.6),('Chest',.75,.85),('UpperChest',.55,1)):setrot(n,turned(-RECL*b+26*q*g,30*q*g,-34*q*g)@REST[n])
        for n in('Shoulder','UpperArm','LowerArm','Hand'):setrot('Right'+n,turned(-RECL*.5+26*q,30*q,-34*q)@REST['Right'+n])
        if (W('RightUpperArm')-at).length<=ARM('Right')*.96:break
    return ik('RightUpperArm','RightLowerArm','RightHand',at,V((.62,-.75,-.1))),q
# sizes of the opening
B=tree(['Body']);sill=[];
dv=[b2u(DREST@v.co) for v in PARTS['Door_right'].data.vertices];SILL=min(v.y for v in dv);SX=np.percentile([v.x for v in dv if v.y<SILL+.25],90)
TOP=max(v.y for v in dv)+.03
GO=(max(.50,SX+.08-HIP.x),max(.26,.5-HIP.y) if HIP.y<.6 else .04,-.30 if UP else -.16);LEAN=18 if UP else 30 if TOP<1.7 else 22;TIP=40 if TOP<1.7 else 24;OFF=.62 if HIP.y<.8 else .42
place(BACK,YAW,1);pose(IDLE);GROUND={s:W(s+'Foot') for s in('Left','Right')}
def skin(names=('Body',)):
    deps=bpy.context.evaluated_depsgraph_get();o=next(o for o in bpy.data.objects if o.type=='MESH' and o.find_armature() is rig and not o.name.endswith(('LOD1','LOD2')) and len(o.data.vertices)>5000);e=o.evaluated_get(deps);m=e.to_mesh();a=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',a);a=a.reshape(-1,3);M=np.array(e.matrix_world);a=a@M[:3,:3].T+M[:3,3];e.to_mesh_clear();return a@np.array(C)      # C is its own transpose's inverse
def through(points,names):
    """How deep his skin goes into these parts, roughly: rays from his chest to every tenth point."""
    t=tree(names);c=W('Chest');bad=0;n=0
    for p in points[::12]:
        v=V(p)-c;h=t.ray_cast(c,v.normalized(),v.length)
        n+=1;bad+=h[0] is not None and (V(p)-h[0]).length>.03
    return bad/n
if __name__=='__main__':
    print('==',NAME,'up' if UP else 'out','sill',round(SILL,2),'x',round(float(SX),2),'roof',round(TOP,2),'handle',[round(v,2) for v in HINGE+HAN])
    DT=PARTS['Door_right'];
    for a in(0,.5,.8,1):door(a);print('  door through body at',a,len(tree(['Door_right']).overlap(B)))
    door(0);worst=0
    for i in range(7):
        k=HOLD*i/6;at=STEP.lerp(BACK,sm(*MOVE,k));r=stand(at,YAW,k);worst=max(worst,r[0]);b=r[1] if i==0 else b
    print('  hand to handle, worst mm',round(worst*1000),'bow',b)
    free=9
    for i in range(0,13):
        k=i/12;at=STEP.lerp(BACK,sm(*MOVE,k));stand(at,YAW,k,1 if k<HOLD else 0);p=skin();t=tree(['Door_right'])
        for q in p[::25]:
            n=t.find_nearest(V(q))
            if (V(q)-W('RightHand')).length>.32 and n[3]<free:free=n[3];wh=(round(k,2),[round(float(c),2) for c in q])
    print('  door to body, least mm',round(free*1000),wh)
    print('  idle hips',round(W('Hips').y,3),'feet from his middle',[[round(c,3) for c in b2u(rig.matrix_world.to_quaternion().inverted()@u2b(v-BACK))] for v in GROUND.values()]) if NAME=='car_white_gold' else 0
    print('  from inside, mm and lean',[(k,round(m*1000),q) for k in(1,.8,.6,.4,.2,0) for m,q in[pull(k)]])
    for u in(.1,.2,.3,.42,.55,.7,.85,1):
        m=ride(u);p=skin();print('  u',u,{a:round(b*1000) for a,b in m.items() if b>.01},'head',[round(c,2) for c in W('Head')],'through body %.1f%%'%(100*through(p,['Body'])),'door %.1f%%'%(100*through(p,['Door_right'])))
if __name__=='__main__' and FILM:
    from PIL import Image
    S.render.engine='CYCLES';S.cycles.samples=6;S.view_settings.view_transform='Standard'
    w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.85,1,1)
    l=bpy.data.objects.new('l',bpy.data.lights.new('l','SUN'));l.data.energy=2;l.rotation_euler=(.6,-.5,.3);S.collection.objects.link(l)
    c=bpy.data.objects.new('c',bpy.data.cameras.new('c'));S.collection.objects.link(c);S.camera=c;c.data.lens=38
    for o in bpy.data.objects:
        if o.name.endswith(('LOD1','LOD2')):o.hide_render=True
    def shot(f,t,file,sz=(400,360)):
        f,t=u2b(f),u2b(t);c.location=f;c.rotation_euler=(t-f).to_track_quat('-Z','Y').to_euler();S.render.resolution_x,S.render.resolution_y=sz;S.render.filepath=file;bpy.ops.render.render(write_still=True);return Image.open(file).convert('RGB')
    do=[lambda:stand(STEP,YAW,0),lambda:stand(STEP,YAW,.12),lambda:stand(STEP.lerp(BACK,sm(*MOVE,HOLD-.01)),YAW,HOLD-.01)]+[lambda u=u:ride(u) for u in(.12,.25,.38,.5,.62,.75,.87,1)]
    n=len(do);A=Image.new('RGB',(400*6,720*((n+5)//6)))
    for i,f in enumerate(do):
        f();im=[shot((3.9,1.7,-2.2),(.8,.75,.1),OUT+'/_'+NAME+'.png'),shot((3.2,1.6,3.0),(.75,.75,.1),OUT+'/_'+NAME+'.png')]
        for q in(0,1):A.paste(im[q],(400*(i%6),720*(i//6)+360*q))
    A.save(f'{OUT}/{NAME}.jpg',quality=88)
