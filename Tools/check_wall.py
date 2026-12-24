"""Validate the checked-in GLBs and the wall runs actually used by Unity. Python 3.9+."""
import itertools
import json
import math
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / 'Art/Kits/wall_piece'
EDITOR = ROOT / 'Game/Assets/Editor/EstateWall.cs'
NAMES = ('post', 'corner', 'front', 'side', 'back')


def read_mesh(name, level):
    path = KIT / f'wall_{name}_lod{level}.glb'
    data = path.read_bytes()
    magic, version, size, length = struct.unpack_from('<4sIII', data)
    assert (magic, version, size) == (b'glTF', 2, len(data))
    gltf = json.loads(data[20:20+length])
    offset = 28 + length
    formats = {5121: 'B', 5123: 'H', 5125: 'I', 5126: 'f'}

    def read(index, width):
        acc = gltf['accessors'][index]
        view = gltf['bufferViews'][acc['bufferView']]
        start = offset + view.get('byteOffset', 0) + acc.get('byteOffset', 0)
        entry = struct.Struct('<' + formats[acc['componentType']] * width)
        stride = view.get('byteStride', entry.size)
        return [entry.unpack_from(data, start+i*stride) for i in range(acc['count'])]

    tris, faces = [], set()
    assert len(gltf['meshes']) == 1
    for node in gltf['nodes']:
        assert 'matrix' not in node and not any(node.get('translation', []))
        assert node.get('scale', [1]*3) == [1]*3 and node.get('rotation', [0,0,0,1]) == [0,0,0,1]
    for p in gltf['meshes'][0]['primitives']:
        coords = read(p['attributes']['POSITION'], 3)
        assert 'TEXCOORD_0' in p['attributes']
        ids = read(p['indices'], 1)
        for i in range(0, len(ids), 3):
            tri = tuple(coords[ids[k][0]] for k in range(i, i+3))
            key = tuple(sorted(tri))
            assert key not in faces, (path, 'duplicate face', key)
            faces.add(key)
            tris.append(tri)
    assert min(y for tri in tris for _, y, _ in tri) >= -1e-5
    return tris


def check():
    source = EDITOR.read_text(encoding='utf-8-sig')
    runs = re.findall(r'\.Run\("([a-z]+)", (.*?)\);', source)
    assert len(runs) == 5
    assert re.findall(r'\.Corners\((-?\d+)\);', source) == ['60', '-49']
    lengths = {'front': 3.775, 'side': 3.9455, 'back': 4.0381}
    spans = {}
    for level, limit in enumerate((1200, 400, 40)):
        meshes = {n: read_mesh(n, level) for n in NAMES}
        maximum = max(len(meshes[n]) for n in lengths) + max(len(meshes[n]) for n in ('post','corner'))
        assert maximum <= limit, (level, maximum)
        print('LOD', level, 'worst pair', maximum, '/', limit)
        for kind, faces in meshes.items():
            if kind not in lengths:
                radius = .6 if kind == 'corner' else .5
                for axis in (0,2):
                    edges = [v[axis] for f in faces for v in f if min(w[1] for w in f) < 2 < max(w[1] for w in f)]
                    assert abs(max(edges)-radius) < .001 and abs(min(edges)+radius) < .001
                continue
            xs = [v[0] for tri in faces for v in tri]
            lo, hi = min(xs), max(xs)
            assert abs(lo+.03)<.0001 and abs(hi-lengths[kind]-.03)<.0001
            for x in (lo, hi):
                ends = [tri for tri in faces if all(abs(v[0]-x)<.00001 for v in tri)]
                area = sum(abs((b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1]))/2 for a,b,c in ends)
                assert area > 1.29, (kind, x, area)
            spans[kind] = lo, hi, max(abs(v[2]) for tri in faces for v in tri)

    # Constructed independently of the placement loop. Terminal edges are
    # actual corner pier centres +/- .60 and gate centres +/- .70.
    terminals = [(52.4,60,5.65,60),(-5.65,60,-52.4,60),(53,-48.4,53,59.4),
                 (-53,59.4,-53,-48.4),(-52.4,-49,52.4,-49)]
    walls, posts = [], []
    for (kind, raw), (sx,sz,tx,tz) in zip(runs, terminals):
        x, z, angle, count, width = [float(n.strip().rstrip("f")) for n in raw.split(',')]
        assert (sx,sz) == (x,z) and width == lengths[kind]
        angle = math.radians(angle)
        dx, dz = round(-math.cos(angle)), round(math.sin(angle))
        distance = (tx-x)*dx + (tz-z)*dz
        assert abs(distance - math.hypot(tx-x,tz-z)) < .0001
        centres = [i*(width+1)+width+.5 for i in range(int(count)-1)]
        posts.extend((x+dx*d,z+dz*d) for d in centres)
        lo, hi, radius = spans[kind]
        for i, (left,right) in enumerate(zip([0]+[c+.5 for c in centres], [c-.5 for c in centres]+[distance])):
            a, b = i*(width+1)+lo, i*(width+1)+hi
            for edge, joint in [('start',left-a),('end',b-right)]:
                print(f'{kind} ({x:g},{z:g}) {i+1:02} {edge:5} {100*joint:.3f} cm')
                assert .02 <= joint <= .04
            walls.append((x+dx*(a+b)/2, z+dz*(a+b)/2,
                          (b-a)/2 if dx else radius, (b-a)/2 if dz else radius))
    assert len(walls) == 85 and len(set(posts)) == 80
    for a,b in itertools.combinations(walls, 2):
        assert abs(a[0]-b[0]) > a[2]+b[2] or abs(a[1]-b[1]) > a[3]+b[3], (a,b)
    print('PASS: 4 corners, 80 posts, 85 panels, 170 joints')


if __name__ == '__main__':
    check()
