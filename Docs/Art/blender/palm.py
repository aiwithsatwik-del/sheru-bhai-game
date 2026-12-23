limit=1500;length=8.1;height=8.15
material('Ringed bark',0,.8);material('Coconut husk',.02,.48);material('Palm fronds',0,.72)
group('Curved_trunk')
def trunk(t):
 return V((1.26*t*t-.23*sin(t*4),.21*sin(pi*t),5.78*t))
rings=[];bark=[]
for i in range(14):
 for lip in [0,1]:
  t=(i+.84*lip)/13.84
  r=.137+.19*(1-t)**5+.052*t**8+.015*lip
  rings.append([trunk(t)+V((r*cos(a*pi/4),r*sin(a*pi/4),0)) for a in range(8)])
  bark.append(col(0,'745644' if lip else ['95725a','a27f62','846751'][i%3]))
skin(rings,bark[:-1])
group('Coconuts',trunk(1))
base=trunk(1)
tube(base,base+V((.283,-.318,-.159)),.065,col(1,'90972a'),6,.044)
tube(base+V((.283,-.318,-.159)),base+V((.361,-.427,-.521)),.046,col(1,'a2873c'),5,.03)
for i,h in enumerate(['92aa2a','cf922c','739620','d8a337']):
 ell(base+V((.355+.16*cos(i*pi/2),-.426+.16*sin(i*pi/2),-.495-.111*(i%2))),(.174,.17,.21),col(1,h),6,4)
group('Fronds',base)
white=col(2,'ffffff')
coords=[]
for i in range(15):
 az=.48+i*2.39996;d=V((cos(az),sin(az),0));side=V((-d.y,d.x,0))
 reach=(3.22-.0053*i*i)*(1+.065*sin(i*13))
 lift=1.51+.16*i
 drop=3.38-.125*i
 rows=[]
 for k in range(7):
  t=k/6;w=(.054+.578*sin(pi*t)**.72)*(1-.015*i)
  pos=base+d*(reach*(.63*t+.37*t*t))+side*(.22*sin(az)*t*t)+V((0,0,lift*t-drop*t*t+2.98*t*(1-t)-.091+.012*i))
  rows.append([pos+V((0,0,.014)),pos+side*w-V((0,0,.69*w)),pos-V((0,0,.015)),pos-side*w-V((0,0,.69*w))])
  coords.extend([(.5,t),(.997,t),(.5,t),(.003,t)])
 skin(rows,white)
def paint(obs):
 import numpy as np
 v,u=np.mgrid[0:1024,0:256]/np.array([1023.,255.])[:,None,None]
 x=np.abs(2*u-1)
 # Leaflets sweep toward the tip, with staggered attachment down the midrib.
 t=v-.144*x**1.5
 i=t*38+np.sin(t*26)*.22+(u>.5)*.43
 gap=abs(i-np.floor(i)-.5)
 span=.84+.13*np.sin(np.floor(i)*9.13)+.03*np.sin(np.floor(i)*5)
 leaf=(gap<(.486-.10*x-.39*(x/span)**6))&(t>.055)&(v<.999)
 rachis=x<.055-.035*v
 rgba=np.ones((1024,256,4));light=.075*np.cos(i*6.283)+.058*np.sin(np.floor(i)*11.79)+.11*v+.065*x
 for j,r in enumerate([.186,.358,.034]):rgba[:,:,j]=r+light*[.96,1,.46][j]
 rgba[rachis,:3]=[.605,.669,.166];rgba[:,:,3]=leaf|rachis
 detail_map(obs['Fronds'],2,rgba,lambda pts,ids:[coords[i] for i in ids],'Feather_leaf',True)
 # Fine horizontal scars follow the changing trunk circumference.
 v,u=np.mgrid[0:1024,0:256]/np.array([1023.,255.])[:,None,None]
 ring=(v*65+np.sin(u*12.566+v*31)*.099+np.sin(u*43.98+v*89)*.04)%1
 grain=np.random.default_rng(23).normal(0,.033,v.shape)
 val=grain-.127*(ring<.082)+.076*(ring>.872)+.047*np.sin(62.83*u+v*31)
 bark=np.ones((1024,256,4))
 for j,r in enumerate([.407,.298,.217]):bark[:,:,j]=r+val
 def bark_uv(pts,ids):
  wrap=max(i%8 for i in ids)-min(i%8 for i in ids)>1
  return [((8 if wrap and i%8==0 else i%8)/8,p.z/5.78) for i,p in zip(ids,pts)]
 detail_map(obs['Curved_trunk'],0,bark,bark_uv,'Bark_rings')

