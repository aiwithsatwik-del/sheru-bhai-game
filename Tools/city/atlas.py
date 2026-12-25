"""Cartographic plate for plan_world. Relief, unbuilt streetscape textures and offshore islets are illustrative."""
from pathlib import Path
import math
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from matplotlib import font_manager

W,H=2400,2840
S=.224
CX,CZ=1200,630
def xy(x,z):
    return round(CX+x*S), round(CZ-z*S)


def relief(rng,world):
    w,h=W//2,H//2
    z,x=np.mgrid[0:h,0:w].astype('f')
    x=(x*2-CX)/S
    z=(CZ-z*2)/S

    def noise(n):
        a=Image.fromarray(rng.standard_normal((n,n),dtype='f'))
        return np.array(a.resize((w,h),Image.Resampling.BICUBIC))
    n1,n2,n3,n4,n5,n6,n7=[noise(k) for k in [8,20,45,99,231,470,1050]]
    rough=n1+n2*.56+n3*.29+n4*.19+n5*.11+n6*.07+n7*.035
    coast=[(-4370,-30),(-3720,235),(-3490,185),(-3160,-205),(-2700,335),(-2090,243),
           (-1730,470),(-1450,-120),(-1090,-416),(-925,97),(-320,104),(306,104),(750,125),
           (1100,-430),(1470,-580),(1710,-350),(2150,-580),(2370,-190),(2870,-125),
           (3510,-430),(3790,-220),(4170,-590),(3990,-1160),(4360,-1520),(4020,-1880),
           (3480,-2220),(3210,-2530),(4020,-2820),(3710,-3290),(4170,-3830),
           (4510,-3980),(4400,-4660),(3940,-4830),(3480,-5150),(3800,-5680),
           (3310,-5910),(4190,-6140),(4180,-6550),(4380,-6880),(4060,-7500),
           (2890,-7430),(2250,-7860),(1550,-8090),(1140,-7710),(780,-7430),
           (450,-7110),(46,-7730),(-365,-8340),(-942,-7960),(-1330,-8130),
           (-1910,-7830),(-2390,-7290),(-3170,-7620),(-3540,-7210),(-3200,-6910),
           (-3490,-6020),(-4030,-5850),(-3830,-5370),(-4420,-4880),(-4240,-3920),
           (-4510,-3740),(-3980,-3310),(-3730,-3040),(-3260,-2680),(-3610,-2030),
           (-3480,-1630),(-3840,-1820),(-4140,-1380),(-3970,-1030),(-4390,-550)]
    lake=[(-1090,-4180),(-425,-4180),(70,-4375),(590,-4180),(800,-4360),(630,-4760),
          (850,-5050),(310,-5020),(50,-5260),(-250,-5040),(-335,-5280),(-700,-4840),(-1160,-4820),
          (-965,-4510)]
    area=Image.new('L',(w,h))
    d=ImageDraw.Draw(area)
    def polygon(ps,c):
        d.polygon([(a/2,b/2) for a,b in [xy(*p) for p in ps]],c)
    polygon(coast,255)
    # Preserve land along projected rights of way. Tide channels are spanned separately.
    def protect(ps,width):
        d.line([(a/2,b/2) for a,b in [xy(*p) for p in ps]],255,width,joint='curve')
    for r in world['roads']+world['rails']:
        protect(zip(r['points'][::3],r['points'][2::3]),28)
    for p in world['places']+world['stations']+world['runways']:
        u,v=p['at'][::2] if 'at' in p else (p['x'],p['z'])
        protect([(u-p.get('wide',0)/2-47,v),(u+p.get('wide',0)/2+47,v)],45)
    from plan_world import shape
    polygon([shape(x,z) for x,z in lake],0)
    for a,b,u,v in [(489,380,171,91),(*shape(-238,-4630),150,102),(-3180,636,388,138),
                    (-3990,1000,222,119),(3570,535,389,175),(3110,450,165,91),(-3540,-8050,260,160),
                    (-2870,-8280,293,187),(145,-8790,235,136),(620,-8830,100,100),(-4650,-7240,170,300)]:
        d.ellipse(((a-u)*S/2+CX/2,CZ/2-(b+v)*S/2,(a+u)*S/2+CX/2,CZ/2-(b-v)*S/2),255)
    for _ in range(133):
        a,b=rng.choice([(-3440,680),(3430,521),(-3260,-8200),(490,-8620),(-4490,-1230),(4600,-3650)])
        u,v=rng.normal(a,490),rng.normal(b,238)
        i,j=xy(u,v)
        radius=rng.uniform(3,23)
        d.ellipse((i/2-radius,j/2-radius*.58,i/2+radius,j/2+radius*.58),255)
    def blur(n):
        return np.asarray(area.filter(ImageFilter.GaussianBlur(n)),dtype='f')/255
    bank=blur(6)*.65+blur(2)*.24+blur(21)*.11
    delta=bank+(n3*.07+n4*.06+n5*.06+n6*.035+n7*.02)
    outer=blur(56)
    sea=np.zeros((h,w,3),dtype='f')
    depth=np.clip(.25*n1+.2*n2+.15*n3+.1*n5+outer*2.1,0,1)
    for i,(a,b) in enumerate([(6,42),(135,206),(166,205)]):
        sea[:,:,i]=a+(b-a)*depth+6*rough+3*n7
    def hill(u,v,rx,rz):
        return np.exp(-((x-u)/rx)**2-((z-v)/rz)**2)
    ridge=hill(-2050,-6720,2450,1300)+hill(1320,-7150,1450,1250)+hill(-3600,-2500,800,1650)*.55
    canyon=hill(2810,-4500,1370,1580)
    rice=hill(-2860,-4340,1600,980)
    forest=hill(-2210,-6610,3400,1400)
    texture=(n3+.5*n4+.22*n5+.09*n6+.04*n7)
    height=(.23+ridge*2.4+canyon)*(.45*rough-.67*np.abs(texture))+ridge*3.6
    dz,dx=np.gradient(height)
    shade=np.clip((dx+dz)*82,-70,70)+texture*8+n7*9
    rgb=np.zeros_like(sea)
    for i,(base,f,arid,paddy) in enumerate([(92,-42,98,47),(133,-29,0,20),(86,-15,-3,-22)]):
        rgb[:,:,i]=base+f*forest+arid*canyon+paddy*rice+shade+rough*8
    rgb[delta<.57]=[242,222,166]
    rgb[delta<.50]=[199,245,225]
    rgb[delta<.445]=[88,204,205]
    rgb[delta<.37]=sea[delta<.37]
    img=Image.fromarray(np.clip(rgb,0,255).astype('uint8')).resize((W,H),Image.Resampling.BICUBIC)
    return img


