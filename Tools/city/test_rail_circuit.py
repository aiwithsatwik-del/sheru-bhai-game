"""Check Sheru City's moving-only elevated railway against the built road and plot data."""
import json,math,re
from pathlib import Path

root=Path(__file__).resolve().parents[2]
text=(root/'Game/Assets/Scripts/City/RailCircuit.cs').read_text()
def value(name):
    return float(re.search(r'\b'+name+r'=(-?[0-9.]+)',text)[1])
x,z,r,y,h=[value(k) for k in ('X','Z','Radius','Centre','Height')]
length=4*(x+z-2*r)+2*math.pi*r
city=json.loads((root/'Game/Assets/Resources/City/city.json').read_text())
plots=json.loads((root/'Art/City/plots.json').read_text())['lots']

def inset(a,b):
    dx=abs(a)-x+r
    dz=abs(b-y)-z+r
    return r-math.hypot(max(dx,0),max(dz,0))-min(max(dx,dz),0)

margin=min(inset(b['x'],b['z'])-math.hypot(b['width'],b['depth'])/2 for b in plots)
assert margin>3,margin
clearance=float('inf')
crossings=0
road=float('inf')
for item in city['roads']:
    p=list(zip(*[iter(item['points'])]*3))
    for a,b in zip(p,p[1:]):
        if item['name']!='Lighthouse Bridge':
            road=min(road,inset(*a[::2])-item['width']/2,inset(*b[::2])-item['width']/2)
        elif (a[2]>y+z)!=(b[2]>y+z):
            t=(y+z-a[2])/(b[2]-a[2])
            deck=a[1]+(b[1]-a[1])*t
            centre=a[0]+(b[0]-a[0])*t
            assert min(abs(centre-c) for c in (320,640))<.1
            clearance=min(clearance,h-1.44-deck)
            crossings+=1
assert road>4 and clearance>6 and crossings==2
print(f'{length:.2f} m, {length/value("Speed"):.2f} s, {len(plots)} lots, plot margin {margin:.2f} m, road margin {road:.2f} m, bridge headroom {clearance:.2f} m')
