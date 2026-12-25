"""export_car.py p1 LOD : the car's parts as one glb per closeness, + .blend"""
import sys;L_=sys.argv[:];from_=__import__
sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import export
from export import *
A=s['A'];PN=cf['parts'];zi=np.load(f"cache/{name}_finalins{sfx}.npz");zo=np.load(f"cache/{name}_finalout{sfx}.npz")
def paint2(fn,nm):      # paint() reads the file name from its own module
    export.f=fn;m=paint();m.name=nm;m.use_backface_culling=True;return m
bpy.data.materials.remove(mp)
tail=('','_medium','_far')[lod]
mo=paint2(cf['file']+tail,cf['mat']+tail);mi_=paint2(cf['file']+"_inside"+tail,cf['mat']+"_inside"+tail)
def get(z,k):m=z['PT']==k;return z['P'][m],z['N'][m],z['UV'][m]
def withglass(k,g):
    P,N,UV=get(zo,k);gq,gn=shade_all(low[f'p{g}'].astype(float));return np.concatenate([P,gq]),np.concatenate([N,gn]),np.concatenate([UV,np.zeros((len(gq),3,2))]),np.r_[np.zeros(len(P),int),np.ones(len(gq),int)]
HR=np.array(cf['hinge']);HL=HR*[-1,1,1];tot=0;obs={}
def add(nm,P,N,UV,o,mats,mi=None):
    global tot
    if not len(P):return
    x=make(f"{nm}_LOD{lod}",P,N,UV,np.array(o,float),mats,mi);tot+=len(x.data.polygons);obs[nm]=x
P,N,UV,mi=withglass(0,8);add("Body",P,N,UV,[0,0,0],[mo,mg],mi)
P,N,UV,mi=withglass(1,9);add("Door_right",P,N,UV,HR,[mo,mg],mi)
P,N,UV,mi=withglass(2,10);add("Door_left",P,N,UV,HL,[mo,mg],mi)
add("Inside",*get(zi,3),[0,0,0],[mi_]);add("Steering_wheel",*get(zi,4),s['steer'][:3],[mi_])
P,N,UV=get(zo,5);c=A[0][:3]
for nm,i in(("Wheel_front_right",0),("Wheel_front_left",2),("Wheel_rear_right",1),("Wheel_rear_left",3)):
    q=(P-c)*(A[i][3]/A[0][3]);n=N.copy()
    if A[i][0]>0:q=q*[-1,-1,1];n=n*[-1,-1,1]
    add(nm,q+A[i][:3],n,UV,A[i][:3],[mo])
for k,nm,i in((6,"Caliper_front_left",2),(7,"Caliper_front_right",0)):
    if (zo['PT']==k).any():add(nm,*get(zo,k),A[i][:3],[mo])
print("triangles",tot,{k:len(o.data.polygons) for k,o in obs.items()})
if __name__=="__main__":
    bpy.ops.export_scene.gltf(filepath=f"{out}/{cf['file']}_lod{lod}.glb",export_format="GLB",export_image_format="JPEG",export_jpeg_quality=92)
    bpy.ops.wm.save_as_mainfile(filepath=f"{out}/{cf['file']}_lod{lod}.blend")