def draw(world,total,city,root):
    from plan_world import shape
    rng=np.random.default_rng(330)
    img=relief(rng,world)
    d=ImageDraw.Draw(img,'RGBA')
    white='#fffdf0'
    dark='#183d42'
    def font(n,b=True):
        return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(
            family='DejaVu Sans',weight='bold' if b else 'normal')),n)
    def txt(at,s,n=26,c=white,align='mm',rim=0,b=True):
        d.text(at,s,font=font(n,b),fill=c,anchor=align,stroke_width=rim,stroke_fill=dark)
    def dot(at,r,c,edge=dark,width=2):
        x,y=at
        d.ellipse((x-r,y-r,x+r,y+r),c,edge,width)
    def line(points,c,w):
        d.line([xy(*v) for v in points],c,w,joint='curve')
    def rect(x,z,w,h,c,edge=None):
        d.rectangle((xy(x-w/2,z+h/2),xy(x+w/2,z-h/2)),c,edge,2)
    # Rice parcels, canals and the mountain watershed.
    for _ in range(730):
        x,z=rng.normal(-2870,650),rng.normal(-4360,490)
        if -3980<x<-1580 and -5290<z<-3330:
            rect(x,z,rng.uniform(50,250),rng.uniform(38,155),
                 (int(rng.integers(97,183)),int(rng.integers(136,181)),72,150),(230,219,133,90))
    for river in [[(-3280,-6000),(-2910,-5170),(-2940,-4420),(-3670,-3750),(-3580,-2870),(-3690,-2820)],
                  [(-880,-6890),(-460,-5930),(-580,-4650)],[(640,-4600),(1330,-4840),(2310,-4100),
                  (2880,-3380),(3760,-3010),(3800,-2790)]]:
        pts=[]
        for (x,z),(u,v) in zip(river,river[1:]):
            for i in range(55):
                t=i/55
                pts.append((x+t*(u-x)+math.sin(t*16)*42,z+t*(v-z)+math.sin(t*12)*35))
        line(pts,'#b6cba9',9)
        line(pts,'#3db5bd',6)
    def neighbourhood(a,b):
        if abs(a)<905 and -1110<b<101:return a,b
        return a+89*math.sin(b/185+a/317)+27*math.cos(b/80),b+92*math.sin(a/305-b/207)
    # Cartographic hatching of urban land types, distinct from surveyed centre lines.
    for x,z,rx,rz,density in [(0,-480,850,562,.92),(10,-2580,1320,985,.93),
                               (-2340,-2080,890,920,.67),(2340,-2160,803,550,.78),
                               (3020,-4030,520,480,.5),(-2750,-530,850,240,.48),
                               (3310,-6690,572,422,.4)]+[(u,v,247,196,.73) for u,v in
                               [(-3300,-3720),(-2650,-3810),(-3470,-4790),(-2500,-4910),(-2030,-4560)]]:
        for u in range(x-rx,x+rx,89):
            for v in range(z-rz,z+rz,68):
                distance=((u-x)/rx)**2+((v-z)/rz)**2
                if distance>1+rng.uniform(-.13,.27) or rng.random()>density:continue
                if abs(u)<246 and -215<v<85:continue
                g=int(rng.integers(99,149))
                u1,v1=neighbourhood(u,v)
                rect(u1,v1,80,61,(g,g+6,g+6,207),(189,192,168,171))
                for i in range(6):
                    a,b=neighbourhood(u+(i%3-1)*26,v+(i//3-.5)*27)
                    rect(a-5,b-6,20,21,(35,56,59,134))
                    col=int(rng.integers(135,225))
                    rect(a,b,20,21,(col,col-int(rng.integers(0,43)),col-19,238))
    rect(0,-42,300,152,'#6c9b65')
    rect(0,-2,67,44,'#efdfb2')
    for p in world['runways']:
        x,z,w,h=[p[k] for k in ('x','z','wide','deep')]
        rect(x,z,w+145,h*3,'#879181')
        rect(x,z,w,h,'#495963',white)
        for u in range(int(x-w/2),int(x+w/2),70):
            rect(u,z,30,5,white)
        rect(x,z+h,w*.9,15,'#647477')
    for i in range(-4500,4501,500):
        line([(i,2110),(i,-9050)],(255,255,255,48),2)
        line([(-5060,i-3500),(5060,i-3500)],(255,255,255,48),2)
    for i in range(9):
        txt(xy(-4000+i*1000,1170),chr(65+i),20)
        txt(xy(-5130,500-i*1000),str(i+1),20)
    for r in sorted(city['roads']+world['roads'],key=lambda a:(a['bridge'],a['kind']=='highway')):
        pts=list(zip(r['points'][::3],r['points'][2::3]))
        major=r['kind']=='highway'
        width=9 if major else 6 if r['kind']=='avenue' else 3 if r['kind']=='dirt' else 4
        line(pts,(24,44,51,185),width+4)
        line(pts,'#ffcf75' if major else '#ecd4ab' if r['kind']=='dirt' else white,width)
        if major:line(pts,'#bd894d',1)
    track=world['rails'][0]
    pts=list(zip(track['points'][::3],track['points'][2::3]))
    line(pts,'#263c4b',8)
    from shapely.geometry import LineString
    align=LineString(pts)
    for i in range(0,int(align.length),54):
        line([align.interpolate(t).coords[0] for t in (i,i+25)],white,4)
    for p in world['places']+world['citySites']:
        x,z=p['x'],p['z']
        rect(x,z,p['wide'],p['deep'],'#f8dec0','#975834')
        d.regular_polygon((*xy(x,z),10),4,0,'#ff8252',white,width=2)
    for p in world['stations']+city['stations']:
        dot(xy(*p['at'][::2]),8,'#215aa5',white)
    for p in track['stops']:
        dot(xy(*p['at'][::2]),15,'#233c46',white,3)
        dot(xy(*p['at'][::2]),6,'#ff9665',None)
    for b in track['bridges']:
        if b['barrier']: dot(xy(*b['at'][::2]),9,'#fb7647',white,2)
    for i in world['connections']:
        dot(xy(*city['junctions'][i]['at'][::2]),8,white,dark)
    for x,z,t,n in [(0,340,'SHERU CITY',52),(-190,-2000,'CROWN CITY',51),
           (-2440,-1340,'PALM SUBURBS',36),(-2480,335,'FISHING COAST',35),
           (2870,-510,'SHERU AIRPORT',33),(2390,-1800,'PORT DISTRICT',32),
           (-2730,-4110,'RICE COUNTRY',39),(*shape(-180,-4680),'LION LAKE',32),
           (2500,-4220,'RED CANYON',39),(3360,-6290,'ARMY BASE',31),(-605,-6550,'EASTERN HILLS',49)]:
        txt(xy(x,z),t,n,white,'mm',4)
    for x,z,t in [(-680,-880,'Temple Hill'),(-145,-513,'Lion Circle'),(1078,160,'Lighthouse Bridge'),

                  (*shape(240,-3980),'Lion Dam'),(-2800,-3270,'Granary Express'),
                  (3090,-7040,'Seaboard Ring'),(2480,-2450,'Container yard'),(2120,-972,'Terminal'),
                  (-3170,-5630,'Windmill Trail'),(1440,-3800,'Arch Road'),(-220,-7510,'Forest Pass')]:
        txt(xy(x,z),t,22,white,'mm',3,False)
    for p in world['places']:
        t={'Palm gym':'Gym','Capital stadium':'Stadium','mark_crown_tower':'Crown Tower',
           'mark_rock_arch':'Rock arch','mark_gopuram':'Hill temple','Waterfall':'Falls'}.get(p['name'])
        if t:txt(xy(p['x'],p['z']-111),t,22,white,'mm',3,False)
    txt(xy(1440,1650),'B A Y    O F    B E N G A L',34,'#e8ffff','mm',0,False)
    # Marginalia are outside playable land.
    d.rounded_rectangle((83,92,703,340),16,(7,87,114,165),(216,255,255,205),2)
    txt((113,143),'SHERU  /  COASTAL REGION',34,white,'lm')
    txt((114,197),f"81 km²     •     {total:.1f} km roads     •     {world['rails'][0]['length']/1000:.1f} km rail",24,white,'lm',0,False)
    for i,(c,title) in enumerate([('#ffcf75','Highway'),(white,'Road'),('#233c46','Station'),('#215aa5','Police')]):
        x=123+i*147
        if i<2:d.line((x,256,x+24,256),c,8)
        else:dot((x+12,256),10,c,white)
        txt((x+35,256),title,20,white,'lm',0,False)
    for i in range(4):
        d.rectangle((116+112*i,298,228+112*i,311),white if i%2==0 else dark)
    txt((589,303),'2 km',20,white,'lm')
    x,y=2165,2430
    for r in [112,94,56]:d.ellipse((x-r,y-r,x+r,y+r),outline=white,width=2)
    for i in range(16):
        a=i*math.pi/8
        def point(radius,angle):return (x+math.sin(angle)*radius,y-math.cos(angle)*radius)
        tip=point(114 if i%4==0 else 83 if i%2==0 else 50,a)
        d.polygon([(x,y),tip,point(29,a-.38)],white)
        d.polygon([(x,y),tip,point(29,a+.38)],dark,white)
    txt((x,y-145),'N',26)
    txt((2296,2602),'THE  ANDHRA  COAST',29,white,'rm')
    txt((2300,2699),'SHERU BHAI',99,white,'rm')
    txt((88,2730),'REGIONAL ATLAS     /     01      •      CONCEPT TERRAIN     /     500 M GRID',23,white,'lm')
    d.rectangle((0,0,W-1,H-1),outline='#fffcf0',width=31)
    d.rectangle((41,41,W-42,H-42),outline=(255,255,255,168),width=2)
    img.save(Path(root)/'Docs/city/world_map.png')
