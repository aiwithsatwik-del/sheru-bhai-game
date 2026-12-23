# Cuts the lion head off Sheru's pendant and makes light relief versions of it.
import bpy,sys,json,struct,numpy as np
src,out=sys.argv[-2:]
b=open(src,'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);B=20+n+8
pr=j['meshes'][0]['primitives'][0]
def view(i):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];return a,v,B+v.get('byteOffset',0)+a.get('byteOffset',0)
a,v,o=view(pr['attributes']['POSITION']);s=v.get('byteStride',12)
P=np.lib.stride_tricks.as_strided(np.frombuffer(b,np.uint8,offset=o),(a['count'],12),(s,1)).copy().view('<f4')
a,v,o=view(pr['indices']);I=np.frombuffer(b,'<u4' if a['componentType']==5125 else '<u2',a['count'],o).reshape(-1,3)
h,z,d=-P[:,2],P[:,1],P[:,0]
m=(h>.17)&(h<.34)&(z>.07)&(z<.215)
print('box',h[m].min(),h[m].max(),z[m].min(),z[m].max(),d[m].min(),d[m].max(),m.sum())
m&=z<.2065
dm=d[m].min()+.2*(d[m].max()-d[m].min()); m&=d>dm
F=I[m[I].all(1)];u,inv=np.unique(F,return_inverse=True);F=inv.reshape(-1,3)
Q=np.c_[h[u],-d[u],z[u]]
def rot(Q,deg):
    t=np.radians(deg);return np.c_[Q[:,0]*np.cos(t)-Q[:,1]*np.sin(t),Q[:,0]*np.sin(t)+Q[:,1]*np.cos(t),Q[:,2]]
import os
Q=rot(Q-Q.mean(0),float(os.environ.get('DEG','18')))
# nose tip = most forward point in the middle band; mirror the fuller side around it
zz=(Q[:,2]-Q[:,2].min())/np.ptp(Q[:,2]);k=(zz>.4)&(zz<.62);nx=Q[k][np.argsort(Q[k][:,1])[:300],0].mean();Q[:,0]-=nx
F=F[(Q[F][:,:,0]>1e-4).any(1)];Q[:,0]=np.where(Q[:,0]<0,0,Q[:,0])
yb=np.quantile(Q[:,1],.97);Q[:,1]=np.minimum(Q[:,1],yb)
u2,inv=np.unique(F,return_inverse=True);Q=Q[u2];F=inv.reshape(-1,3)
c=(Q.max(0)+Q.min(0))/2;c[0]=0;c[1]=Q[:,1].max();Q=(Q-c)/(Q[:,2].max()-Q[:,2].min())
print(len(F),Q.min(0),Q.max(0))
res={}
for t in (350,1200,8000):
    me=bpy.data.meshes.new('l');me.from_pydata(Q.tolist(),[],F.tolist());ob=bpy.data.objects.new('l',me);bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active=ob;ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.remove_doubles(threshold=1e-5);bpy.ops.object.mode_set(mode='OBJECT')
    # keep the biggest piece only
    def dec(r,sym):
        mod=ob.modifiers.new('d','DECIMATE');mod.ratio=min(1,r);mod.use_symmetry=sym;mod.symmetry_axis='X';bpy.ops.object.modifier_apply(modifier='d')
    dec(6000/len(ob.data.polygons),False)
    mm=ob.modifiers.new('m','MIRROR');mm.use_clip=True;mm.merge_threshold=.002;bpy.ops.object.modifier_apply(modifier='m')
    dec(t/len(ob.data.polygons),True)
    me=ob.data;print(t,len(me.polygons));res[f'v{t}']=np.array([x.co[:] for x in me.vertices]);res[f'f{t}']=np.array([p.vertices[:] for p in me.polygons]);ob.select_set(False)
np.savez(out,**res)

# Far versions: a shield shape with depths sampled from the detailed head.
V=res['v8000']; ang=np.arctan2(V[:,2],V[:,0]); rad=np.hypot(V[:,0],V[:,2])
def depth(x,z): return V[np.argsort((V[:,0]-x)**2+(V[:,2]-z)**2)[:25],1].min()
for t,n in ((40,12),(100,16)):
    a=np.arange(n)*2*np.pi/n+np.pi/2; R=np.array([np.quantile(rad[np.abs(np.angle(np.exp(1j*(ang-k))))<.16],.99) for k in a])
    v=[(r*np.cos(k),0,r*np.sin(k)) for k,r in zip(a,R)]; f=[]
    if t==100: v+=[(.5*r*np.cos(k),depth(.5*r*np.cos(k),.5*r*np.sin(k)),.5*r*np.sin(k)) for k,r in zip(a,R)]
    v.append((0,depth(0,0),0)); c=len(v)-1
    for i in range(n):
        j=(i+1)%n
        if t==100: f+=[(i,j,n+i),(n+i,j,n+j),(n+i,n+j,c)]
        else: f.append((i,j,c))
    res[f'v{t}']=np.array(v);res[f'f{t}']=np.array(f)
np.savez(out,**res)
