using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    // Sample only the café. Player colliders and movable staff are never baked into the path.
    internal sealed class CafeGrid
    {
        const int W=72,H=63;
        const float Step=.25f;
        readonly bool[] free=new bool[W*H];
        readonly int[] prev=new int[W*H],queue=new int[W*H];
        static readonly Vector3 Start=new Vector3(-129,.31f,55);
        static Vector3 At(int i) => Start+new Vector3((i%W)*Step,0,(i/W)*Step);
        public CafeGrid(Player player)
        {
            var hits=new Collider[24];
            for(int i=0;i<free.Length;i++)
            {
                Vector3 p=At(i);
                int n=Physics.OverlapCapsuleNonAlloc(p+Vector3.up*.245f,p+Vector3.up*1.42f,.211f,hits,
                    Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore);
                free[i]=true;
                for(int k=0;k<n;k++)
                    if(!hits[k].transform.IsChildOf(player.transform)){ free[i]=false;break; }
            }
        }
        public List<Vector3> Path(Vector3 from,Vector3 to)
        {
            int seed=-1;
            float best=float.PositiveInfinity;
            for(int i=0;i<prev.Length;i++)
            {
                prev[i]=-1;
                if(!free[i]) continue;
                float d=(At(i)-from).sqrMagnitude;
                if(d<best) {best=d;seed=i;}
            }
            var route=new List<Vector3>();
            if(seed<0) return route;
            int n=1,goal=seed;
            queue[0]=seed; prev[seed]=seed;
            best=float.PositiveInfinity;
            for(int i=0;i<n;i++)
            {
                int a=queue[i];
                float d=(At(a)-to).sqrMagnitude;
                if(d<best){goal=a;best=d;}
                if(best<.02f) break;
                for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++)
                {
                    int b=a+x+W*y;
                    if(b<0||b>=free.Length||a%W+x<0||a%W+x>=W||!free[b]||prev[b]>=0) continue;
                    if(!free[a+x]||!free[a+y*W]) continue;
                    prev[b]=a;queue[n++]=b;
                }
            }
            for(int i=goal;i!=seed;i=prev[i]) route.Add(At(i));
            route.Reverse();
            return route;
        }
    }
}
