"""Bake polygon unions and trimmed junctions into the editor's road cache.
Run with Shapely >= 2.1 and numpy after plan_city.py. The player needs no geometry library.
"""
import gzip
import json
import math
import struct
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
import numpy as np
import shapely as sh
from shapely.geometry import Point,LineString,Polygon,box
from shapely.ops import substring
from plan_city import OUT,ROOT

data=json.loads(Path(OUT).read_text())
roads=data['roads']
nodes=data['junctions']
cells=defaultdict(list)
lines=[]
lengths=[]
for r in roads:
    arr=np.array(r['points']).reshape((-1,3))
    line=LineString(arr[:,[0,2]])
    lines.append(line)
    lengths.append(np.r_[0,np.cumsum(np.linalg.norm(np.diff(arr[:,[0,2]],axis=0),axis=1))])
hill=next(r['id'] for r in roads if r['kind']=='hill')
bridge=[r['id'] for r in roads if r['bridge']]
circle=Point(0,-500)
piers=[]


def width(i,d):
    r=roads[i]
    half=r['width']/2
    if r['kind']=='highway' and min(r['a'],r['b'])<2:
        half=6+3.5*min(1,(d if r['a']<2 else lines[i].length-d)/40)
    return half


def spot(i,d,side=0):
    l=lines[i]
    p=l.interpolate(max(0,min(l.length,d)))
    if side==0:
        return p.coords[0]
    a=l.interpolate(max(0,d-.35))
    b=l.interpolate(min(l.length,d+.35))
    length=max(.001,a.distance(b))
    return p.x-side*(b.y-a.y)/length,p.y+side*(b.x-a.x)/length


def profile(i,d):
    return float(np.interp(d,lengths[i],roads[i]['points'][1::3]))


@lru_cache(None)
def grade(x,z,deck=-1):
    if deck>=0:
        return profile(deck,lines[deck].project(Point(x,z)))
    if x < -280 and z < -580:
        p=Point(x,z)
        return max(0,min(profile(hill,lines[hill].project(p))-max(0,lines[hill].distance(p)-6.5)*.78,
                         (lines[13].distance(p)-11)*.78))
    return 0.


def emit(mat,vertices,up=True):
    a,b,c=vertices
    cross=(b[2]-a[2])*(c[0]-a[0])-(b[0]-a[0])*(c[2]-a[2])
    if up and abs(cross)<1e-7:
        return
    if up and cross<0:
        b,c=c,b
    key=math.floor((a[0]+b[0]+c[0])/300),math.floor((a[2]+b[2]+c[2])/300),mat
    cells[key].extend((a,b,c))


def quad(m,a,b,c,d,up=True):
    emit(m,(a,b,c),up)
    emit(m,(a,c,d),up)


def pieces(g):
    if g.is_empty:
        return
    if g.geom_type=='Polygon':
        yield g
    elif hasattr(g,'geoms'):
        for q in g.geoms:
            yield from pieces(q)


def mesh(g,m,y,cut=100):
    # Clip before tessellating to keep the visibility bounds inside one tile.
    if g.is_empty:
        return
    if cut:
        a,b,c,d=g.bounds
        for x in range(math.floor(a/cut)*cut,math.ceil(c/cut)*cut,cut):
            for z in range(math.floor(b/cut)*cut,math.ceil(d/cut)*cut,cut):
                tile=box(x,z,x+cut,z+cut)
                if not g.intersects(tile):
                    continue
                size=(18 if m==2 else 12) if -1000<=x<-300 and -1200<=z<-500 and cut==100 else 0
                mesh(g.intersection(tile),m,y,size)
        return
    for p in pieces(g):
        if p.area<.00001:
            continue
        for t in sh.constrained_delaunay_triangles(p).geoms:
            emit(m,[(x,y(x,z),z) for x,z in list(t.exterior.coords)[:3]])


def strip(i,a,b,extra=0):
    r=roads[i]
    l=lines[i]
    if r['kind']=='highway' and min(r['a'],r['b'])<2:
        ds=[a,40 if r['a']<2 else l.length-40,b]
        return Polygon([spot(i,d,side*(width(i,d)+extra)) for side in (1,-1)
                        for d in (ds if side==1 else ds[::-1])])
    return substring(l,a,b).buffer(r['width']/2+extra,cap_style=2,quad_segs=3)


def approaches(i):
    n=lines[i].length
    offset=12 if i==163 else 20
    return [(0,offset),(n-offset,n)] if i in bridge else [(0,n)]


