"""Fit the café sprint to each field rig, retaining that actor's upper-body performance.
Run after press.py using Python and NumPy. Optionally specify a staging folder.
"""
import io
import math
from pathlib import Path
import struct
import sys
import numpy as np

source = Path('Game/Assets/Resources/Cafe')

class Model:
    def __init__(self, path):
        self.data=path.read_bytes()
        stream=io.BytesIO(self.data)
        def num(): return struct.unpack('<I',stream.read(4))[0]
        def name(): return stream.read(stream.read(1)[0]).decode()
        def poses(n):
            data=stream.read(28*n)
            return np.frombuffer(data,dtype='<f4').astype(float).reshape((n,7))
        count=num()
        self.idx={}
        self.rest=np.zeros((count,7))
        for i in range(count):
            self.idx[name()]=i
            self.rest[i]=poses(1)[0]
        self.mesh=stream.tell()
        for _ in range(3):
            stream.seek(num()*52,1)
            stream.seek(num()*4,1)
            for j in range(num()):
                name()
                stream.seek(num()*16,1)
        self.offset=stream.tell()
        self.clips={}
        for j in range(num()):
            key=name()
            length=num()
            self.clips[key]=poses(length*count).reshape((length,count,7))
        assert stream.tell()==len(self.data)

    def write(self, path):
        with path.open('wb') as dest:
            dest.write(self.data[:self.offset])
            dest.write(struct.pack('<I',len(self.clips)))
            for key,frames in self.clips.items():
                assert np.isfinite(frames).all()
                dest.write(bytes([len(key)])+key.encode()+struct.pack('<I',len(frames)))
                dest.write(frames.astype('<f4').tobytes())

def unit(v):
    return v / np.linalg.norm(v)

def mul(a,b):
    return np.r_[a[3]*b[:3]+b[3]*a[:3]+np.cross(a[:3],b[:3]),
                 a[3]*b[3]-a[:3]@b[:3]]

def rotate(q,v):
    return v + 2*np.cross(q[:3], np.cross(q[:3],v)+q[3]*v)

def turn(a,b):
    a,b=unit(a),unit(b)
    return unit(np.r_[np.cross(a,b),1+a@b])

def inverse(q):
    return q*np.array([-1,-1,-1,1])

def length(v):
    return np.linalg.norm(v)

def ground(model,run):
    # Match each shoe sole to the road over the loading and release frames.
    dtype='3f4,3f4,2f4,u1,f4,u1,f4,u1,f4,u1,f4'
    count=struct.unpack_from('<I',model.data,model.mesh)[0]
    data=np.frombuffer(model.data,dtype=dtype,count=count,offset=model.mesh+4)
    data=data[data['f0'][:,1]<.34]
    weights=np.column_stack([data['f'+str(i)] for i in (4,6,8,10)])
    joints=np.column_stack([data['f'+str(i)] for i in (3,5,7,9)])
    local=data['f0'][:,None,:]-model.rest[joints,:3]
    for f,pose in enumerate(run):
        delta=np.array([mul(p[3:],inverse(r[3:])) for p,r in zip(pose,model.rest)])
        axis=delta[joints,:3]
        cross=np.cross(axis,local)
        new=local+2*(cross*delta[joints,3:]+np.cross(axis,cross))
        sole=((new[:,:,1]+pose[joints,1])*weights).sum(axis=1).min()
        if f%9<=4:
            pose[:,1]-=sole
        else:
            pose[:,1]+=max(0,-sole)

