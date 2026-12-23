"""30 Hz animation source. Run in Blender with -- followed by clip names."""
from pathlib import Path
from math import sin,cos,pi,radians
from mathutils import Vector,Matrix
import bpy,os,sys,shutil,csv,traceback,contextlib,io,re
root=Path(__file__).resolve().parents[3]
out=root/'Art/Animations'
out.mkdir(exist_ok=True)
review=out/'review'
review.mkdir(exist_ok=True)
sys.path.insert(0,str(root/'Tools'))
sys.dont_write_bytecode=True
import export_clip
tmp=Path(os.environ['TEMP'])
source=tmp/'sheru_motion_copy.blend'
shutil.copyfile(root/'Art/Rig/sheru_rigged.blend',source)
log=(tmp/'anim.log').open('w')
def note(*s): print(*s,file=log,flush=True)
def sm(t):
 t=max(0,min(1,t));return t*t*(3-2*t)
def arch(t,a,b,c):
 return sm((t-a)/(b-a))*sm((c-t)/(c-b))
def setkey(b,k,v):
 setattr(b,k,v);b.keyframe_insert(k,frame=f)
def turn(b,x=0,y=0,z=0):
 setkey(pose[b],'rotation_euler',tuple(map(radians,(x,y,z))))
def foot(side,dx=0,dy=0,dz=0,pitch=0,yaw=0):
 b=pose['CTRL_'+side+'Foot']
 m=b.bone.matrix_local.to_3x3()
 setkey(b,'location',m.inverted()@Vector((dx,dy,dz)))
 setkey(b,'rotation_euler',(m.inverted()@Matrix.Rotation(radians(yaw),3,'Z')@m@Matrix.Rotation(radians(pitch),3,'X')).to_euler())
def hand(side,curl):
 for digit in ['Index','Middle','Ring','Little']:
  turn(side+digit+'Proximal',curl);turn(side+digit+'Intermediate',curl*.94)
def reach(side,s,target):
 # Solve the shoulder and elbow rotations in armature space with an outward elbow pole.
 from mathutils import Euler
 upper,lower=pose[side+'UpperArm'],pose[side+'LowerArm']
 a=upper.head.copy();d=target-a;h=min(d.length,upper.length+lower.length-.002);d.normalize()
 pole=Vector((s*.61,.6,-1));pole=(pole-d*pole.dot(d)).normalized()
 v=(upper.length**2-lower.length**2+h*h)/(2*h)
 elbow=a+d*v+pole*max(0,upper.length**2-v*v)**.5
 for bone,end in ((upper,elbow),(lower,a+h*d)):
  m=bone.matrix.copy();delta=(bone.tail-bone.head).rotation_difference(end-bone.head)
  mat=delta.to_matrix().to_4x4()@m;mat.translation=m.translation
  bone.matrix=mat;bone.keyframe_insert('rotation_euler',frame=f)
  bpy.context.view_layer.update()

