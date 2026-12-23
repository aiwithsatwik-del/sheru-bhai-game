import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as N
n=np.load('bk_nrm.npy').astype(np.float32);i=np.load('bk_id.npy').astype(np.float32);a=np.load('bk_ao.npy').astype(np.float32)[...,0]
L=np.load('lowuv.npz')
c4=(i[...,1]>.02)&(n[...,:3].sum(2)>.05);v=(n[...,:3]*2-1)*c4[...,None]
r=lambda x:x.reshape(2048,2,2048,2,*x.shape[2:]).sum((1,3))
cnt=r(c4.astype(np.float32));V=r(v);pm=Image.new('L',(2048,2048));pd=ImageDraw.Draw(pm);[pd.polygon([(float(p*2048),float((1-q)*2048)) for p,q in t],fill=255) for t in L['uv'][L['part']==1]];wz=(np.asarray(pm)>0)[...,None];V=np.where(wz,V*[.72,.72,1],V);cov=cnt>0
from PIL import ImageDraw
im=Image.new('L',(2048,2048));dr=ImageDraw.Draw(im)
for t in L['uv']:dr.polygon([(float(p*2048),float((1-q)*2048)) for p,q in t],fill=1)
print('uv cov',np.asarray(im).mean(),'baked',cov.mean(),'uv texels with no hit',((np.asarray(im)>0)&~N.binary_dilation(cov)).sum())
l=np.linalg.norm(V,axis=2,keepdims=True);V=np.where(l>1e-3,V/np.maximum(l,1e-6),[0,0,1.]);print('backfacing normals',(V[...,2][cov]<0).mean())
good=cov&(V[...,2]>.12);ix=N.distance_transform_edt(~good,return_distances=False,return_indices=True);fill=lambda x:x[ix[0],ix[1]]
nm=fill(V);Image.fromarray((nm*127.5+127.5).round().clip(0,255).astype(np.uint8)).save('out/sheru_normal.png')
idc=(i[...,1]>.02);ii=i[::2,::2]+0;ok=idc[::2,::2];
for dy,dx in ((0,1),(1,0),(1,1)):
    q=~ok;ii[q]=i[dy::2,dx::2][q];ok|=idc[dy::2,dx::2]
ix2=N.distance_transform_edt(~ok,return_distances=False,return_indices=True);ii=ii[ix2[0],ix2[1]];ID=np.round(ii[...,0]*16).astype(int).clip(0,15);cu=ii[...,1];gg=N.gaussian_filter(ii[...,2],1.0);z=ID==15;ID[z]=4;ID[z&(gg>.5)]=12
ix3=N.distance_transform_edt(~cov,return_distances=False,return_indices=True);ao=a[ix3[0],ix3[1]].clip(0,1);ao=N.median_filter(ao,3);print('ao pct',np.percentile(ao[cov],[5,50,95]))
Image.fromarray((ao*255).astype(np.uint8)).save('out/sheru_ao.png')
cu=N.gaussian_filter(cu,.8);edge=((cu-.56)/.25).clip(0,1);cav=((.44-cu)/.26).clip(0,1)
Image.fromarray((edge*255).astype(np.uint8)).save('out/sheru_edge.png');Image.fromarray((cav*255).astype(np.uint8)).save('out/sheru_cavity.png')
#      name, id colour, base sRGB, metal, rough
R={1:('fur','#C8A060',(226,209,184),0,.85),2:('shirt','#E8E8FF',(238,238,244),0,.7),3:('waistcoat','#40B060',(226,212,186),0,.72),4:('jacket','#E05050',(229,215,189),0,.68),5:('gold_accessories','#FFD000',(222,164,58),1,.24),6:('sunglass_lens','#202060',(14,14,17),.0,.06),7:('black_tips','#000000',(16,15,15),0,.4),8:('watch_dial','#6020A0',(12,12,14),.1,.2),9:('trousers','#4060E0',(226,211,184),0,.72),10:('shoes','#804020',(234,224,208),0,.38),11:('hands','#30D0D0',(226,213,202),0,.8),12:('gold_embroidery','#FFA000',(212,156,56),.85,.38),13:('gold_buttons','#FF6000',(218,160,56),1,.28),14:('soles','#303030',(52,38,32),0,.55)}
ids=np.zeros((2048,2048,3),np.uint8);bc=np.zeros((2048,2048,3),np.float32);me=np.zeros((2048,2048),np.float32);ro=me+.7
for k,(nm_,h,b,m,rr) in R.items():
    q=ID==k;ids[q]=[int(h[j:j+2],16) for j in (1,3,5)];bc[q]=b;me[q]=m;ro[q]=rr;print(k,nm_,round(q[cov].mean()*100,2),'%')
sm=lambda x:N.gaussian_filter(x,(.7,.7,0) if x.ndim==3 else .7)
bc=sm(bc);me=sm(me);ro=sm(ro)
sh=(1-.26*cav*(1-.2*me))*(1+.07*edge)*(.82+.18*ao);tint=np.array([1,.93,.82])**(cav[...,None]*1.2)
bc=(bc*sh[...,None]*tint).clip(0,255);ro=(ro+.10*cav-.06*edge*(me>.5)).clip(.04,1)
Image.fromarray(ids).save('out/kit/sheru_id.png');Image.fromarray(bc.astype(np.uint8)).save('out/sheru_basecolor_starter.png')
Image.fromarray(np.stack([ao,ro,me],-1).__mul__(255).astype(np.uint8)).save('out/orm.png')
Image.fromarray((np.stack([me,ao,np.zeros_like(ao),1-ro],-1)*255).astype(np.uint8),'RGBA').save('out/sheru_mask_starter.png')
np.savez_compressed('comp.npz',cov=cov,ID=ID.astype(np.uint8))
