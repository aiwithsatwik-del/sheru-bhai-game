"""Run from anywhere with the plan_city dependencies plus Pillow. All dimensions in metres."""
import json
import math
from pathlib import Path
from itertools import combinations
import networkx as nx
from shapely import set_precision
from shapely.geometry import LineString, Point, box
from shapely.ops import substring
from plan_city import OUT, ROOT, KINDS, rounded

CITY = json.loads(Path(OUT).read_text())
AREAS = {
    'Sheru City': (-960,-1210,960,450), 'Crown City': (-1300,-3700,1300,-1700),
    'Palm Suburbs': (-3400,-3300,-1400,-900), 'Fishing Coast': (-4300,-700,-1300,300),
    'Sheru Airport': (1700,-1530,4300,-500), 'Port and factories': (1500,-2570,3300,-1700),
    'Rice Country': (-4300,-5200,-1500,-3400), 'Lion Lake': (-1200,-5400,1100,-4000),
    'Red Canyon': (1300,-5800,4300,-3000), 'Army base': (2600,-7400,4100,-6000),
    'Eastern Hills': (-4500,-8000,2400,-5800)}
GATES = (7,6,5,25)
RUNWAYS = {'Sheru International': (2970,-830,1800,70), 'Base strip': (3370,-6570,930,42)}
PLOTS = {
    'mark_crown_tower': (230,-2560,120,115), 'mark_airport_tower': (1900,-1080,50,50),
    'mark_lighthouse': (-3790,40,60,60), 'mark_radar': (2850,-6830,70,70),
    'mark_rock_arch': (3140,-4500,120,72), 'mark_gopuram': (-1610,-7510,90,90),
    'Capital stadium': (-870,-2630,240,180), 'Palm gym': (-2380,-1680,70,65),
    'School': (-1800,-2660,100,78), 'Container yard': (2250,-1850,210,160),
    'Airport terminal': (2910,-1090,450,130), 'Campsite': (600,-5180,120,86),
    'Power plant': (2960,-2500,180,180), 'Waterfall': (-3180,-6240,110,95),
    'Island lodge': (-240,-4630,80,70)}
POLICE = {'Crown City': (819,-2360), 'Palm Suburbs': (-2818,-2130),
          'Port and factories': (2618,-2320), 'Red Canyon': (3518,-3990),
          'Rice Country': (-2588,-4420)}
# Stations are projected onto the actual track. A single closed alignment with tangent circular arcs.
TRACK = [(0,-1200),(2230,-1200),(3380,-1360),(3140,-2320),(1730,-2110),
         (1030,-2450),(895,-3320),(1380,-4710),(850,-5700),(-1160,-5960),
         (-3190,-5510),(-3880,-4510),(-3490,-3300),(-3020,-1260),(-1410,-1040),
         (-935,-1200),(0,-1200)]
STOPS = {'Sheru City': (315,-1200), 'Airport': (2480,-1200), 'Port': (2020,-2160),
         'Crown City': (1050,-2590), 'Lion Lake': (1050,-4800), 'Rice Country': (-3650,-4270)}
TYPES = dict(KINDS, country=(8,1,65,1), dirt=(6,1,35,0))
ROUTES = []


def road(name, kind, *points, r=90):
    ROUTES.append((name,kind,set_precision(rounded(points,r,17).simplify(.08) if r else LineString(points),.001)))