def clip(name,n,loop,spd,events):
 global pose,f
 bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
 scene=bpy.context.scene
 rig=next(o for o in scene.objects if o.type=='ARMATURE')
 pose=rig.pose.bones
 for b in pose:b.rotation_mode='XYZ'
 sides=(('Left',1),('Right',-1))
 for side,s in sides:
  pose[side+'LowerLeg'].constraints['Leg IK'].influence=1
  pose[side+'Foot'].constraints['Foot flat'].influence=1
 for f in range(n+1):
  t=f/n;p=t*2*pi
  breath=.5-.5*cos(p);look=0
  if name=='idle_look_around':look=44*arch(t,.04,.24,.53)-32*arch(t,.49,.69,.97)
  lean=-2*breath;twist=look*.24;sway=1.9*sin(p);rise=-.032+.011*breath;hx=.023*sin(p);hy=0
  nod=-3+breath*1.8;neck=look*.6;roll=-sway*.6
  lag=sin(p-.6);mane=lag*2;pend=2+lag*2
  arms={};feet={}
  for side,s in sides:
   arms[s]=[3+s*4*sin(p),0,s*(-14+breath*1.6),16+breath*3,21]
   feet[s]=[0,0,0,0,0]
  if name in ('walk','run','sprint'):
   a,duty,clear,tilt,amp={'walk':(19,.60,.093,3,.042),'run':(36,.40,.245,10,.08),'sprint':(52,.32,.335,17,.097)}[name]
   gait=cos(p-pi*duty)
   lean=tilt+1.5*cos(2*p-.4);twist=-(9+a*.12)*gait;sway=3*sin(p-.7)
   nod=-tilt*.5+1.5*cos(2*p-.9);neck=-twist*.45;hx=.037*sin(p);rise=-.091-amp*.5*cos(2*p-pi*.47)
   mane=-6+4*sin(2*p-1.2);pend=5+5*sin(2*p-1.6)
   for side,s in sides:
    q=(t+(0 if s==1 else .5))%1;L=spd*n/30*duty
    u=(q-duty)/(1-duty)
    if q<=duty:y=L*(q/duty-.5);z=angle=0
    else:
     y=L*(.5-sm(u))+spd*n/30*(1-duty)*u*(1-u)*(1-2*u)*.57
     z=clear*sin(pi*u)**2*(1.18-.42*u);angle=-min(42,clear*170)*sin(pi*u)**2*(1.55-1.65*u)
    feet[s]=[-s*.107,y-.07,z,angle,s*3]
    arms[s]=[-s*a*cos(p-.20)-(tilt*.45),s*9,s*(-15+3*cos(2*p)),(21 if name=='walk' else 78)-s*9*cos(p-.4),31 if name=='walk' else 54]
  if name.startswith('jump'):
   j=name.split('_')[1]
   if j=='start':k=arch(t,0,.54,1);lift=sm((t-.60)/.40);bend=lift
   elif j=='air':k=0;lift=1;bend=1+.48*sin(pi*t)**2
   else:k=arch(t,0,.35,1);lift=1-sm(t/.26);bend=lift
   rise=-.032-.23*k+.056*lift;lean=21*k+6*bend;nod=-lean*.58
   for side,s in sides:
    feet[s]=[-.04*s*lift,-.028*k-.12*s*bend,.02*lift+(.26 if s==1 else .13)*bend,-14*bend,0]
    arms[s]=[3-46*k+(54-23*s)*bend,0,s*(-14+30*bend),16+18*k+27*bend,36]
   pend=10*k+8*lift;mane=-10*k+6*lift
  if name.startswith('turn_'):
   d=1 if name=='turn_left' else -1
   pulse=arch(t,0,.43,1);twist=d*29*pulse;neck=d*34*arch(t,0,.29,.93);rise=-.033-.047*pulse
   for side,s in sides:
    v=arch(t,0,.21,.52) if s==d else arch(t,.44,.68,1)
    feet[s]=[0,.075*s*d*v,.091*v,0,d*22*v]
    arms[s][0]+=d*s*17*pulse
  if name in ('bike_ride','car_drive'):
   bike=name=='bike_ride'
   lean=(34 if bike else -5)+1.4*sin(p);twist=1.5*sin(p);sway=1.6*sin(p)
   rise=(-.087 if bike else -.59)+.004*sin(p*2)
   nod=-19 if bike else 4;neck=2.6*sin(p-.4)
   hx=.008*sin(p);pend=11+3*sin(p-.43) if bike else 1
   for side,s in sides:
    feet[s]=[s*(.045 if bike else -.118),-.075 if bike else -.747,.391 if bike else .13,0 if bike else 14,0]
    arms[s]=[15 if bike else 40,0,-6*s,33 if bike else 52,57]
  if name=='lion_roar':
   wind=arch(t,0,.21,.35);blast=arch(t,.24,.43,.94);shake=sin(12*p)*blast
   lean=19*wind-14*blast+1.5*shake;rise=-.035-.145*wind+.021*blast;hx=.008*shake
   nod=9*wind-16*blast;neck=4*shake;twist=2*shake
   pend=18*arch(t,.26,.49,.96);mane=-12*blast+4*shake
   for side,s in sides:arms[s]=[4+41*wind-19*blast,12*s*blast,s*(-14+30*blast+3*shake),16+39*wind+10*blast,20+41*wind-14*blast]
  if name=='punch_1':
   wind=arch(t,0,.24,.44);hit=arch(t,.22,.47,.78);guard=arch(t,0,.25,1)
   lean=2-8*wind+18*hit;rise=-.04-.086*wind-.06*hit
   twist=-18*wind+31*hit;hx=.05*hit-.03*wind
   neck=-twist*.61;nod=-lean*.4;pend=15*arch(t,.32,.54,.9)
   arms[-1]=[3-37*wind+75*hit,-12*hit,14-16*hit,16+57*wind-12*hit,22+43*arch(t,0,.42,1)]
   arms[1]=[3+24*guard,0,-14+9*guard,16+65*guard,22+33*guard]
  if name=='dance_1':
   groove=sin(p*2);beat=sin(p*4)
   lean=4+3*beat;twist=13*groove;hx=.099*groove;rise=-.098+.044*beat
   sway=8*groove;nod=-4+4*sin(p*4-.6);neck=-22*groove;pend=8+7*sin(p*4-1.4);mane=5*beat
   for side,s in sides:
    q=max(0,-s*groove)**2
    feet[s]=[s*.05*q,-.095*q,.157*q,-10*q,9*s*q]
    arms[s]=[20+32*s*groove,23*s,s*(25+29*s*cos(p*2)),52+25*beat,18]
  setkey(pose['Hips'],'location',(hx,rise,hy))
  turn('Hips',lean*.21,-twist*.22,sway*.4)
  turn('Spine',lean*.31,twist*.32,sway*.32);turn('Chest',lean*.36,twist*.53,sway*.28);turn('UpperChest',lean*.12,twist*.37)
  turn('Neck',nod*.4,neck*.37,roll*.3);turn('Head',nod*.6,neck*.63,roll*.7)
  turn('ManeBack1',mane,-twist*.08,lag*1.8);turn('ManeBack2',mane*.7,0,lag*1.4);turn('Pendant',pend,0,lag*3)
  for side,s in sides:
   x,y,z,el,curl=arms[s];turn(side+'Shoulder',x*.10,0,s*max(0,z*s)*.22)
   turn(side+'UpperArm',x,y,z);turn(side+'LowerArm',el);turn(side+'Hand',5);hand(side,curl)
   foot(side,*feet[s])
  if name in ('bike_ride','car_drive'):
   scene.frame_set(f);bpy.context.view_layer.update()
   for side,s in sides:
    reach(side,s,Vector((s*.291,-.568,.959)) if bike else Vector((s*.166,-.467,.694+.021*s*sin(p))))
  if name=='punch_1' and hit>.01:
   scene.frame_set(f);bpy.context.view_layer.update()
   wrist=pose['RightHand'].head.copy()
   reach('Right',-1,wrist.lerp(Vector((-.16,-.77,1.46)),min(1,hit*1.06)))
 if loop and name in ('bike_ride','car_drive'):
  scene.frame_set(0)
  first={b.name:b.rotation_euler.copy() for b in pose}
  scene.frame_set(n)
  for k,v in first.items():
   if k.endswith(('UpperArm','LowerArm')):setkey(pose[k],'rotation_euler',v)
 buf=io.StringIO()
 with contextlib.redirect_stdout(buf):
  frames=export_clip.save(rig,str(out/('sheru_'+name+'.fbx')),0,n,loop)
 stats=[v for v in buf.getvalue().splitlines() if v.startswith(('bake error','loop gap','lowest toe'))]
 note(name,*stats)
 assert float(next(v for v in stats if v.startswith('bake error')).split()[2])<.1
 render_strip(name,n,scene)
 return [name,n,round(n/30,4),'yes' if loop else 'no',spd,events,' | '.join(stats)]
