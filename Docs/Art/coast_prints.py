"""Coast Cafe menu printing and decorative tiles on the shared town picture sheet."""
import os,json
from pathlib import Path
from math import sin,cos,pi
from PIL import Image, ImageDraw, ImageFont
import numpy as np

root=Path(__file__).resolve().parents[2]
font=Path(os.environ.get("SHERU_SYNC",root))/"Game/Assets/UI/Fonts/BarlowCondensed-SemiBold.ttf"
out=root/"Art/Textures/town"
out.mkdir(exist_ok=True,parents=True)
atlas=Image.new("RGB",(2048,2048),"#e9daba")
d=ImageDraw.Draw(atlas)
registry={}
cream="#fff1cd"
gold="#f2ba5e"
teal="#09585c"
ink="#102f31"
coral="#e95135"

def tile(name,x,y,w,h,c):
    registry[name]=dict(left=x,top=y,width=w,height=h)
    d.rectangle([x-5,y-5,x+w+4,y+h+4],fill=c)

def type_at(x,y,words,size,col,anchor="mm"):
    d.text((x,y),words,fill=col,font=ImageFont.truetype(str(font),size),anchor=anchor)

def blossom(x,y,r):
    for a in np.arange(6)*pi/3:
        u=x+r*.68*cos(a)
        v=y+r*.68*sin(a)
        q=r*.36
        d.ellipse((u-q,v-q,u+q,v+q),fill=cream)
    d.ellipse((x-r*.42,y-r*.42,x+r*.42,y+r*.42),fill=gold)

menus=[("CHAI & COFFEE",[("Masala chai",20),("Ginger chai",20),("Filter coffee",30),("Cold coffee",60)]),
       ("SNACKS",[("Samosa",15),("Masala dosa",50),("Vada",20),("Pakora",40)]),
       ("SWEETS",[("Laddu",15),("Jalebi",20),("Kaju katli",40),("Mysore pak",25)])]
for k,(title,rows) in enumerate(menus):
    x=k*512+8
    tile("menu_"+str(k),x,8,496,360,ink)
    for b in (7,12):
        d.rounded_rectangle((x+b,8+b,x+495-b,367-b),radius=14,outline=gold,width=1)
    for i in (-1,1):
        blossom(x+248+i*197,53,13)
        d.line((x+51,91,x+445,91),fill=gold,width=2)
    type_at(x+248,54,title,52,gold)
    for j,(n,p) in enumerate(rows):
        y=127+j*57
        type_at(x+43,y,n,41,cream,"lm")
        type_at(x+452,y,str(p),42,gold,"rm")
        for u in range(274,391,10):
            d.ellipse((x+u,y+7,x+u+1,y+8),fill=cream)

for i,name in enumerate("LADDU|BARFI|JALEBI|PISTA|GULAB JAMUN|MYSORE PAK|KAJU KATLI|PEDA|MOTICHOOR|CHUM CHUM".split("|")):
    x=8+304*(i%5)
    y=384+84*(i//5)
    tile("label_"+str(i),x,y,288,68,cream)
    d.rounded_rectangle((x+4,y+4,x+283,y+63),radius=7,outline=teal,width=2)
    type_at(x+144,y+32,name,38,ink)

for k,title in enumerate(("MASALA CHAI","COAST SWEETS")):
    x=1544
    y=8+416*k
    tile(("chai","sweets")[k],x,y,496,400,teal if k==0 else "#913424")
    d.rounded_rectangle((x+14,y+14,x+482,y+386),radius=25,outline=gold,width=3)
    type_at(x+248,y+62,title,62,cream)
    d.ellipse((x+83,y+254,x+414,y+302),fill=gold)
    if k==0:
        d.ellipse((x+291,y+167,x+401,y+248),outline=cream,width=20)
        d.chord((x+132,y+71,x+349,y+276),0,180,fill=cream)
        d.ellipse((x+132,y+151,x+349,y+191),fill=cream)
        d.ellipse((x+144,y+160,x+336,y+184),fill="#ac4924")
        for a in [209,239,269]:
            d.line([(x+a+5*sin(h*.12),y+154-h) for h in range(47)],fill=gold,width=3)
        blossom(x+242,y+225,16)
    else:
        for a in range(3):
            for b in range(4-a):
                cx,cy=x+144+70*b+35*a,y+242-a*54
                d.ellipse((cx-37,cy-37,cx+37,cy+37),fill="#ef9333",outline=gold,width=3)
                d.ellipse((cx-21,cy-18,cx-11,cy-7),fill=cream)
    type_at(x+248,y+339,("CARDAMOM   /   FRESH GINGER","MADE HERE   /   EVERY MORNING")[k],27,cream)
    for a in (56,440):
        blossom(x+a,y+186,19)

tile("fish",8,560,480,480,cream)
for n in [7,31,38]:
    d.rectangle((8+n,560+n,487-n,1039-n),outline=teal,width=3)
for n in range(11):
    for v in (20,459):
        blossom(8+v,560+n*40+40,8)
        blossom(8+n*40+40,560+v,8)
for j in range(3):
    y=685+j*114
    def point(x,v):
        return (248+(x-248)*(-1 if j==1 else 1),y+v)
    d.polygon([point(337,0),point(415,-43),point(406,0),point(418,43)],fill=teal)
    for s,c in [(-1,teal),(1,"#7ab5aa")]:
        d.polygon([point(77+i*14,s*46*sin(i*pi/20)) for i in range(21)],fill=c)
    d.line([point(77+i*14,-8*sin(i*pi/20)) for i in range(21)],fill=gold,width=4)
    for u in range(9):
        a=146+u*19
        d.line([point(a,-14),point(a+12,-26)],fill=cream,width=3)
    cx,cy=point(119,-7)
    d.ellipse((cx-6,cy-6,cx+6,cy+6),fill=ink,outline=cream)
for j in range(1,4):
    d.line((8+j*120,560,8+j*120,1039),fill="#c7b999",width=2)
    d.line((8,560+120*j,487,560+120*j),fill="#c7b999",width=2)

tile("cane",504,560,504,480,"#56301a")
for j in range(15):
    for i in range(14):
        x,y=504+i*36,560+j*32
        for a,b,c,e in [(0,0,35,31),(0,31,35,0),(0,16,35,16),(18,0,18,31)]:
            for delta,col in [(8,"#6e371c"),(6,"#c68642"),(2,"#ebaf62")]:
                d.line((x+a,y+b,x+c,y+e),fill=col,width=delta)

tile("fresh",1024,560,488,280,ink)
type_at(1268,635,"FRESH TODAY",68,gold)
type_at(1268,714,"Masala chai  +  warm jalebi",38,cream)
type_at(1268,779,"COAST CAFE",27,gold)
for a in [1088,1449]:
    blossom(a,775,17)
rng=np.random.default_rng(8123)
paper=np.asarray(atlas).astype(float)
paper[:1045]+=rng.normal(0,1.6,(1045,2048,1))
Image.fromarray(np.clip(paper,0,255).astype("uint8")).save(out/"town_pictures_basecolor.png")
(out/"town_pictures.json").write_text(json.dumps(registry,indent=2)+"\n")