def routes():
    road('Seaboard Ring','highway',(0,-1520),(4100,-1520),(4100,-7200),
         (-4100,-7200),(-4100,-1520),(0,-1520),r=410)
    road('Crown Express','highway',(0,-1150),(0,-3470),(-1340,-3890),(-1340,-7200),r=220)
    road('Granary Express','highway',(-4100,-3060),(4100,-3060))
    road('Airport Parkway','avenue',(900,-520),(1600,-520),(1600,-3060),r=255)
    road('Palm Causeway','avenue',(-900,-520),(-1600,-520),(-1600,-3060),r=0)
    road('Harbour Gate','avenue',(640,-1150),(640,-1520))
    road('Fisheries Road','coast',(-1600,-520),(-2800,-520),(-3910,-220),
         (-4220,-480),(-3870,-980),(-3450,-1520),r=0)
    road('Coconut Lane','dirt',(-2800,-520),(-2790,-170),(-2050,-30),(-1600,-520))
    road('Taxiway Drive','street',(1600,-1330),(3630,-1330),(3630,-1520))
    for z,name in [(-2380,'Regent'),(-2810,'Mint')]:
        road(name+' Avenue','avenue',(-1600,z),(1600,z))
    for x,name in [(-560,'Diamond'),(800,'Civic')]:
        road(name+' Street','street',(x,-1520),(x,-3060))
    road('Central Park Road','street',(-1600,-3060),(-1600,-3530),(-530,-3530),
         (0,-3470),(1020,-3530),(1250,-3060),r=0)
    for x,name in [(-2800,'Palm'),(-2110,'Mango')]:
        road(name+' Street','street',(x,-1520),(x,-3060))
    for z,name in [(-2190,'School'),]:
        road(name+' Walk','street',(-2800,z),(-1600,z))
    road('Canal Lane','lane',(-2800,-520),(-2800,-1520))
    road('Shipbreakers Way','avenue',(1600,-2010),(3500,-2010),(3500,-3060),r=0)
    road('Foundry Street','street',(1600,-2660),(3500,-2660))
    road('Crane Road','street',(2600,-1520),(2600,-3060))
    road('Dry Dock','country',(3500,-2010),(4100,-2010))
    road('Marsh Road','country',(-4100,-3770),(-3370,-3610),(-2570,-3850),(-2030,-3670),(-1600,-3530),r=0)
    road('Irrigation Road','country',(-4100,-5000),(-3520,-4760),(-2570,-4980),
         (-2040,-4700),(-1340,-4700),r=0)
    road('Rice Road','country',(-2570,-3060),(-2570,-5430),(-1340,-5430),r=0)
    road('Windmill Trail','dirt',(-3370,-3610),(-3460,-4100),(-3190,-4420),(-3520,-4760),r=0)
    road('Lion Dam','country',(-1340,-4150),(1270,-4070),(1700,-3900),(1700,-3060),r=0)
    road('South Shore','country',(-1340,-5220),(-480,-5570),(1320,-5410),(1700,-5000),(1700,-3900),r=0)
    road('Arch Road','country',(1700,-3900),(2510,-3700),(3500,-3840),(4100,-3720),r=0)
    road('Canyon Drive','country',(1700,-5000),(2380,-5340),(3500,-5000),(4100,-5150),r=0)
    road('Town Road','street',(3500,-3060),(3500,-5000))
    road('Red Trail','dirt',(2510,-3700),(2280,-4350),(2720,-4680),(2380,-5340))
    road('Garrison Road','country',(2380,-5340),(2430,-5880),(3050,-6040),
         (3930,-6040),(4100,-5790),r=0)
    road('Parade Road','country',(2430,-5880),(2460,-7200),r=0)
    road('Temple Ascent','hill',(-3500,-7200),(-3470,-6600),(-2440,-6590),(-2320,-6440),
         (-2460,-6290),(-2820,-6280),(-2960,-6130),(-2800,-6000),(-2110,-6010),
         (-1870,-6410),(-2050,-6740),(-1990,-7200),r=120)
    road('Forest Pass','hill',(-1990,-7200),(-1920,-7660),(-50,-7810),(1510,-7620),(1610,-7200))
    road('Cedar Trail','dirt',(-4100,-5880),(-3360,-5380),(-2570,-5430))


def xyz(p,y=0):
    return [round(float(p[0]),3),round(y,3),round(float(p[1]),3)]