def render_strip(name,n,scene):
 # Five evaluated full geometry poses in a single studio scene
 dg=bpy.context.evaluated_depsgraph_get()
 obs=[o for o in scene.objects if o.type=='MESH' and 'LOD0' in o.name]
 for o in scene.objects:o.hide_render=True
 for j,u in enumerate([.05,.23,.45,.67,.85]):
  scene.frame_set(round(n*u));dg.update()
  for o in obs:
   m=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
   new=bpy.data.objects.new('pose',m);scene.collection.objects.link(new)
   new.matrix_world=Matrix.Translation(((j-2)*1.62,0,0))@Matrix.Rotation((.45 if j%2==0 else 1.37),4,'Z')@o.matrix_world
 cam=bpy.data.objects.new('Preview',bpy.data.cameras.new('Preview'))
 scene.collection.objects.link(cam);scene.camera=cam;cam.location=(0,-10,1.1);cam.rotation_euler=(pi/2,0,0)
 cam.data.type='ORTHO';cam.data.ortho_scale=8.32
 scene.render.engine='CYCLES';scene.cycles.samples=2;scene.cycles.max_bounces=0;scene.cycles.use_denoising=True
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for device in prefs.devices:device.use=device.type=='OPTIX'
 if any(d.use for d in prefs.devices):scene.cycles.device='GPU'
 world=bpy.data.worlds.new('Studio');scene.world=world;world.use_nodes=True
 world.node_tree.nodes.get('Background').inputs[0].default_value=(.45,.51,.62,1)
 for pos,w in [((-3,-4,6),700),((2,2,4),460)]:
  l=bpy.data.lights.new('Silk','AREA');l.energy=w;l.size=5
  ob=bpy.data.objects.new('Light',l);scene.collection.objects.link(ob);ob.location=pos
  ob.rotation_euler=(Vector((0,0,1))-ob.location).to_track_quat('-Z','Y').to_euler()
 scene.render.resolution_x=1100;scene.render.resolution_y=330;scene.render.resolution_percentage=100
 scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=90
 scene.render.filepath=str(review/(name+'.jpg'))
 bpy.ops.render.render(write_still=True)
