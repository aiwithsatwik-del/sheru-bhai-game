"""Cut skinned lips into the exported Tripo meshes. Run after press.py.
Preserve the source UVs and interpolate every blend target across the cut.
The inset ribbon uses a second material, marked by a U coordinate above 2.
"""
import math
import struct
import io
from pathlib import Path
import numpy as np

# Closed lip centre, half width, cheek depth, opening in metres, beak slope.
profiles={
 'news_tigress':(1.454,.051,.072,.036,0),
 'news_bear':(1.545,.062,.109,.045,0),
 'news_reporter':(1.442,.052,.128,.046,-.63),
 'cafe_host_tripo':(1.411,.047,.067,.032,0),
 'cafe_chef_tripo':(1.446,.061,.081,.043,0),
}
def build(file,profile):
    src=io.BytesIO(file.read_bytes())
    def take(fmt):
        return struct.unpack('<'+fmt,src.read(struct.calcsize('<'+fmt)))
    def count():return take('i')[0]
    def label():return src.read(take('B')[0]).decode()
    dest=io.BytesIO()
    def emit(fmt,*args):dest.write(struct.pack('<'+fmt,*args))
    joints=count()
    for i in range(joints):
        label()
        take('7f')
    dest.write(src.getvalue()[:src.tell()])
    y0,width,z0,opened,slope=profile
    def dist(p):
        x,y,z=p[:3]
        return y-y0-slope*(z-z0)-(.006 if not slope else .002)*(x/width)**2
    def mask(p):
        x,y,z=p[:3]
        k=min(1,max(0,(z-z0)/.036))*max(0,1-(x/width)**2)
        return k*k*(3-2*k)
    # The far silhouette has no face keys. Keep its original byte stream.
    for lod in range(2):
        size=count()
        vs=list(np.array([take('8fBfBfBfBf') for _ in range(size)]))
        if any(v[6]>2 for v in vs):
            print(file.stem,'already cut')
            return
        faces=np.array(take(str(count())+'i')).reshape(-1,3)
        shapes={}
        for _ in range(count()):
            key=label()
            delta=np.zeros((size,3))
            for j in range(count()):
                i,*v=take('i3f')
                delta[i]=v
            shapes[key]=list(delta)
        ds=[dist(v) for v in vs]
        for i,p in enumerate(vs):
            if abs(ds[i])<.095 and mask(p)>0:
                k=mask(p)*min(1,max(0,(.095-abs(ds[i]))/.056))
                target=np.array([0,-opened,-.009]) if ds[i]<0 else np.zeros(3)
                cur=shapes['jaw_open'][i]
                shapes['jaw_open'][i]=cur*(1-k)+target*k
        def add(p,delta):
            vs.append(p)
            for k,d in delta.items():shapes[k].append(d)
            return len(vs)-1
        def split(i,j,below):
            t=ds[i]/(ds[i]-ds[j])
            v=vs[i]*(1-t)+vs[j]*t
            v[3:6]/=max(1e-7,np.linalg.norm(v[3:6]))
            weights={}
            for a,f in [(i,1-t),(j,t)]:
                for bone,w in zip(vs[a][8::2],vs[a][9::2]):
                    weights[bone]=weights.get(bone,0)+w*f
            w=sorted(weights.items(),key=lambda p:-p[1])[:4]
            total=sum(val for _,val in w)
            v[8:]=0
            for n,(bone,value) in enumerate(w):
                v[8+2*n:10+2*n]=[bone,value/total]
            blend={k:arr[i]*(1-t)+arr[j]*t for k,arr in shapes.items()}
            strength=mask(v)
            v[1]+=(-.0016 if below else .0016)*strength
            v[2]+=.0011*strength
            move=blend['jaw_open']
            blend['jaw_open']=move*(1-strength)+strength*np.array([0,-opened if below else .003,-.008 if below else 0])
            return add(v,blend)
        skin=[];mouth=[]
        for face in faces:
            if min(ds[i] for i in face)>=0 or max(ds[i] for i in face)<0:
                skin.append(face);continue
            if max(vs[i][2] for i in face)<z0-.001 or min(abs(vs[i][0]) for i in face)>width+.025:
                skin.append(face);continue
            sides=[]
            for below in [False,True]:
                poly=[];cut=[]
                for h,i in enumerate(face):
                    j=face[(h+1)%3]
                    if (ds[i]<0)==below:poly.append(i)
                    if (ds[i]<0)!=(ds[j]<0):
                        new=split(i,j,below);poly.append(new);cut.append(new)
                sides.append(cut)
                for k in range(1,len(poly)-1):skin.append((poly[0],poly[k],poly[k+1]))
            if not any(mask(vs[j])>.001 for j in sides[0]):continue
            # Paired upper and lower rims, recessed cavity, teeth and tongue.
            rings=[(0,0,0),(.11,.003,1),(.23,.007,2),(.47,.018,3),(.71,.014,4),(.9,.003,1),(1,0,0)]
            for h in range(len(rings)-1):
                strip=[]
                for t,depth,tint in rings[h:h+2]:
                    for a,b in zip(*sides):
                        p=vs[a].copy()
                        p[1]=(1-t)*vs[a][1]+t*vs[b][1]
                        p[2]-=depth*mask(p)
                        p[3:6]=[0,0,1]
                        shade=rings[h][2]
                        if shade==2 and (slope or abs(p[0])>.032):shade=3
                        if shade==4 and abs(p[0])>.031:shade=3
                        p[6:8]=[2.5,(shade+.5)/5]
                        strip.append(add(p,{k:arr[a]*(1-t)+arr[b]*t for k,arr in shapes.items()}))
                a,b,c,d=strip
                mouth.extend([(a,b,c),(c,b,d)])
        assert mouth and len(skin)+len(mouth)<30000
        emit('i',len(vs))
        for v in vs:
            emit('8f',*v[:8])
            for joint,weight in zip(v[8::2],v[9::2]):emit('Bf',int(joint),weight)
        emit('i',3*(len(skin)+len(mouth)))
        dest.write(np.array(skin+mouth,dtype='<i4').tobytes())
        emit('i',len(shapes))
        for key,delta in shapes.items():
            emit('B',len(key));dest.write(key.encode())
            ids=np.nonzero(np.linalg.norm(delta,axis=1)>1e-7)[0];emit('i',len(ids))
            for i in ids:emit('i3f',i,*delta[i])
        print(file.stem,lod,len(skin),len(mouth))
    dest.write(src.read())
    file.write_bytes(dest.getvalue())

if __name__=='__main__':
    for name,profile in profiles.items():
        build(Path('Game/Assets/Resources/Cafe')/(name+'.bytes'),profile)