def footprint(sidewalk):
    strips=[strip(i,a,b,r['pavement'] if sidewalk else 0) for i,r in enumerate(roads)
            for a,b in approaches(i)]
    strips.append(circle.buffer(34 if sidewalk else 29,quad_segs=22))
    # Close concave corners, with a larger fillet at high-speed approaches.
    shape=sh.union_all(strips,grid_size=.001)
    for radius,kinds in [(3,['lane']),(6,['street','coast','avenue','hill']),(14,['highway'])]:
        mask=sh.union_all([Point(j['at'][::2]).buffer(j['size']+radius) for j in nodes if
                           any(j['id'] in (r['a'],r['b']) and r['kind'] in kinds for r in roads) and
                           (radius==3 or not any(j['id'] in (r['a'],r['b']) and r['kind']=='lane' for r in roads))])
        rounded=shape.buffer(radius,quad_segs=4).buffer(-radius,quad_segs=4)
        shape=shape.union(rounded.intersection(mask))
    return sh.set_precision(shape.simplify(.045),.001)


drops=sh.union_all([LineString((c['a'][::2],c['b'][::2])).buffer(2.2) for c in data['crossings']]+
                   [box(-9,70,9,90),box(87,70,114,90),box(-133,70,-108,90),box(240,-31,260,-9)])
sh.prepare(drops)


def curb(x,z):
    return grade(x,z)+(.02 if drops.intersects(Point(x,z)) else .15)


def roadbed():
    lane=footprint(False)
    outside=footprint(True).union(lane)
    old=sh.union_all([strip(i,0,l.length) for i,l in enumerate(lines) if roads[i]['exists']])
    asphalt=lane.difference(old.buffer(-.15)).difference(circle.buffer(18,quad_segs=20))
    # Narrow seam above the old strip, never two coincident faces.
    # Sample the climbing road along its own normal sections to preserve the grade.
    l=lines[hill]
    ribbon=substring(l,45,l.length-42).buffer(4.1,cap_style=2,quad_segs=4)
    mesh(asphalt.difference(ribbon),0,lambda x,z:grade(x,z)+.004)
    ds=sorted([45,l.length-42]+[d for d in lengths[hill] if 45<d<l.length-42])
    for a,b in zip(ds,ds[1:]):
        def pt(d,f):
            x,z=spot(hill,d,f)
            return x,profile(hill,d)+.004,z
        for f,g in [(-4.13,0),(0,4.13)]:
            quad(0,pt(a,f),pt(a,g),pt(b,g),pt(b,f))
    outer=lane.buffer(.12,quad_segs=2)
    pave=outside.difference(outer)
    mesh(pave,1,curb)
    face=outer.difference(lane)
    for i in bridge:
        # Pavements must not form a transverse lip at the abutment.
        face=face.difference(strip(i,0,30,-.02)).difference(strip(i,lines[i].length-30,lines[i].length,-.02))
    mesh(face,1,lambda x,z:.004+grade(x,z) if lane.distance(Point(x,z))<.05 else curb(x,z))
    mesh(circle.buffer(18,quad_segs=20),2,lambda x,z:.14,0)
    for p in pieces(circle.buffer(18,quad_segs=20)):
        for a,b in zip(p.exterior.coords,list(p.exterior.coords)[1:]):
            wall(a,b,0,0,.14)
    # Continuous support under the sloped kerb, with breaks at the pedestrian ramps.
    field=box(-960,-1210,960,92).difference(box(-268,-208,268,92)).difference(outside)
    for i in bridge:
        field=field.difference(strip(i,0,41,roads[i]['pavement'])).difference(strip(i,lines[i].length-41,lines[i].length,roads[i]['pavement']))
    # The island's own roads leave through the four gates
    world=json.loads((Path(OUT).parent/'world.json').read_text()) if (Path(OUT).parent/'world.json').exists() else {'roads':[]}
    for r in world['roads']:
        q=[(x,z) for x,z in zip(r['points'][::3],r['points'][2::3])]
        if any(abs(x)<=960 and -1210<=z<=448 for x,z in q):
            field=field.difference(LineString(q).buffer(r['width']/2+r['pavement']-.15,cap_style=2))
    def terrain(x,z):
        y=grade(x,z)
        return y+.1                                     # the island goes on at the same height
    mesh(field,2,terrain)
    for a,b in [(-960,-380),(380,960)]:
        for z,w,h,k in [(92,94,-.06,-.06),(94,102,-.06,-.984),(102,116,-.984,-2.6),
                        (116,175,-2.6,-7.5),(175,450,-7.5,-7.5)]:
            mesh(box(a,z,b,w),3 if z<102 else 4,lambda x,t:h+(t-z)/(w-z)*(k-h))
    mesh(box(-380,262,380,450),4,lambda x,z:-7.5)
    for a,b in [(-1000,-700),(700,1000)]:
        mesh(box(a,94,b,794),5,lambda x,z:-.6)
    return outside


def wall(a,b,h,k,rise,m=1):
    quad(m,(a[0],h,a[1]),(b[0],k,b[1]),(b[0],k+rise,b[1]),(a[0],h+rise,a[1]),False)