def network():
    # Split once at every actual intersection, including a link meeting an existing vertex.
    ids = {tuple(CITY['junctions'][i]['at'][::2]):i for i in GATES}
    cuts = [{0,line.length} for _,_,line in ROUTES]
    for (i,(_,_,a)),(j,(_,_,b)) in combinations(enumerate(ROUTES),2):
        cross = a.intersection(b)
        if cross.is_empty:
            continue
        for p in getattr(cross,'geoms',[cross]):
            assert p.geom_type=='Point', (i,j,p)
            cuts[i].add(a.project(p))
            cuts[j].add(b.project(p))
    roads, nodes = [], []
    g = nx.Graph()
    for (name,k,line),dist in zip(ROUTES,cuts):
        if name in ('Coconut Lane','Temple Ascent','Forest Pass'):
            dist.add(line.length*.5)
        order = sorted(dist)
        for u,v in zip(order,order[1:]):
            if v-u < .001:
                continue
            path = substring(line,u,v)
            ends = []
            for p in [path.coords[0],path.coords[-1]]:
                key = tuple(xyz(p)[::2])
                if key not in ids:
                    ids[key] = len(CITY['junctions'])+len(nodes)
                    nodes.append(dict(id=ids[key],at=xyz(key)))
                ends.append(ids[key])
            a,b = ends
            assert a!=b and not g.has_edge(a,b) and path.length>35,(name,a,b,path.length)
            g.add_edge(a,b)
            w,lanes,speed,pavement = TYPES[k]
            points = []
            for x,z in path.coords:
                # The ascent returns to grade at both ends, independent of terrain noise.
                along = line.project(Point(x,z))/line.length
                y = (55 if name=='Temple Ascent' else 45 if name=='Forest Pass' else 0)*math.sin(math.pi*along)**2
                points.extend(xyz((x,z),y))
            roads.append(dict(id=len(CITY['roads'])+len(roads),name=name,kind=k,a=a,b=b,width=w,
                              lanes=lanes,speed=speed,pavement=pavement,bridge=name=='Lion Dam',
                              exists=False,length=round(path.length,2),points=points))
    for j in nodes:
        arms = g.degree[j['id']]
        j.update(arms=arms,kind='signal' if arms>2 else 'merge',size=16 if arms>2 else 11)
    for r in CITY['roads']:
        g.add_edge(r['a'],r['b'])
    assert nx.is_connected(g) and not list(nx.bridges(g)), [j for j in nodes if g.degree[j['id']]==1]
    return nodes,roads

def poly(r):
    return LineString(list(zip(r['points'][::3],r['points'][2::3])))


def railways(roads):
    track = rounded(TRACK,445,15)
    assert track.is_ring
    gates = {'Irrigation Road','Marsh Road','Canal Lane','South Shore'}
    bridges, levels = [], []
    for road in roads:
        cross = track.intersection(poly(road))
        for p in getattr(cross,'geoms',[cross]):
            if p.is_empty:
                continue
            barrier = road['name'] in gates
            d = track.project(p)
            if barrier:
                levels.append(d)
            bridges.append(dict(road=road['id'],along=round(d,2),barrier=barrier,at=xyz(p.coords[0])))
    assert len(levels)==4
    def elevation(d):
        return min(9,max(0,(min(abs(d-x) for x in levels)-20)*.023))
    for b in bridges:
        b['at'][1] = round(elevation(b['along']),3)
        assert b['barrier'] or b['at'][1]>=7,b
    pts,dist = [],0
    for p in track.coords:
        if pts:
            dist += math.dist(last,p)
        pts.extend(xyz(p,elevation(dist)))
        last=p
    stations=[]
    for name,pos in STOPS.items():
        d=track.project(Point(pos))
        stations.append(dict(name=name,along=round(d,2),at=xyz(track.interpolate(d).coords[0],elevation(d))))
    return dict(name='Coastal Link',points=pts,length=round(track.length,2),stops=stations,bridges=bridges)


def grade(r):
    pts=r['points']
    return max(abs(y-v)/math.hypot(x-u,z-w) for (x,y,z),(u,v,w) in
               zip(zip(*[pts[i::3] for i in range(3)]),zip(*[pts[3+i::3] for i in range(3)])))


def shape(x,z):
    # A continuous field keeps every approach attached to its original node.
    # Pin the shipped city and the two runway clear zones.
    from math import sin,cos,exp
    def hump(a,b,u,v):
        return exp(-((x-a)/u)**2-((z-b)/v)**2)
    def ramp(t):
        t=min(1,max(0,t))
        return t*t*(3-2*t)
    f=ramp(max(abs(x)-960,-1210-z)/530)
    airport=ramp((x-1400)/600)*ramp((z+1980)/660)
    army=ramp((x-2140)/700)*ramp((-z-5400)/990)
    f*=1-.92*max(airport,army)
    dx=(105*sin(z/370+x/600)+67*sin(z/237-x/510)+73*cos(x/414+z/547))
    dz=125*sin(x/497-z/740)+67*cos(x/302+z/590)+60*sin(z/299-x/359)
    dx+=790*hump(-4150,-2270,1360,955)+1120*hump(-4100,-7200,1640,1570)
    dx-=565*hump(4200,-3550,1220,1590)+790*hump(4100,-5630,1280,940)
    dz+=950*hump(-270,-7150,1350,1670)-410*hump(-2300,-1780,920,790)
    dz-=300*hump(1450,-3810,1450,1130)
    return x+dx*f,z+dz*f


