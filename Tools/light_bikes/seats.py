"""seats.py : <bike>.json and car_p1.json beside the models. Unity's axes: x right, y up, z forward, metres."""
import json,numpy as np,sys
sys.path.insert(0,__import__("os").path.dirname(__import__("os").path.abspath(__file__)));from lib import *
U=lambda x,y,z:[round(float(-x),3),round(float(z),3),round(float(-y),3)]      # from Blender (front -Y, his right -X)
# hip joints, middle of the right rubber, outer middle of the right peg, all in Blender's axes, read off measured drawings
M=dict(zx10r=((0,.38,.94),(-.25,-.395,.825),(-.20,.285,.395)),h2=((0,.38,.95),(-.30,-.37,.875),(-.23,.28,.39)),cbr=((0,.37,.925),(-.28,-.36,.935),(-.21,.27,.345)))
ra=np.radians(24.5)
for n,(s,g,p) in M.items():
    q=np.load(f"cache/{n}_seg.npz");A,r=q['A'],q['rad'];lo=(0,A[0][0]+.075,A[0][1]);hi=(0,lo[1]+np.sin(ra)*.45,lo[2]+np.cos(ra)*.45)
    json.dump(dict(seat=U(*s),grip=U(*g),peg=U(*p),steer_low=U(*lo),steer_high=U(*hi),axle_front=U(0,*A[0]),axle_rear=U(0,*A[1]),radius_front=round(float(r[0]),3),radius_rear=round(float(r[1]),3)),open(f"out/{n}/bike_{n}.json","w"),indent=1)
q=np.load("cache/p1_seg.npz");A=q['A'];L=np.load("cache/p1_low.npz");R=Rays(L['p3'].astype(float));sx=float(q['steer'][0])
ys=np.arange(-.5,.5,.1);i,d=R.loc(np.c_[np.full(10,sx),ys,np.full(10,.8)],np.tile([0,0,-1.],(10,1)));print("cushion heights",[(round(y,1),round(.8-x,2)) for y,x in zip(ys,d)])
i,d=R.loc(np.c_[np.full(6,sx),np.full(6,-.3),np.arange(.4,1.0,.1)],np.tile([0,1.,0],(6,1)));print("backrest",[(round(z,1),round(-.3+x,2)) for z,x in zip(np.arange(.4,1,.1),d)])
H=(-.80,-.72,.70)
json.dump(dict(steering_centre=U(*q['steer'][:3]),steering_axis=[0,.298,-.955],hinge_right=U(*H),hinge_left=U(-H[0],H[1],H[2]),door_axis_right=[.8,-.45,.1],door_axis_left=[.8,.45,-.1],door_angle=60,
 wheels={k:U(*A[i][:3]) for k,i in(("front_right",0),("front_left",2),("rear_right",1),("rear_left",3))},radius_front=round(float(A[0][3]),3),radius_rear=round(float(A[1][3]),3)),open("out/p1/car_p1.json","w"),indent=1)
