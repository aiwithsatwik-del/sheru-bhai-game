"""G34b. Fit both feet and pelvis over a periodic spline. Inputs are authored at 30 Hz.
Use bone lengths from the shared rig. Hold heel / ball anchors in travelling space.
"""
import numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import CubicSpline

# Flexion in degrees, boot pitch in degrees, hip height in metres, ankle sweep in metres.
poses={
 'walk':(
 [16,18,21,24,26,26,25,23,21,19,17,16,17,19,23,28,34,40,46,52,58,63,67,69,68,65,60,52,43,33,24,18],
 [-19,-14,-7,-2,0,0,0,0,0,0,0,0,1,4,9,17,26,36,44,50,53,53,48,40,29,16,4,-7,-15,-20,-23,-22],
 [.957,.954,.953,.958,.964,.972,.98,.987,.99,.989,.985,.979,.973,.969,.964,.96],
 [-.301,-.265,-.225,-.19,-.14,-.09,-.04,.01,.06,.11,.16,.21,.26,.3,.34,.36,.38,.4,.41,.41,.39,.36,.31,.24,.16,.07,-.02,-.11,-.19,-.25,-.3,-.32],18),
 'run':(
 [26,33,40,43,39,31,25,24,31,48,68,88,102,108,104,92,74,54,36,26],
 [-6,-1,0,0,2,16,40,59,73,81,85,82,74,62,47,30,14,1,-7,-10],
 [.936,.918,.908,.909,.922,.945,.969,.982,.979,.96],
 [-.339,-.185,-.022,.141,.298,.42,.49,.53,.51,.45,.35,.24,.11,-.02,-.15,-.27,-.38,-.45,-.47,-.43],6),
 'sprint':(
 [29,38,44,40,31,25,38,64,92,116,126,121,101,76,50,32],
 [3,0,0,13,43,68,84,95,99,92,76,52,28,9,-2,-3],
 [.937,.915,.908,.925,.953,.988,.997,.976],
 [-.372,-.12,.13,.355,.483,.55,.53,.43,.3,.14,-.025,-.185,-.35,-.46,-.51,-.482],4)}