def bake(out):
    out.mkdir(exist_ok=True,parents=True)
    driver=Model(source/'cafe_host_tripo.bytes')
    stride=driver.clips['sprint']
    hip=driver.idx['Hips']
    for file in sorted(source.glob('news_*.bytes')):
        model=Model(file)
        ref=model.clips.get('film',model.clips.get('ask'))
        root=model.idx['Hips']
        run=[]
        for frame in range(19):
            t=frame*math.tau/18
            step=stride[frame]
            upper=ref[round((len(ref)-1)*(.035+.034*math.sin(t)))]
            shift=step[hip,:3]-driver.rest[hip,:3]
            shift[1]*=model.rest[root,1]/driver.rest[hip,1]
            # Work in model space as the hands already close on the equipment here.
            pose=upper.copy()
            pose[:,:3]+=model.rest[root,:3]+shift-upper[root,:3]
            legs=[]
            for side,sign in [('Left',1),('Right',-1)]:
                a,b,c,d=[model.idx[side+k] for k in ('UpperLeg','LowerLeg','Foot','Toes')]
                k=driver.idx[side+'Foot']
                ankle=step[k,:3].copy()
                ankle[0]+=sign*(abs(model.rest[a,0])-.088)
                ankle[1]+=model.rest[c,1]-driver.rest[k,1]
                u=length(upper[a,:3]-upper[b,:3])
                v=length(upper[b,:3]-upper[c,:3])
                stretch=ankle-pose[a,:3]
                drop=math.sqrt(max(0,(u+v-.003)**2-stretch[0]**2-stretch[2]**2))
                pose[:,1]-=max(0,pose[a,1]-ankle[1]-drop)
                legs.append((a,b,c,d,k,u,v,ankle,sign))
            for a,b,c,d,k,u,v,ankle,sign in legs:
                top=pose[a,:3]
                target=ankle-top
                axis=unit(target)
                pole=np.array([sign*.09,0.,1.])
                distance=length(target)
                along=(u*u-v*v+distance*distance)/(2*distance)
                assert abs(along)<u
                knee=top+axis*along+unit(pole-axis*(pole@axis))*math.sqrt(u*u-along*along)
                for i,j,new in [(a,b,knee-top),(b,c,ankle-knee)]:
                    pose[i,3:]=unit(mul(turn(upper[j,:3]-upper[i,:3],new),upper[i,3:]))
                pose[b,:3]=knee
                pose[c,:3]=ankle
                delta=unit(mul(step[k,3:],inverse(driver.rest[k,3:])))
                pose[c,3:]=unit(mul(delta,model.rest[c,3:]))
                pose[d,:3]=ankle+rotate(delta,model.rest[d,:3]-model.rest[c,:3])
                toe=driver.idx[side+'Toes']
                pose[d,3:]=unit(mul(mul(step[toe,3:],inverse(driver.rest[toe,3:])),model.rest[d,3:]))
                assert abs(length(knee-top)-u)<1e-5 and abs(length(ankle-knee)-v)<1e-5
            if 'film' not in model.clips:
                # The free arm counter-swings and clears the rising thigh.
                shoulder=pose[model.idx['LeftUpperArm'],:3].copy()
                a=.19*math.cos(t-.29)
                q=mul(np.array([math.sin(a),0.,0.,math.cos(a)]),
                      np.array([0.,0.,.082,math.sqrt(1-.082**2)]))
                for name,j in model.idx.items():
                    if not name.startswith('Left') or any(x in name for x in ('Leg','Foot','Toes','Shoulder')):continue
                    pose[j,:3]=shoulder+rotate(q,pose[j,:3]-shoulder)
                    pose[j,3:]=mul(q,pose[j,3:])
            run.append(pose)
        run=np.array(run)
        for side,start in [('Left',0),('Right',9)]:
            p=run[start:start+4,model.idx[side+'Foot'],:3].copy()
            p[:,2]+=np.arange(4)*.15
            drift=np.linalg.norm(p-p[0],axis=1).max()
            print(file.stem,side,'stance drift mm',round(drift*1000,3))
            assert drift<.003
        assert np.max(abs(run[0,:,:3]-run[-1,:,:3]))<.001
        ground(model,run)
        model.clips['rush']=run
        model.write(out/file.name)

if __name__=='__main__':
    bake(Path(sys.argv[1]) if len(sys.argv)>1 else source)
