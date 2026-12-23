"""Makes the bodyguard's joint file and skin weights: moves Sheru's joints and skinned body with the same reshaping that body.py used.
Usage: python joints.py sheru_joints.json sheru_rigged.blend OUT_joints.json OUT_weights.npz"""
import json,sys,numpy as np
src,blend,out,wout=sys.argv[1:5];d=json.load(open(src));B=np.load('/tmp/g/body.npz')['v']
S=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
ax=np.abs(B[:,0]);arm=(ax>.27)&(B[:,2]>.8);bins=np.arange(.29,.60,.02);C=[]
for b in bins:
    k=arm&(np.abs(ax-b)<.01);C.append(((B[k,1].min()+B[k,1].max())/2,(B[k,2].min()+B[k,2].max())/2))
C=np.array(C);P0=np.array([.29,np.interp(.29,bins,C[:,0]),1.50]);W=np.array([.50,np.interp(.5,bins,C[:,0]),np.interp(.5,bins,C[:,1])]);L=np.linalg.norm(W-P0);u=(W-P0)/L
def move(p,limb):                                   # limb: 'arm', 'leg' or 'body'
    v=np.array([p[0],-p[2],p[1]]);a,sg=abs(v[0]),np.sign(v[0]);q=np.array([a,v[1],v[2]]);t=(q-P0)@u;axp=P0+t*u
    wa=S(a,.24,.33)*(limb=='arm');k=1+.27*wa*(1-S(t,L-.05,L));hand=S(t,L-.02,L+.03)*wa
    q=axp+(q-axp)*k;q=q+hand*((q-W)*.32);z=q[2];wz=max(S(z,1.0,1.38),S(a,.31,.36)*(limb=='arm'))
    q[0]=q[0]*(1+.2*wz) if q[0]<.25 else q[0]+.05*wz;q[1]*=1+.13*S(z,1.05,1.35)*(1-S(a,.27,.33))
    q[2]=z*.84 if z<.95 and not wa>.5 else z-.95*.16
    return [round(float(x),4) for x in (q[0]*sg,q[2],-q[1])]
J={k:move(v,'arm' if any(w in k for w in ('LowerArm','Hand')) else 'body') for k,v in d['joints'].items()}
# short legs, and a new neck, head and shoulders
for s,x in (('Left',1),('Right',-1)):
    J[s+'UpperArm']=[x*.295,1.345,-.035];J[s+'Shoulder']=[x*.06,1.375,-.03]
J.update(UpperChest=[0,1.215,-.03],Neck=[0,1.40,-.03],Head=[0,1.50,.005],HeadEnd=[0,1.79,.02])
r=dict(name='gorilla_bodyguard',note='Sheru\'s joints moved to the gorilla body by Tools/gorilla/joints.py. Metres, Y up, facing +Z.',joints=J,fingers={k:[move(p,'arm') for p in v] for k,v in d['fingers'].items()},extra_bones={},weights_from=sys.argv[5] if len(sys.argv)>5 else wout,head_shell_above=1.3,attach={'sunglasses':'Head'})
json.dump(r,open(out,'w'),indent=1);print({k:v for k,v in J.items() if 'Right' not in k})

# Sheru's skinned body, reshaped. His head, mane and collar are left out, because the gorilla has his own.
import bpy
bpy.ops.wm.open_mainfile(filepath=blend);o=bpy.data.objects['Sheru_Body_LOD0'];me=o.data;M=np.array(o.matrix_world)
v=np.array([x.co[:] for x in me.vertices])@M[:3,:3].T+M[:3,3];names=[g.name for g in o.vertex_groups];wt=np.zeros((len(v),len(names)),np.float32)
for x in me.vertices:
    for g in x.groups:wt[x.index,g.group]=g.weight
f=np.array([p.vertices[:] for p in me.polygons]);off=[i for i,n in enumerate(names) if n in('Head','Neck') or n.startswith('Mane')];f=f[(wt[:,off].sum(1)<.35)[f].all(1)]
wt[:,off]=0;wt[:,names.index('UpperChest')]+=1e-4;wt/=wt.sum(1,keepdims=True)
a=np.abs(v[:,0]);sg=np.sign(v[:,0]);q=np.c_[a,v[:,1],v[:,2]];t=(q-P0)@u;axp=P0+t[:,None]*u;wa=S(a,.24,.33)*(v[:,2]>.8);k=1+.27*wa*(1-S(t,L-.05,L));hand=S(t,L-.02,L+.03)*wa
q=axp+(q-axp)*k[:,None];q=q+hand[:,None]*((q-W)*.32);z=q[:,2];wz=np.maximum(S(z,1.0,1.38),S(a,.31,.36)*(v[:,2]>.8))
q[:,0]=np.where(q[:,0]<.25,q[:,0]*(1+.2*wz),q[:,0]+.05*wz);q[:,1]*=1+.13*S(z,1.05,1.35)*(1-S(a,.27,.33));q[:,2]=np.where((z<.95)&~(wa>.5),z*.84,z-.95*.16)
np.savez_compressed(wout,v=np.c_[q[:,0]*sg,q[:,1],q[:,2]].astype(np.float32),f=f.astype(np.int32),w=wt,names=np.array(names));print('weights',len(v),len(f))