def d(x):return np.roll(x,-1,axis=-1)-x
def dd(x):return d(d(x))
def build(r,kind):
 bend,pitches,rise,sweep,last=poses[kind]
 n=len(bend); half=n//2;g=['walk','run','sprint'].index(kind)
 travel=r.spec[kind][2]/30
 frames=np.arange(n);stance=frames<=last
 offsets=np.array([frames,(frames+half)%n])
 sides=np.array([[1],[-1]])
 x=np.array([.11,.070,.070])[g]*sides
 base=np.tile(rise,2)+.0015*np.sin(2*np.pi*frames/n+.23)
 P=[];lengths=[];tips=[]
 for name,s in r.sides:
  leg=[]
  for f in frames:
   body=r.upper(kind,(f+(0 if s>0 else half))%n/n)[0]
   t=r.rest[r.idx[name+'UpperLeg'],:3,3]-r.rest[r.idx['Hips'],:3,3]
   leg.append(np.r_[body[:2],0.]+r.Z(body[4])@r.Y(body[3])@r.X(.24*body[5])@t)
  P.append(leg)
  lengths.append([r.data[name+b][2] for b in ['UpperLeg','LowerLeg']])
  tips.append(r.rest[r.idx[name+'Toes'],:3,3]-r.rest[r.idx[name+'Foot'],:3,3])
 P=np.array(P);a,b=np.array(lengths).T[:,:,None]
 dx,dy,dz=np.array(tips).T[:,:,None]
 intended=bend+sides*np.sin(2*np.pi*frames/n)*[.56,1.05,1.6][g]
 reach=np.sqrt(a*a+b*b+2*a*b*np.cos(np.radians(intended)))
 # Supination ends as the foot rolls onto the ball. Use measured boot skin to refine the support plane.
 corr=np.zeros((2,n))
 def targets(v,inspect=False):
  H=v[...,:n]; anchor=v[...,n:n+2,None]
  y,z,p=np.moveaxis(v[...,n+2:].reshape(*v.shape[:-1],3,2,n),-3,0)
  c=np.cos(p);s=np.sin(p)
  heel=p<0
  u=dy*c-dz*s;w=dz*c+dy*s
  ty=y+u;tz=z+w
  ht=H[...,offsets]+P[:,:,2]
  leg=np.sqrt((ht-z)**2+(x-P[:,:,0])**2+(y-P[:,:,1])**2)
  if inspect:return H,y,z,p,leg,ty,tz
  y0=anchor+travel*frames
  support=y0+np.where(heel,.056*(1-c)-.103*s,dy-u)
  heelheight=.104*c-.047*s
  floor=np.where(heel,heelheight,.030-w)+corr
  air=np.maximum(0,np.minimum(frames-last,n-frames))
  cleared=np.maximum(0,np.sin(air*np.pi/(n-last)))
  gap=cleared**1.2*[.059,.24,.312][g]
  # Surface contact, flexion and smooth swing arcs share one solve across the wrap point.
  angles=np.degrees(np.arccos(np.clip((leg*leg-a*a-b*b)/(2*a*b),-.99999,.99999)))
  tipangle=p*np.array([r.ramp(i,last,last+[6,6,3][g]) for i in frames])
  boot=tz-.031-.10*np.sin(np.maximum(tipangle,0))
  values=[(angles-intended)/[1.3,1.4,1.9][g],dd(angles)/[4,8,12][g],
          np.maximum(np.abs(dd(angles))-[6,13,19][g],0)/1.1,
          (p[...,0]-np.radians([-16,-8,3][g]))/(.008 if g==1 else .012 if g==0 else .035),
          np.minimum(boot[...,(last+2):(last+6)]-[.026,.078,.095][g],0)/.003,
          np.minimum(z[...,n*2//3]-[.239,.405,.526][g],0)/.004,(H-base)/[.012,.004,.004][g],
          (H[...,half-2::half]-[.967,1.016,1.023][g])/[.014,.001,.001][g],
          (H[...,2::half]-[.953,.94,.938][g])/[.009,.002,.002][g],
          (p[...,last]-np.radians([44,54,58][g]))/.017,
          np.minimum(z[...,-1]-[.148,.162,.188][g],0)/.001,
          np.minimum(z[...,last+2]-[.244,.29,.319][g],0)/.002,
          np.minimum(z[...,n-2]-[.145,.202,.232][g],0)/.004,dd(H)/[.004,.012,.018][g],d(dd(H))/.006,
          np.minimum(H-[.936,.902,.905][g],0)/.0005,
          (leg-reach)/[.0015,.0035,.004][g],
          np.maximum(leg-(a+b)*[.992,.979,.979][g],0)/.00025,
          (p-np.radians(pitches))/.089,dd(p)/[.064,.139,.174][g],
          d(dd(p))/.111,(y-sweep)/[.045,.063,.066][g],
          dd(y)/[.021,.055,.075][g],dd(z)/[.014,.032,.048][g],
          d(dd(y))/.016,d(dd(z))/.017,
          (y-support)[...,stance]/.0005,(z-floor)[...,stance]/.00055,
          (z-floor-gap)[...,~stance]/[.042,.07,.09][g],
          np.minimum(z-floor-np.minimum(gap,.026),0)[...,~stance]/.001,
          np.minimum(tz-.055,0)[...,~stance]/.002,
          np.minimum(z-.131,0)[...,~stance]/.002,
          (p[...,1:3]+.112 if g==2 else p[...,1:4]+.029 if g else p[...,3:12])/(.005 if g else .013),
          np.maximum(np.hypot(dd(ty),dd(tz))[...,last:-2]-[.029,.054,.081][g],0)/.0018]
  return np.concatenate([i.reshape(*v.shape[:-1],-1) for i in values],axis=-1)
 v=np.r_[base,[sweep[0]]*2,np.tile(sweep,2),np.tile(.11+.17*np.maximum(0,np.sin((frames-last)*np.pi/(n-last))),2),np.tile(np.radians(pitches),2)]
 def jac(v):
  return ((targets(v+np.eye(len(v))*1.e-7)-targets(v))/1.e-7).T
 for iteration in range(3):
  res=least_squares(targets,v,jac=jac,max_nfev=25,ftol=1e-6)
  v=res.x;H,y,z,p,leg,ty,tz=targets(v,True)
  # Subtract the rotating heel or toe lever. At 30 Hz each support anchor
  # travels exactly speed / 30 per sample, including the heel-to-ball transfer.
  yaw=np.radians(np.array([[4.3,-.92],[1.2,2.1],[.5,2.7]])[g,:,None])
  lever=np.where(p<0,.056*(1-np.cos(p))-.103*np.sin(p),dy*(1-np.cos(p))+dz*np.sin(p))
  planted=v[n:n+2,None]+travel*frames+np.cos(yaw)*lever
  y[:,stance]=planted[:,stance]
  feet=np.zeros((2,n,6));feet[:,:,0]=x;feet[:,:,1]=y;feet[:,:,2]=z;feet[:,:,3]=np.degrees(p)
  feet[:,:,4]=np.degrees(yaw)
  feet[:,:,0]-=np.sin(yaw)*lever
  feet[:,:,5]=-np.maximum(0,feet[:,:,3])*(1-np.array([r.ramp(i,last,last+[6,6,3][g]) for i in frames]))
  for i,(side,sign) in enumerate(r.sides):
   for f in range(last+1):
    h=offsets[i,f];body=r.upper(kind,h/n)[0];body[2]=H[h]
    r.world=r.rest.copy();r.core(body[:3],*body[3:])
    j=feet[i,f]
    r.solve(side+'UpperLeg',side+'LowerLeg',side+'Foot',j[:3],np.array([0.,-1.,0.]))
    r.bone(side+'Foot',delta=r.X(j[3]));r.bone(side+'Toes',delta=r.X(j[3]+j[5]))
    corr[i,f]+=np.clip(.0006-r.lowest(side),-.01,.01)
 track=np.column_stack((H,feet[0],feet[1,(frames+half)%n]))
 return CubicSpline(np.arange(n+1)/n,np.vstack([track,track[0]]),bc_type='periodic')

# Feet are constrained in travelling space during each support window. Free swings
# use boot arcs and the adjacent stride's velocity on either side of the cut.
def transfer(r,a,b,name):
 n=r.spec[name][0];f=np.arange(n+1);t=f/n
 w=t*t*(3-2*t)
 def pose(k,u):return r.idle() if k=='idle' else r.motion(k,u)
 A=pose(a,0);B=pose(b,0)
 sa,sb=[r.spec[k][2] if k!='idle' else 0 for k in [a,b]]
 dist=n/30*(sa*t+(sb-sa)*(t**3-.5*t**4))
 start=a=='idle';stop=b=='idle';fast='run' in name
 # Windows include the contact frame. Both axes switch together on a step.
 windows={
 'walk_start':[[[0,12],[24,24]],[[0,2],[10,24]]],
 'walk_stop':[[[0,13],[22,24]],[[0,2],[12,24]]],
 'run_start':[[[0,6],[16,16]],[[0,1],[6,12]]],
 'run_stop':[[[0,6],[15,16]],[[8,16]]],
 'walk_to_run':[[[0,13],[24,24]],[[0,2],[13,20]]],
 'run_to_walk':[[[0,6],[24,24]],[[12,24]]]}[name]
 body=[];arms=[];guess=[]
 for j,u in enumerate(t):
  # Follow the arms through the passing pose even while slowing into idle.
  phase=(u+(.028 if stop else -.028)*np.sin(np.pi*u))%1
  m=pose(a,phase);q=pose(b,phase)
  amt=w[j]
  if start:amt=r.ramp(u,0,.81)
  if stop:amt=r.ramp(u,.19,1)
  body.append(r.mix(m[0],q[0],amt))
  arms.append({s:r.mix(m[2][s],q[2][s],amt) for k,s in r.sides})
  guess.append([r.mix(m[1][s],q[1][s],amt) for k,s in r.sides])
 body=np.array(body);guess=np.array(guess).transpose(1,0,2)
 body[:,5]+=(6 if sb>sa else -5)*np.sin(np.pi*t)**2
 if start or stop:body[:,0]=.008*(1-w if start else w)
 body[:,2]-=(.016 if fast else .009)*np.sin(2*np.pi*t)**2
 contact=np.zeros((2,n+1),bool);support=np.zeros_like(contact,float)
 x=guess[:,:,0].copy();pitch=guess[:,:,3].copy();clear=np.zeros_like(support)
 roll=np.zeros_like(support);P=[];lengths=[];tips=[]
 def pivot(p,dy,dz):
  c=np.cos(p);s=np.sin(p)
  return np.where(p<0,.056*(1-c)-.103*s,dy*(1-c)+dz*s)
 for k,(side,sign) in enumerate(r.sides):
  off=r.rest[r.idx[side+'UpperLeg'],:3,3]-r.rest[r.idx['Hips'],:3,3]
  P.append([np.r_[v[:2],0.]+r.Z(v[4])@r.Y(v[3])@r.X(v[5]*.24)@off for v in body])
  lengths.append([r.data[side+i][2] for i in ['UpperLeg','LowerLeg']])
  tip=r.rest[r.idx[side+'Toes'],:3,3]-r.rest[r.idx[side+'Foot'],:3,3];tips.append(tip)
  previous=0;prevX=x[k,0]
  for lo,hi in windows[k]:
   j=0 if lo==0 else n if hi==n else None
   if j is None:
    anchor=-dist[lo]-(.299 if start else .355)
    lateral=sign*(.070 if start else .09)
   else:
    anchor=guess[k,j,1]-dist[j]-np.cos(np.radians(guess[k,j,4]))*pivot(np.radians(pitch[k,j]),*tip[1:])
    lateral=x[k,j]
   contact[k,lo:hi+1]=True;support[k,lo:hi+1]=anchor+dist[lo:hi+1]
   x[k,lo:hi+1]=lateral;roll[k,lo:hi+1]=1.
   if lo>previous:
    for i in range(previous+1,lo):
     u=(i-previous)/(lo-previous)
     x[k,i]=r.mix(prevX,lateral,r.ease(u))
     roll[k,i]=(1-r.ramp(u,0,.54)) if previous or a=='walk' else 0
     clear[k,i]=(.027 if fast else .014)*min(2,i-previous,lo-i)
   if hi<n:
    for i in range(max(lo+1,hi-4),hi+1):
     pitch[k,i]=max(pitch[k,i],(38 if fast else 27)*r.ramp(i,hi-4,hi))
   previous=hi;prevX=lateral
  if previous<n:
   for i in range(previous+1,n):
    x[k,i]=r.mix(prevX,x[k,n],r.ease((i-previous)/(n-previous)))
    roll[k,i]=1-r.ramp(i,previous,n)
    clear[k,i]=.025*(i-previous)
 P=np.array(P);la,lb=np.array(lengths).T[:,:,None];_,dy,dz=np.array(tips).T[:,:,None]
 corr=np.zeros_like(support)
 end=[0,n]
 def ends(k,i):
  m=pose(k,i/r.spec[k][0] if k!='idle' else 0.)
  return np.array([m[1][s][1:4] for _,s in r.sides])
 before,after=ends(a,-1),ends(b,1)
 def err(v,output=False):
  h=v[...,:n+1];y,z,p=np.moveaxis(v[...,n+1:].reshape(*v.shape[:-1],3,2,n+1),-3,0)
  if output:return h,y,z,p
  c=np.cos(p);s=np.sin(p)
  d=np.sqrt((h[...,None,:]+P[:,:,2]-z)**2+(P[:,:,1]-y)**2+(P[:,:,0]-x)**2)
  angle=np.degrees(np.arccos(np.clip((d*d-la*la-lb*lb)/(2*la*lb),-.99999,.99999)))
  floor=np.where(p<0,.104*c-.047*s,.030-dz*c-dy*s)+corr
  gap=z-floor-.1*np.sin(np.maximum(0,p)*(1-roll))
  def acc(w):return np.diff(w,n=2,axis=-1)
  loss=[(h-body[:,2])/.012,acc(h)/.009,np.minimum(h-.908,0)/.001,
        np.maximum(d-(la+lb)*.990,0)/.00025,
        (y-guess[:,:,1])/.084,(z-guess[:,:,2])/.06,(p-np.radians(pitch))/.21,
        (y-support-pivot(p,dy,dz))[...,contact]/.0007,(z-floor)[...,contact]/.00065,
        np.minimum(gap-clear,0)[...,~contact]/.001,
        acc(y)/.022,acc(z)/.016,acc(p)/.116,acc(angle)/3.1,
        np.diff(acc(y),axis=-1)/.016,np.diff(acc(z),axis=-1)/.014,
        np.maximum(angle-[43 if fast else 30],0)[...,contact]/3.8,
        (h[...,end]-body[end,2])/.00001]
  for i,val in enumerate([y,z,p]):
   u=np.pi/180 if i==2 else 1
   loss.extend([(val[...,end]-guess[:,end,i+1]*u)/(.00001/u),
    (before[:,i]*u-2*val[...,0]+val[...,1])/(.014/u**.47),
    (after[:,i]*u-2*val[...,-1]+val[...,-2])/(.014/u**.47)])
  return np.concatenate([i.reshape(*v.shape[:-1],-1) for i in loss],axis=-1)
 def jac(v):return ((err(v+np.eye(len(v))*1.e-7)-err(v))/1.e-7).T
 v=np.r_[body[:,2],guess[:,:,1].ravel(),guess[:,:,2].ravel(),np.radians(pitch).ravel()]
 for iteration in range(3):
  v=least_squares(err,v,jac=jac,max_nfev=16,ftol=2.e-6).x
  h,y,z,p=err(v,True);feet=guess.copy()
  feet[:,:,0]=x;feet[:,:,1]=y;feet[:,:,2]=z;feet[:,:,3]=np.degrees(p)
  feet[:,:,5]=-np.maximum(0,feet[:,:,3])*roll
  feet[:,:,1][contact]=(support+np.cos(np.radians(feet[:,:,4]))*pivot(p,dy,dz))[contact]
  feet[:,end]=guess[:,end]
  for k,(side,sign) in enumerate(r.sides):
   for i in np.where(contact[k])[0]:
    q=body[i].copy();q[2]=h[i];j=feet[k,i]
    r.world=r.rest.copy();r.core(q[:3],*q[3:])
    r.solve(side+'UpperLeg',side+'LowerLeg',side+'Foot',j[:3],np.array([0.,-1.,0.]))
    r.bone(side+'Foot',delta=r.X(j[3]));r.bone(side+'Toes',delta=r.X(j[3]+j[5]))
    corr[k,i]+=np.clip(.0006-r.lowest(side),-.012,.012)
 body[1:-1,2]=h[1:-1]
 return [(np.r_[body[i],dist[i]],{1:feet[0,i],-1:feet[1,i]},arms[i]) for i in f]