spec={'idle':(84,True,0,''),'idle_look_around':(148,True,0,''),'walk':(34,True,1.22,'L0 R17'),'run':(22,True,2.8,'L0 R11'),'sprint':(18,True,4.3,'L0 R9'),'jump_start':(17,False,0,'launch 14'),'jump_air':(16,True,0,''),'jump_land':(19,False,0,'land 5'),'turn_left':(24,False,0,'L12 R24'),'turn_right':(24,False,0,'R12 L24')}
spec.update(bike_ride=(60,True,0,'rider origin 0.15 m aft of vehicle centre'),car_drive=(72,True,0,'driver origin on steering axis at x=-0.412 y=0.06'),lion_roar=(60,False,0,'roar 22'),punch_1=(18,False,0,'hit 8'),dance_1=(60,True,0,'L0 R15 L30 R45'))
try:
 dest=out/'clips.csv';rows={}
 if dest.exists():
  for row in list(csv.reader(dest.open()))[1:]:rows[row[0]]=row
 for name in sys.argv[sys.argv.index('--')+1:]:
  note('processing',name)
  rows[name]=clip(name,*spec[name])
  with dest.open('w',newline='') as fp:
   w=csv.writer(fp);w.writerow(['clip','last_frame','seconds','loop','speed_mps','events','bake_check']);w.writerows(rows.values())
 note('DONE')
except BaseException:traceback.print_exc(file=log)
log.close()
