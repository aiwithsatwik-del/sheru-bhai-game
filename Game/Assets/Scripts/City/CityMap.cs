using System;
using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    // IDs are array indices. The regional plan appends to the city without renumbering a save.
    public sealed class CityMap
    {
        [Serializable] public class Path
        {
            public int id;
            public float[] points;
            [NonSerialized] public float[] metres;
            public Vector3 At(int i) => new Vector3(points[i*3],points[i*3+1],points[i*3+2]);
            internal void Prepare(bool loop)
            {
                int n = points.Length/3;
                if (loop && At(0)!=At(n-1))
                {
                    Array.Resize(ref points, points.Length+3);
                    Array.Copy(points,0,points,n*3,3);
                    n++;
                }
                metres = new float[n];
                for (int i=1;i<n;i++) metres[i]=metres[i-1]+Vector3.Distance(At(i-1),At(i));
            }
            public float Size => metres[metres.Length-1];
            public Vector3 Sample(float s, out Vector3 way)
            {
                int lo=0,hi=metres.Length-1;
                while (hi-lo>1)
                {
                    int mid=(lo+hi)/2;
                    if (metres[mid]<=s) lo=mid;
                    else hi=mid;
                }
                Vector3 a=At(lo),b=At(hi);
                float t=Mathf.InverseLerp(metres[lo],metres[hi],s);
                way=(b-a).normalized;
                if (lo>0 && t<.5f) way=Vector3.Lerp(way,(a-At(lo-1)).normalized,.5f-t).normalized;
                if (hi+1<metres.Length && t>.5f) way=Vector3.Lerp(way,(At(hi+1)-b).normalized,t-.5f).normalized;
                return Vector3.Lerp(a,b,t);
            }
        }
        [Serializable] public class Road : Path
        {
            public int a,b,lanes,speed;
            public string name,kind;
            public float length,width,pavement;
            public bool bridge,exists;
            public int Other(int j) => a==j ? b : a;
        }
        [Serializable] public class Footpath : Path { public string district; }
        [Serializable] public class Junction
        {
            public int id,arms;
            public string kind;
            public float[] at;
            public float size;
            public Vector3 Centre => Point(at);
            [NonSerialized] public List<int> links=new List<int>();
        }
        [Serializable] public class Crossing { public int id,road,junction,walkA,walkB; public float[] a,b; }
        [Serializable] public class Block { public int id; public string district,kind; public float area; public float[] outline; }
        [Serializable] public class Station { public int id; public string district; public float[] at; public float turn; }
        [Serializable] public class Place { public string name; public float x,z,wide,deep; }
        [Serializable] public class District { public string name; public float x,z; }
        [Serializable] public class Plan
        {
            public Junction[] junctions;
            public Road[] roads;
            public Footpath[] walks;
            public Crossing[] crossings;
            public Block[] blocks;
            public Station[] stations;
            public Place[] places;
            public District[] districts;
        }

        public readonly Junction[] junctions;
        public readonly Road[] roads;
        public readonly Footpath[] walks;
        public readonly Crossing[] crossings;
        public readonly Block[] blocks;
        public readonly Station[] stations;
        public readonly Place[] places;
        public readonly District[] districts;
        public readonly int cityRoads,cityNodes;
        public static Vector3 Point(float[] p) => new Vector3(p[0],p[1],p[2]);
        static CityMap now;
        public static CityMap Now => now ?? (now=new CityMap());
        static T[] Join<T>(T[] a,T[] b)
        {
            if (b==null || b.Length==0) return a;
            int n=a.Length;
            Array.Resize(ref a,n+b.Length);
            Array.Copy(b,0,a,n,b.Length);
            return a;
        }
        struct Edge { public int road,index; }
        readonly Dictionary<Vector2Int,List<Edge>> grid=new Dictionary<Vector2Int,List<Edge>>();
        static int Bin(float x) => Mathf.FloorToInt(x/64);
        CityMap()
        {
            var c=JsonUtility.FromJson<Plan>(Resources.Load<TextAsset>("City/city").text);
            var json=Resources.Load<TextAsset>("City/world");
            var w=json ? JsonUtility.FromJson<Plan>(json.text) : new Plan();
            cityRoads=c.roads.Length;
            cityNodes=c.junctions.Length;
            junctions=Join(c.junctions,w.junctions);
            roads=Join(c.roads,w.roads);
            walks=Join(c.walks,w.walks);
            crossings=Join(c.crossings,w.crossings);
            blocks=Join(c.blocks,w.blocks);
            stations=Join(c.stations,w.stations);
            places=Join(c.places,w.places);
            districts=w.districts ?? new District[0];
            foreach(var j in junctions) j.links=new List<int>(4);
            foreach(var path in walks) path.Prepare(true);
            foreach(var r in roads)
            {
                r.Prepare(false);
                junctions[r.a].links.Add(r.id);
                junctions[r.b].links.Add(r.id);
                for (int i=1;i<r.metres.Length;i++)
                {
                    var a=r.At(i-1);
                    var b=r.At(i);
                    var min=Vector3.Min(a,b);
                    var max=Vector3.Max(a,b);
                    for(int x=Bin(min.x);x<=Bin(max.x);x++)
                    for(int z=Bin(min.z);z<=Bin(max.z);z++)
                    {
                        var k=new Vector2Int(x,z);
                        if (!grid.TryGetValue(k,out var list)) grid.Add(k,list=new List<Edge>());
                        list.Add(new Edge{road=r.id,index=i});
                    }
                }
            }
            foreach(var j in junctions) j.arms=j.links.Count;
        }

        /// <summary>The roads with a part in this area, seen from above (x, z). A few just outside may be among them.</summary>
        public void Near(Rect area,List<int> result)
        {
            result.Clear();
            seen ??= new int[roads.Length];
            search++;
            int x0=Bin(area.xMin),x1=Bin(area.xMax),z0=Bin(area.yMin),z1=Bin(area.yMax);
            void Take(List<Edge> list)
            {
                foreach(var e in list)
                {
                    if(seen[e.road]==search)continue;
                    seen[e.road]=search;
                    result.Add(e.road);
                }
            }
            if((long)(x1-x0+1)*(z1-z0+1)>grid.Count)
            {
                foreach(var bin in grid)
                    if(bin.Key.x>=x0 && bin.Key.x<=x1 && bin.Key.y>=z0 && bin.Key.y<=z1)Take(bin.Value);
                return;
            }
            for(int x=x0;x<=x1;x++)
            for(int z=z0;z<=z1;z++)
                if(grid.TryGetValue(new Vector2Int(x,z),out var list))Take(list);
        }
        int[] seen;
        int search;

        public float Length(int road) => roads[road].Size;
        public float WalkLength(int walk) => walks[walk].Size;
        public Vector3 Walk(int walk,float along,out Vector3 way)
        {
            var p=walks[walk];
            return p.Sample(Mathf.Repeat(along,p.Size),out way)+Vector3.up*.15f;
        }
        public Vector3 Lane(int road,bool forward,int lane,float along,out Vector3 way)
        {
            var r=roads[road];
            float d=forward?along:r.Size-along;
            var p=r.Sample(d,out way);
            if(!forward) way=-way;
            float offset=r.kind=="avenue" ? (lane==0?6.25f:2.75f) :
                r.kind=="highway" ? (lane==0?6.2f:2.6f) : 1.75f;
            if(r.kind=="highway" && (r.a<2 || r.b<2))
                offset=Mathf.Lerp(lane==0?4.2f:1.75f,offset,(r.a<2?d:r.Size-d)/40);
            return p+Vector3.Cross(way,Vector3.up).normalized*offset;
        }
        public bool Nearest(Vector3 at,out int road,out float along,out bool leftSide)
        {
            road=-1; along=0; leftSide=false;
            float best=float.PositiveInfinity;
            int cx=Bin(at.x),cz=Bin(at.z);
            for(int k=0;k<24;k++)
            {
                for(int x=-k;x<=k;x++)
                for(int z=-k;z<=k;z++)
                {
                    if(Math.Abs(x)!=k && Math.Abs(z)!=k) continue;
                    if(!grid.TryGetValue(new Vector2Int(cx+x,cz+z),out var list)) continue;
                    foreach(var e in list)
                    {
                        var r=roads[e.road];
                        int i=e.index;
                        var a=r.At(i-1);
                        var v=r.At(i)-a;
                        float t=Mathf.Clamp01(Vector3.Dot(at-a,v)/Mathf.Max(.00001f,v.sqrMagnitude));
                        var dif=at-(a+t*v);
                        float score=dif.sqrMagnitude+3*dif.y*dif.y;
                        if(score>=best) continue;
                        best=score; road=e.road;
                        along=Mathf.Lerp(r.metres[i-1],r.metres[i],t);
                        leftSide=Vector3.Dot(dif,Vector3.Cross(v,Vector3.up))>=0;
                    }
                }
                if(best<=k*k*4096) break;
            }
            return road>=0;
        }

        // Exits are road IDs. Routes contain junction IDs including both ends.
        public List<int> Exits(int junction) => new List<int>(junctions[junction].links);
        public List<int> Route(int fromJunction,int toJunction)
        {
            var result=new List<int>();
            int n=junctions.Length;
            if((uint)fromJunction>=n || (uint)toJunction>=n) return result;
            var cost=new float[n];
            var used=new bool[n];
            var prev=new int[n];
            for(int i=0;i<n;i++) cost[i]=float.PositiveInfinity;
            cost[fromJunction]=0;
            // A heap, because the island has thousands of junctions
            var heap=new List<(float cost,int at)>{(0,fromJunction)};
            while(true)
            {
                if(heap.Count==0) return result;
                int u=Pop(heap);
                if(used[u]) continue;
                if(u==toJunction) break;
                used[u]=true;
                foreach(int id in junctions[u].links)
                {
                    var r=roads[id]; int v=r.Other(u);
                    float next=cost[u]+r.Size*3.6f/r.speed;
                    if(next>=cost[v]) continue;
                    cost[v]=next; prev[v]=u;
                    Push(heap,(next,v));
                }
            }
            for(int i=toJunction;;i=prev[i]) {result.Add(i);if(i==fromJunction) break;}
            result.Reverse();
            return result;
        }
        static void Push(List<(float cost,int at)> heap,(float cost,int at) item)
        {
            heap.Add(item);
            int i=heap.Count-1;
            while(i>0 && heap[(i-1)/2].cost>item.cost) {heap[i]=heap[(i-1)/2];i=(i-1)/2;}
            heap[i]=item;
        }
        static int Pop(List<(float cost,int at)> heap)
        {
            int best=heap[0].at,n=heap.Count-1;
            var last=heap[n];
            heap.RemoveAt(n);
            if(n==0) return best;
            int i=0;
            while(true)
            {
                int k=i*2+1;
                if(k>=n) break;
                if(k+1<n && heap[k+1].cost<heap[k].cost) k++;
                if(heap[k].cost>=last.cost) break;
                heap[i]=heap[k];i=k;
            }
            heap[i]=last;
            return best;
        }
        public float StopAt(int road,bool forward)
        {
            var r=roads[road];
            return r.Size-junctions[forward?r.b:r.a].size-1;
        }
        public Vector3 Turn(int junction,int fromRoad,int toRoad,int lane,float share,out Vector3 way)
        {
            var j=junctions[junction];
            var a=roads[fromRoad];
            var b=roads[toRoad];
            var p=Lane(fromRoad,a.b==junction,lane,StopAt(fromRoad,a.b==junction),out var start);
            var q=Lane(toRoad,b.a==junction,lane,j.size+1,out var end);
            float t=Mathf.Clamp01(share);
            if(j.kind=="roundabout")
            {
                Vector3 c=j.Centre;
                float radius=lane==0?25.6f:21.4f;
                var u=(p-c).normalized;
                var v=(q-c).normalized;
                float sweep=Mathf.Repeat(Vector3.SignedAngle(u,v,Vector3.up),360);
                if (sweep<1) sweep+=360;
                float arc=Mathf.Min(22,sweep*.36f);
                float f=24/(48+(sweep-2*arc)*Mathf.Deg2Rad*radius);
                var dir=Quaternion.AngleAxis(Mathf.Lerp(arc,sweep-arc,Mathf.InverseLerp(f,1-f,t)),Vector3.up)*u;
                var tangent=Vector3.Cross(Vector3.up,dir);
                var ring=c+dir*radius;
                if(t<f) return Bend(p,start,ring,tangent,t/f,8,out way);
                if(t>1-f) return Bend(ring,tangent,q,end,(t+f-1)/f,8,out way);
                way=tangent;return ring;
            }
            return Bend(p,start,q,end,t,Mathf.Min(j.size*.88f,Vector3.Distance(p,q)*.48f),out way);
        }
        static Vector3 Bend(Vector3 p,Vector3 start,Vector3 q,Vector3 end,float t,float h,out Vector3 way)
        {
            var a=Vector3.Lerp(p,p+h*start,t);
            var b=Vector3.Lerp(p+h*start,q-h*end,t);
            var c=Vector3.Lerp(q-h*end,q,t);
            var u=Vector3.Lerp(a,b,t);
            var v=Vector3.Lerp(b,c,t);
            way=(v-u).normalized;
            return Vector3.Lerp(u,v,t);
        }
        public float TurnLength(int junction,int fromRoad,int toRoad,int lane)
        {
            var last=Turn(junction,fromRoad,toRoad,lane,0,out _);
            float d=0;
            for(int i=1;i<=40;i++)
            {
                var p=Turn(junction,fromRoad,toRoad,lane,i/40f,out _);
                d+=Vector3.Distance(p,last);
                last=p;
            }
            return d;
        }
    }
}