def meander(nodes,roads):
    for j in nodes:
        j['at']=xyz(shape(*j['at'][::2]))
    for r in roads:
        p=r['points']
        out=[]
        for i in range(0,len(p)-3,3):
            x,y,z,u,v,w=p[i:i+6]
            count=math.ceil(math.hypot(u-x,w-z)/42)
            for k in range(count):
                t=k/count
                out.extend(xyz(shape(x+t*(u-x),z+t*(w-z)),y+t*(v-y)))
        out.extend(xyz(shape(p[-3],p[-1]),p[-2]))
        r.update(points=out)
        r['length']=round(poly(r).length,2)


def main():
    ROUTES.clear()
    routes()
    nodes,roads=network()
    meander(nodes,roads)
    rails=railways(roads)
    radius=[]
    p=list(poly(rails).coords)
    for a,b,c in zip(p,p[1:],p[2:]):
        twice=abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
        if twice>1e-5:
            radius.append(math.dist(a,b)*math.dist(b,c)*math.dist(c,a)/(2*twice))
    assert min(radius)>=250 and grade(rails)<.025
    assert max(map(grade,roads))<.1,max((grade(r),r['name']) for r in roads)
    for a,b in combinations(AREAS.values(),2):
        assert box(*a).intersection(box(*b)).area==0,(a,b)
    parcels = []
    sites={k:(*shape(x,z),w,h) for k,(x,z,w,h) in PLOTS.items()}
    for name,(x,z,w,h) in {**RUNWAYS,**sites}.items():
        lot=box(x-w/2,z-h/2,x+w/2,z+h/2)
        assert lot.distance(poly(rails))>6 and all(lot.disjoint(b) for b in parcels),name
        for road in roads:
            assert lot.distance(poly(road))>road['width']/2+road['pavement'],(name,road['name'])
        parcels.append(lot)
    for a,b in combinations(roads,2):
        if not {a['a'],a['b']} & {b['a'],b['b']}:
            assert poly(a).distance(poly(b))>(a['width']+b['width'])/2,(a['name'],b['name'])
    for a in roads:
        assert poly(a).is_simple and box(-4500,-8000,4500,1000).covers(poly(a)),(a['name'],poly(a).bounds)
        for b in CITY['roads']:
            if not {a['a'],a['b']} & {b['a'],b['b']}:
                assert poly(a).distance(poly(b))>(a['width']+b['width'])/2,(a['name'],b['name'])
    for k,v in AREAS.items():
        assert sum(box(*v).intersects(poly(r)) for r in CITY['roads']+roads)>=2,k
    def plots(src):
        return [dict(name=n,x=x,z=z,wide=w,deep=h) for n,(x,z,w,h) in src.items()]
    police=[dict(id=i+len(CITY['stations']),district=k,at=xyz(shape(*p)),turn=90 if p[0]<0 else -90)
            for i,(k,p) in enumerate(POLICE.items())]
    world=dict(version=1,junctions=nodes,roads=roads,walks=[],blocks=[],crossings=[],stations=police,
               places=plots(sites),citySites=[dict(name='mark_lion_statue',x=0,z=-500,wide=12,deep=12)],
               connections=list(GATES),rails=[rails],runways=plots(RUNWAYS),
               districts=[dict(name=k,bounds=v) for k,v in AREAS.items()])
    total=sum(r['length'] for r in CITY['roads']+roads)/1000
    ring=sum(r['length'] for r in roads if r['name']=='Seaboard Ring')/1000
    Path(OUT).with_name('world.json').write_text(json.dumps(world,indent=1)+'\n',encoding='utf8',newline='\n')
    from atlas import draw
    if '--check' not in __import__('sys').argv:
        draw(world,total,CITY,ROOT)
    print(f"PASS {total:.2f} km / ring {ring:.2f} km / rail {rails['length']/1000:.2f} km / "
          f"grades {max(map(grade,roads)):.2%}, {grade(rails):.2%} / radius {min(radius):.1f} m / "
          f"{len(nodes)} new junctions / {len(roads)} new roads / {len(rails['bridges'])} rail intersections")


if __name__=='__main__':
    main()
