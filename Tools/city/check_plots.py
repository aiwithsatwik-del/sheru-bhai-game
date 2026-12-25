"""Independent footprint check. Requires Shapely 2 and the Unity-generated plots.json."""
import json
import math
from collections import Counter
from pathlib import Path
from shapely.geometry import LineString, Polygon, box
from shapely.strtree import STRtree

root = Path(__file__).resolve().parents[2]
city = json.loads((root / 'Game/Assets/Resources/City/city.json').read_text())
lots = json.loads((root / 'Art/City/plots.json').read_text())['lots']
types = json.loads((root / 'Art/City/buildings.json').read_text())['types']


def footprint(lot):
    x, z = lot['x'], lot['z']
    c, s = math.cos(lot['angle']), math.sin(lot['angle'])
    # The cornice projects outside the walls by 0.3% of each dimension.
    u, v = lot['width'] * .503, lot['depth'] * .503
    return Polygon([(x+a*c-b*s, z+a*s+b*c) for a,b in ((-u,-v),(-u,v),(u,v),(u,-v))])


def check():
    shapes = [footprint(lot) for lot in lots]
    tree = STRtree(shapes)
    faults = []
    for i, shape in enumerate(shapes):
        for j in tree.query(shape, predicate='intersects'):
            if i < j:
                faults.append(('lot', i, int(j)))
    for road in city['roads']:
        pts = road['points']
        line = LineString(zip(pts[::3], pts[2::3]))
        limit = road['width']/2 + road['pavement'] + 12*int(road['bridge'])
        for i in tree.query(line, predicate='dwithin', distance=limit):
            faults.append(('road', road['name'], int(i)))
    for p in city['places']:
        x,z,w,h = p['x'],p['z'],p['wide']/2,p['deep']/2
        for i in tree.query(box(x-w,z-h,x+w,z+h), predicate='intersects'):
            faults.append(('place', p['name'], int(i)))
    for station in city['stations']:
        x,_,z = station['at']
        for i in tree.query(box(x-25,z-25,x+25,z+25), predicate='intersects'):
            faults.append(('police', station['district'], int(i)))
    counts = Counter(lot['kind'] for lot in lots)
    print(dict(counts))
    print(len(lots), 'buildings,', len(city['roads']), 'roads,', len(faults), 'conflicts')
    if counts != Counter({t['district']:t['target'] for t in types}) or faults:
        raise SystemExit(str(faults[:15]) or 'Wrong counts')
    print('PASS')


if __name__ == '__main__':
    check()
