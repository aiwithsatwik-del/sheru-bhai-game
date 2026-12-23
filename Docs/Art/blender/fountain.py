limit=4000;length=4.4;height=3.68
material('Gilt bronze',.86,.23);material('Cream limestone',.02,.51);material('Spout shadow',.12,.47)
stone=col(1,'edcfa6');lip=col(1,'ffe3b7');cut=col(1,'cfab7f');bronze=col(0,'c47d23');dark=col(2,'281813')
group('Pool_and_three_lotus_bowls')
# One contiguous turned profile from outer foot to inner floor, then up through all tiers.
prof=[(0,2.19),(.062,2.19),(.09,2.154),(.114,2.154),(.134,2.135),(.469,2.135),(.501,2.184),(.536,2.184),(.562,2.15),(.562,1.93),(.519,1.9),(.146,1.9),(.114,1.878),(.114,.5),(.172,.5),(.202,.431),(.253,.408),(.291,.341),(.461,.293),(.741,.279)]
cs=[stone,lip,G,cut,stone,lip,G,lip,stone,G,stone,cut,stone,G,lip,stone,G,stone,cut]
for z,r,h,stem in [(.762,1.345,.532,.229),(1.657,.966,.408,.193),(2.69,.657,.305,.138)]:
 prof.extend([(z,stem*1.29),(z+.043,stem*1.28),(z+h*.16,r*.574),(z+h*.32,r*.765),(z+h*.71,r*.943),(z+h*.90,r*.981),(z+h*.94,r),(z+h,r*.99),(z+h,r*.902),(z+h*.801,r*.824),(z+h*.59,r*.578),(z+h*.56,stem),(z+h*.72,stem*.97)])
 cs.extend([lip,G,cut,stone,stone,lip,G,G,lip,stone,stone,lip,stone])
 if z<2:
  prof.append(((1.633 if z<1 else 2.674),stem*.914));cs.append(stone)
prof.extend([(3.201,.13),(3.24,.156),(3.269,.142),(3.298,.133),(3.359,.215),(3.461,.249),(3.493,.224),(3.55,.158),(3.601,.165),(3.633,.193),(3.665,.189),(3.68,.137)])
cs.extend([stone,G,lip,cut,stone,stone,G,lip,stone,G,G,lip])
# Use a common radial grid. The narrow bowl ridges catch sunlight like petals.
rows=[]
for z,r in prof:
 ridge=any(abs(z-(u+h*.32))<.001 or abs(z-(u+h*.71))<.001 for u,h in [(.762,.532),(1.657,.408),(2.69,.305)])
 rows.append([((r+(.036*(i%2) if ridge else 0))*cos(i*pi/11),(r+(.036*(i%2) if ridge else 0))*sin(i*pi/11),z) for i in range(22)])
skin(rows,cs)
group('Lion_spout',(0,-.18,2.366))
# Compact sculpted mask and relief mane
z=2.366
def shape(y,rx,rz,d=0,flute=0):
 return [((rx+flute*(i%2))*cos(i*pi/12),y,z+d+(rz+flute*(i%2))*sin(i*pi/12)) for i in range(24)]
skin([shape(-.127,.133,.194),shape(-.212,.207,.258,0,.04),shape(-.262,.176,.232,0,.025),shape(-.28,.126,.16,.017)], [bronze,G,G])
ell((0,-.27,z+.027),(.152,.099,.158),G,10,5)
for s in [-1,1]:
 ell((s*.122,-.27,z+.137),(.054,.047,.053),G,7,4)
 ell((s*.056,-.375,z-.017),(.065,.052,.06),G,8,4)
 tube((s*.018,-.369,z+.063),(s*.112,-.331,z+.113),.021,G,6,.012)
 ell((s*.063,-.366,z+.055),(.028,.012,.017),dark,6,3)
lathe((0,-.383,z+.011),(0,-1,0),[(0,.043),(.047,.039),(.052,.027)],[bronze,dark],6)
lathe((0,-.299,z-.098),(0,-1,-.15),[(0,.087),(.082,.074),(.11,.065),(.117,.051),(.11,.042),(.07,.04)],[G,G,G,bronze,dark],12)

def paint(obs):
 import numpy as np
 # Ornament repeat in channel 1. Channel 0 stays unique for the bake.
 v,u=np.mgrid[0:512,0:512]/511.
 t=np.clip((v-.09)/.84,0,1)
 x=np.abs(u-.5)*2
 curve=np.sin(t**.68*np.pi)**.92*.82
 edge=np.abs(x-curve)
 trim=(edge<.052)&(t>0)&(t<1)
 fill=(x<curve)&(t>0)&(t<1)
 vein=(x<.019)&(t<.93)&(t>0)
 rng=np.random.default_rng(82)
 tone=(rng.normal(0,.018,u.shape)+.014*np.sin(u*45+v*27+np.sin(v*37)*2)+.006*np.sin(u*162+v*26))
 rgb=np.zeros((512,512,4));rgb[:,:,:3]=[.775,.643,.483]
 rgb[fill,:3]=[.885,.763,.603];rgb[trim,:3]=[.77,.49,.169];rgb[vein,:3]=[.995,.917,.717]
 rgb[(v>.965)|(v<.035),:3]=[.9,.66,.311]
 rgb[:,:,:3]+=tone[:,:,None];rgb[:,:,3]=1
 def coords(points,ids):
  band=min(ids)//22
  out=[]
  for p,i in zip(points,ids):
   if band==4 or band in [23,24,25,37,38,39,51,52,53]:
    start=4 if band==4 else 23+14*((band-23)//14)
    out.append((float(i%22==(min([j%22 for j in ids]) if max(j%22 for j in ids)-min(j%22 for j in ids)>1 else max(j%22 for j in ids))), (i//22-start)/(1 if band==4 else 3)))
   else:out.append((.033+.008*p.x,.44+.024*p.z+.01*p.y))
  return out
 detail_map(obs['Pool_and_three_lotus_bowls'],1,rgb,coords,'Lotus_inlay')

