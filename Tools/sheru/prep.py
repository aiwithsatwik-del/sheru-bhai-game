import numpy as np
a=np.radians(85.5);d=np.load('body_src.npz');P=d['P'].astype(np.float64);F=d['F']
n=np.array([np.cos(a),0,np.sin(a)]);f=np.array([-np.sin(a),0,np.cos(a)]);n=-n;f=-f;R=np.stack([n,[0,1,0],f])
Q=P@R.T;s=2.0/np.ptp(Q[:,1]);Q*=s
h=Q[Q[:,1]>Q[:,1].min()+1.72];off=np.array([(np.percentile(Q[:,0],.5)+np.percentile(Q[:,0],99.5))/2,Q[:,1].min(),0]);
legs=Q[Q[:,1]<Q[:,1].min()+.7];off[2]=(legs[:,2].min()+legs[:,2].max())/2
Q-=off;np.savez('xf.npz',R=R,s=s,off=off)
Q.astype(np.float32).tofile('hp.bin');F.astype(np.uint32).tofile('hi.bin');print(Q.min(0),Q.max(0),s)
