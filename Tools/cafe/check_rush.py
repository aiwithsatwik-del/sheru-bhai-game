"""Check baked LOD0 surfaces in the Unity payload with the project's overlap thresholds."""
from pathlib import Path
import sys, io, struct
import numpy as np
import bpy
from mathutils import Vector, Quaternion

root=Path.cwd()
sys.path[:0]=[str(root/'Tools/cafe'),str(root/'Tools'),str(root/'Art/Animations/cafe/source')]
from rush import Model,source
from check_overlap import PAIRS, FINGERS, tree, inside, LIMIT
from skin_sheet import render,png

def rotations(transforms):
    return np.array([Quaternion((w,x,y,z)).to_matrix() for x,y,z,w in transforms[:,3:]])

def check(path):
    model=Model(path)
    s=io.BytesIO(model.data)
    s.seek(4+sum(1+len(key)+28 for key in model.idx))
    def read(): return struct.unpack('<I',s.read(4))[0]
    count=read()
    data=np.frombuffer(s.read(count*52),dtype='3f4,3f4,2f4,u1,f4,u1,f4,u1,f4,u1,f4')
    vertices=data['f0']
    faces=np.frombuffer(s.read(read()*4),dtype='<i4').reshape(-1,3)[:,::-1]
    weights=np.stack([data['f'+str(i)] for i in (4,6,8,10)],axis=1)
    bones=np.stack([data['f'+str(i)] for i in (3,5,7,9)],axis=1)
    strongest=bones[np.arange(count),weights.argmax(axis=1)]
    names=list(model.idx)
    def part(keys):
        mask=np.isin(strongest,[model.idx[k] for k in keys])
        return np.flatnonzero(mask),faces[mask[faces].all(axis=1)].tolist()
    parts={'body':part(['Hips','Spine','Chest','UpperChest','LeftUpperLeg','RightUpperLeg']),
           'head':part(['Head','Neck'])}
    for side in ('Left','Right'):
        low=side.lower()
        parts[low+' leg']=part([side+s for s in ('UpperLeg','LowerLeg','Foot','Toes')])
        parts[low+' hand']=part([side+'Hand']+[k for k in names if k.startswith(side) and any(f in k for f in FINGERS)])
        parts[low+' forearm']=part([side+'LowerArm'])
    bind=rotations(model.rest)
    img=bpy.data.images.load(str(root/source/(path.stem+'_albedo.png')))
    w,h=img.size
    raw=np.empty(len(img.pixels),np.float32)
    img.pixels.foreach_get(raw)
    uv=data['f2'][faces].mean(axis=1)%1
    rgb=raw.reshape(h,w,-1)[(uv[:,1]*h).astype(int),(uv[:,0]*w).astype(int),:3]*255
    bpy.data.images.remove(img)
    bad=[];lowest=[];pics=[]
    for f,pose in enumerate(model.clips['rush']):
        matrix=rotations(pose)@bind.transpose(0,2,1)
        rel=vertices[:,None,:]-model.rest[bones,:3]
        xyz=((np.einsum('...ij,...j->...i',matrix[bones],rel)+pose[bones,:3])*weights[:,:,None]).sum(axis=1)
        pts=[Vector(v) for v in xyz]
        trees={key:tree(pts,geom[1]) for key,geom in parts.items()}
        for a,b in PAIRS:
            if len(trees[a].overlap(trees[b]))<8: continue
            depth=inside(pts,parts[a],parts[b],trees[b])
            if depth>LIMIT: bad.append((f,a,b,round(depth,2)))
        lowest.append(xyz[:,1].min())
        views=((1,-.15,.16),(0,-1,.06),(0,1,.18))
        pics.append(np.vstack([render(xyz[:,[0,2,1]]*[1,-1,1],faces,rgb,eye,91,126) for eye in views]))
    print(path.stem,'min y',round(min(lowest),4),'contact',np.round(lowest[:5],4),'overlap',bad[:5],flush=True)
    assert min(lowest)>-.002
    return np.hstack(pics),len(bad)
folder=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else source
results=[check(f) for f in sorted(folder.glob('news_*.bytes'))]
assert len(results)==6
png((folder if '--' in sys.argv else root/'Docs/Art/cafe_news')/'review.png',np.vstack([a for a,b in results]))
assert sum(b for a,b in results)==0
print('PASS 114 crew running poses')
