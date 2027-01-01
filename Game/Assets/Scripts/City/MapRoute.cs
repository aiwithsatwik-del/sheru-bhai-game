using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    // The two maps share one route. The street graph is only searched on
    // selection or a real departure from the highlighted road.
    internal sealed class MapRoute
    {
        readonly List<Vector3> line = new();
        readonly List<float> lengths = new();
        readonly List<(int index,string road)> joins = new();
        Vector3 origin;
        int segment;
        float progress;
        bool offRoad;
        public Vector3 Goal { get; private set; }
        public string Name { get; private set; }
        public bool Connected { get; private set; }
        public float Remaining => lengths.Count == 0 ? 0 : Mathf.Max(0, lengths[^1]-progress);
        public string Instruction { get; private set; }
        public string Street { get; private set; }
        public static string Distance(float m) => m >= 1000 ? (m/1000).ToString("0.0")+" km" : Mathf.CeilToInt(m)+" m";

        void Add(Vector3 point)
        {
            float d = line.Count > 0 ? Vector3.Distance(line[^1], point) : 0;
            if (line.Count > 0 && d < .05f) return;
            lengths.Add(lengths.Count == 0 ? 0 : lengths[^1]+d);
            line.Add(point);
        }

        void Follow(CityMap.Road r, float a, float b)
        {
            if (Mathf.Abs(b-a) < .1f) return;
            Add(r.Sample(a,out _));
            joins.Add((line.Count-1,r.name));
            if (b>a)
            {
                for(int i=0;i<r.metres.Length;i++)
                    if(r.metres[i]>a && r.metres[i]<b) Add(r.At(i));
            }
            else
            {
                for(int i=r.metres.Length-1;i>=0;i--)
                    if(r.metres[i]<a && r.metres[i]>b) Add(r.At(i));
            }
            Add(r.Sample(b,out _));
        }

        public void Set(Vector3 here,Vector3 goal,string title)
        {
            Name=title; Goal=goal; origin=here; progress=0; segment=0;
            line.Clear(); lengths.Clear(); joins.Clear();
            Add(here);
            var m=CityMap.Now;
            Connected=offRoad=false;
            if (m.Nearest(here,out int a,out float x,out _) && m.Nearest(goal,out int b,out float y,out _))
            {
                var start=m.roads[a]; var end=m.roads[b];
                offRoad=Vector3.Distance(here,start.Sample(x,out _))>start.width*.5f+2;
                if(a==b) { Follow(start,x,y); Connected=true; }
                else
                {
                    float best=float.PositiveInfinity;
                    int enter=-1,leave=-1;
                    List<int> selected=null;
                    foreach(int u in new[]{start.a,start.b})
                    foreach(int v in new[]{end.a,end.b})
                    {
                        var path=m.Route(u,v);
                        if(path.Count==0) continue;
                        float cost=(u==start.a?x:start.Size-x)+(v==end.a?y:end.Size-y);
                        var links=new List<int>();
                        for(int i=1;i<path.Count;i++)
                        {
                            int pick=-1;
                            foreach(int id in m.junctions[path[i-1]].links)
                            {
                                var r=m.roads[id];
                                if(r.Other(path[i-1])==path[i] && (pick<0 || r.Size<m.roads[pick].Size))pick=id;
                            }
                            if(pick<0){cost=float.PositiveInfinity;break;}
                            links.Add(pick);
                            cost+=m.roads[pick].Size;
                        }
                        if(cost<best) (best,enter,leave,selected)=(cost,u,v,links);
                    }
                    if(selected!=null)
                    {
                        Connected=true;
                        Follow(start,x,enter==start.a?0:start.Size);
                        foreach(int id in selected)
                        {
                            var r=m.roads[id];
                            Follow(r,enter==r.a?0:r.Size,enter==r.a?r.Size:0);
                            enter=r.Other(enter);
                        }
                        Follow(end,leave==end.a?0:end.Size,y);
                    }
                }
            }
            Add(goal);
            Describe();
        }

        public void Advance(Vector3 here)
        {
            if(line.Count<2) return;
            float error=float.PositiveInfinity;
            int nearest=segment;
            float along=progress;
            for(int i=0;i+1<line.Count;i++)
            {
                Vector3 d=line[i+1]-line[i];
                float t=Mathf.Clamp01(Vector3.Dot(here-line[i],d)/d.sqrMagnitude);
                float gap=(line[i]+t*d-here).sqrMagnitude;
                if(gap<error) (nearest,along,error)=(i,Mathf.Lerp(lengths[i],lengths[i+1],t),gap);
            }
            if((error>26*26 || !Connected) && (here-origin).sqrMagnitude>25*25)
            {
                Set(here,Goal,Name);
                return;
            }
            segment=nearest;
            progress=along;
            Describe();
        }

        void Describe()
        {
            Street=Name;
            Instruction=Connected ? "Continue" : "Off road";
            if(!Connected) return;
            foreach(var turn in joins)
            {
                int i=turn.index;
                float d=lengths[i]-progress;
                if(d<5 || i==0 || i+1>=line.Count) continue;
                if(i==joins[0].index)
                {
                    if(!offRoad) continue;
                    Instruction="Join road in "+Distance(d);
                    Street=turn.road;
                    return;
                }
                float angle=Vector3.SignedAngle(Vector3.ProjectOnPlane(line[i]-line[i-1],Vector3.up),
                    Vector3.ProjectOnPlane(line[i+1]-line[i],Vector3.up),Vector3.up);
                if(Mathf.Abs(angle)<28) continue;
                Street=turn.road;
                Instruction=(Mathf.Abs(angle)>150?"U-turn":angle>0?"Turn right":"Turn left")+" in "+Distance(d);
                return;
            }
            if(Remaining<60) Instruction="Arrive in "+Distance(Remaining);
        }

        public void Paint(MeshGenerationContext ctx, System.Func<Vector3,Vector2> screen, float width)
        {
            if (!Connected || line.Count<2) return;
            var brush=ctx.painter2D;
            brush.lineJoin=LineJoin.Round;
            brush.lineCap=LineCap.Round;
            var bounds=ctx.visualElement.contentRect;
            bounds.xMin-=width; bounds.yMin-=width; bounds.xMax+=width; bounds.yMax+=width;
            for(int pass=0;pass<2;pass++)
            {
                brush.lineWidth=pass==0?width+4:width;
                brush.strokeColor=pass==0?new Color(.04f,.13f,.16f,.9f):new Color(.12f,.93f,.92f);
                bool drawing=false;
                brush.BeginPath();
                var last=screen(Vector3.Lerp(line[segment],line[segment+1],
                    Mathf.InverseLerp(lengths[segment],lengths[segment+1],progress)));
                for(int i=segment+1;i<line.Count;i++)
                {
                    Vector2 next=screen(line[i]);
                    if((next-last).sqrMagnitude<.8f && i+1<line.Count)continue;
                    if(Mathf.Max(last.x,next.x)<bounds.xMin || Mathf.Min(last.x,next.x)>bounds.xMax ||
                       Mathf.Max(last.y,next.y)<bounds.yMin || Mathf.Min(last.y,next.y)>bounds.yMax) drawing=false;
                    else
                    {
                        if(!drawing)brush.MoveTo(last);
                        brush.LineTo(next);
                        drawing=true;
                    }
                    last=next;
                }
                brush.Stroke();
            }
        }
    }
}
