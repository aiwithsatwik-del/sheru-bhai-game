"""Check every exported rig, mesh level, blend shape and frame used by the café player."""
import math
from pathlib import Path
import struct

root = Path('Game/Assets/Resources/Cafe')
def unpack(fmt):
    fmt = '<' + fmt
    return struct.unpack(fmt, src.read(struct.calcsize(fmt)))
def n():
    return unpack("i")[0]
def label():
    return src.read(unpack('B')[0]).decode()
def pose():
    values = unpack('7f')
    assert all(math.isfinite(x) for x in values)
    assert abs(sum(x*x for x in values[3:])-1) < .001
    return values
def mesh(level):
    size=n()
    assert 0 < size < 65536
    inset=set()
    motion=[]
    for i in range(size):
        v=unpack("8fBfBfBfBf")
        assert all(math.isfinite(x) for x in v)
        if v[6]>2:
            assert v[6]==2.5 and 0<v[7]<1
            inset.add(i)
        assert all(x<joints for x in v[8::2]) and abs(sum(v[9::2])-1)<.005
    count=n()
    assert count%3==0 and count//3<30000
    index=unpack(str(count)+'i')
    assert all(0<=x<size for x in index)
    needs=file.stem in ('cafe_host_tripo','cafe_chef_tripo','news_reporter','news_bear','news_tigress') and level<2
    assert bool(inset)==needs,(file.stem,level,'rebuild with speech.py')
    if inset:
        first=next(i for i,v in enumerate(index) if v in inset)
        assert first%3==0 and all(v in inset for v in index[first:])
    shapes=[]
    for j in range(n()):
        shapes.append(label())
        for k in range(n()):
            idx,*diff=unpack("i3f")
            assert 0<=idx<size and all(math.isfinite(x) for x in diff)
            if shapes[-1]=='jaw_open' and idx in inset:motion.append(diff[1])
    if inset:
        assert motion and max(motion)-min(motion)>.012,(file.stem,level,'jaw travel')
        print('MOUTH',file.stem,level,(count-first)//3,'triangles',round(1000*(max(motion)-min(motion)),1),'mm')
    return count//3,shapes

total=0
frames=0
for file in sorted(root.glob('*.bytes')):
    if not file.stem.startswith(('cafe_', 'news_')): continue
    with file.open('rb') as src:
        joints=n()
        names={label():pose() for _ in range(joints)}
        assert len(names)==joints==52 and 'RightHand' in names
        levels=[mesh(i) for i in range(3)]
        assert levels[0][0]>levels[1][0]>levels[2][0]
        print(file.stem, [x[0] for x in levels],levels[0][1])
        for j in range(n()):
            clip,length=label(),n()
            assert length>1
            total+=1
            frames+=length
            poses=[[pose() for b in names] for _ in range(length)]
            if clip in ('ask','film','cook_pan','sprint','sprint_tray_one','rush'):
                error=max(math.dist(a[:3],b[:3]) for a,b in zip(poses[0],poses[-1]))
                assert error<.005,(file.name,clip,error)
                assert all(abs(sum(x*y for x,y in zip(a[3:],b[3:])))>.999 for a,b in zip(poses[0],poses[-1]))
        assert not src.read(1)
assert total==26
print("PASS", total, "clips,", frames, "poses")