def decks(occupied):
    for i in bridge:
        l=lines[i]
        w=roads[i]['width']/2
        start=12 if i==163 else 20
        end=l.length-start
        for a in np.arange(start,end,3):
            b=min(end,a+3)
            h,k=profile(i,a),profile(i,b)
            def pt(d,o,y):
                x,z=spot(i,d,o)
                return x,y+.004,z
            quad(0,pt(a,-w,h),pt(a,w,h),pt(b,w,k),pt(b,-w,k))
            edge=w+roads[i]['pavement']
            quad(1,pt(a,-edge,h-.9),pt(b,-edge,k-.9),pt(b,edge,k-.9),pt(a,edge,h-.9),False)
            for sign in (-1,1):
                x,y=sign*w,sign*edge
                quad(1,pt(a,x,h),pt(a,x+.12*sign,h+.15),pt(b,x+.12*sign,k+.15),pt(b,x,k))
                quad(1,pt(a,x+.12*sign,h+.15),pt(a,y,h+.15),pt(b,y,k+.15),pt(b,x+.12*sign,k+.15))
                for o,base,top in [(y,-.9,1.25),(y-.18*sign,.15,1.25)]:
                    p,q=spot(i,a,o),spot(i,b,o)
                    wall(p,q,h+base,k+base,top-base)
                    wall(q,p,k+base,h+base,top-base)
                quad(1,pt(a,y,h+1.25),pt(b,y,k+1.25),pt(b,y-.18*sign,k+1.25),pt(a,y-.18*sign,h+1.25))
        for d in np.arange(48,end-25,32):
            for delta in (0,4,-4,8,-8,12,-12):
                p=l.interpolate(d+delta)
                height=profile(i,d+delta)
                if occupied.distance(p)>2.5 and height>2:
                    piers.append((p.x,p.y,height-.9,-8 if p.y>95 else 0))
                    break


def paint():
    for i,(r,l) in enumerate(zip(roads,lines)):
        if r['exists']:
            continue
        a,b=nodes[r['a']]['size'],l.length-nodes[r['b']]['size']
        def point(t,o,y=.022):
            x,z=spot(i,t,o)
            return x,profile(i,t)+y,z
        def stripe(start,end,offset,w,m):
            for u in np.arange(start,end,6 if i in bridge or i==hill else 12):
                v=min(u+(6 if i in bridge or i==hill else 12),end)
                quad(m,point(u,offset(u)-w),point(u,offset(u)+w),point(v,offset(v)+w),point(v,offset(v)-w))
        stripe(a,b,lambda d:0,.075,7)
        for sign in (-1,1):
            stripe(a,b,lambda d:sign*(width(i,d)-.35),.075,6)
            if r['lanes']==2:
                for u in np.arange(a,b-2.99,9):
                    stripe(u,u+3,lambda d:4.5*sign,.09,6)
        for end,side in [(a+1,-1),(b-1,1)]:
            quad(6,point(end-.18,0),point(end+.18,0),point(end+.18,side*(width(i,end)-.45)),
                 point(end-.18,side*(width(i,end)-.45)))
            if r['kind']=='avenue':
                for o in [2.75*side,6.25*side]:
                    t=end-side*9
                    quad(6,point(t,-.16+o),point(t,.16+o),point(t+side*2,o+.16),point(t+side*2,o-.16))
                    emit(6,[point(t+side*1.8,o-.78),point(t+side*1.8,o+.78),point(t+side*3.1,o)])
    for c in data['crossings']:
        i=c['road']
        d=lines[i].project(Point(c['a'][::2]))
        w=roads[i]['width']/2-.4
        for off in np.arange(-w,w-.45,1):
            corners=[(*spot(i,t,o),profile(i,t)+.028) for t,o in
                     [(d-1.2,off),(d+1.2,off),(d+1.2,off+.48),(d-1.2,off+.48)]]
            quad(8,*[(x,y,z) for x,z,y in corners])


def save():
    out=Path(ROOT)/'Art/City/surfaces.bin.gz'
    out.parent.mkdir(exist_ok=True)
    with gzip.GzipFile(str(out),'wb',mtime=0) as stream:
        stream.write(struct.pack('<ii',len(cells),len(piers)))
        stream.write(np.array(piers,dtype='<f4').tobytes())
        for key,verts in sorted(cells.items()):
            stream.write(struct.pack('<4i',*key,len(verts)))
            stream.write(np.array(verts,dtype='<f4').tobytes())
    print('triangles by surface',[sum(len(c)//3 for k,c in cells.items() if k[2]==m) for m in range(9)],
          'pillars',len(piers),'cache',out.stat().st_size)


if __name__=='__main__':
    decks(roadbed())
    paint()
    save()
