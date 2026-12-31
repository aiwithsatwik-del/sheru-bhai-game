import json,struct,glob,os,io,numpy as np
from PIL import Image
os.makedirs('/tmp/w/tex',exist_ok=True);T={};sz={}
for f in sorted(glob.glob('/tmp/new/models/*.glb')):
    b=open(f,'rb').read();n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);o=28+n
    def img(k):
        if not k: return None
        i=j['images'][j['textures'][k['index']]['source']];v=j['bufferViews'][i['bufferView']];a=o+v.get('byteOffset',0);return Image.open(io.BytesIO(b[a:a+v['byteLength']]))
    for x in j['materials']:
        if x['name'] in T: continue
        p=x['pbrMetallicRoughness'];T[x['name']]=dict(alpha=(p.get('baseColorFactor') or [1,1,1,1])[3],emis='emissiveTexture' in x,es=x.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1))
        for k,t in(('c',p.get('baseColorTexture')),('m',p.get('metallicRoughnessTexture')),('n',x.get('normalTexture'))):
            i=img(t)
            if i is not None: i.convert('RGB').save(f'/tmp/w/tex/{x["name"]}_{k}.png');sz.setdefault((k,i.size),[]).append(x['name'])
names=sorted(T);json.dump({n:dict(T[n],slice=i) for i,n in enumerate(names)},open('/tmp/w/mats.json','w'),indent=0)
print({k:len(v) for k,v in sz.items()});print({n:t for n,t in T.items() if t['emis'] or t['alpha']<1})
S=512;C,R=16,9
A=np.zeros((R*S,C*S,3),'u1');N=np.zeros_like(A);N[:]=(128,128,255);K=np.zeros((R*S,C*S,4),'u1')
for i,n in enumerate(names):
    y,x=i//C*S,i%C*S;q=(slice(y,y+S),slice(x,x+S))
    g=lambda k:np.asarray(Image.open(f'/tmp/w/tex/{n}_{k}.png').resize((S,S),Image.LANCZOS))
    A[q]=g('c');m=g('m');K[q]=np.dstack([m[...,2],np.full((S,S),255),np.full((S,S),255*T[n]['emis']),255-m[...,1]])
    if os.path.exists(f'/tmp/w/tex/{n}_n.png'):N[q]=g('n')
os.makedirs('/tmp/w/out',exist_ok=True)
Image.fromarray(A).save('/tmp/w/out/places_basecolor.png');Image.fromarray(N).save('/tmp/w/out/places_normal.png');Image.fromarray(K).save('/tmp/w/out/places_mask.png')
