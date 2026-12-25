using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    // All tests and dimensions are in the XZ plane. Z is the second component of Vector2.
    public static class Plots
    {
        [Serializable] public sealed class Type
        {
            public string name,district;
            public float width,depth,height,weight;
            public bool corner;
            public int target;
            public float wide,tall;
        }
        [Serializable] public class Catalogue { public Type[] types; }
        [Serializable] public class Lot
        {
            public string name,district,kind;
            public float x,z,y,width,depth,height,angle;
            public bool corner;
            public int palette;
            public Vector2 Center=>new Vector2(x,z);
            public Vector2 U=>new Vector2(Mathf.Cos(angle),Mathf.Sin(angle));
            public Vector2 V=>new Vector2(-U.y,U.x);
            public Vector2 Corner(int k)=>Center+U*(k==0||k==3?-.5f:.5f)*width+V*(k<2?-.5f:.5f)*depth;
            public float Radius(Vector2 axis)=>.5f*(Mathf.Abs(Vector2.Dot(axis,U))*width+Mathf.Abs(Vector2.Dot(axis,V))*depth);
            bool Apart(Lot other,Vector2 axis,float margin)=>Mathf.Abs(Vector2.Dot(axis,other.Center-Center))>=Radius(axis)+other.Radius(axis)+margin;
            public bool Hits(Lot b,float margin=0)=>!(Apart(b,U,margin)||Apart(b,V,margin)||Apart(b,b.U,margin)||Apart(b,b.V,margin));
        }
        [Serializable] public class Plan { public List<Lot> lots=new List<Lot>(); }
        static bool Inside(Vector2[] poly,Vector2 p)
        {
            bool inside=false;
            for(int j=poly.Length-1,i=0;i<poly.Length;j=i++)
            {
                var a=poly[j];var b=poly[i];
                if((a.y>p.y)!=(b.y>p.y) && p.x<(b.x-a.x)*(p.y-a.y)/(b.y-a.y)+a.x)inside=!inside;
            }
            return inside;
        }
        static bool Fits(Lot candidate,Vector2[] poly,List<Lot> occupied)
        {
            for(int i=0;i<4;i++)
            {
                var v=candidate.Corner(i);
                if(!Inside(poly,v)||!Inside(poly,(v+candidate.Corner((i+1)%4))*.5f))return false;
            }
            foreach(var p in poly)
            {
                var d=p-candidate.Center;
                if(Mathf.Abs(Vector2.Dot(d,candidate.U))*2<candidate.width &&
                    Mathf.Abs(Vector2.Dot(d,candidate.V))*2<candidate.depth) return false;
            }
            foreach(var lot in occupied)
            {
                float range=lot.width+lot.depth+candidate.width+candidate.depth;
                if((lot.Center-candidate.Center).sqrMagnitude<range*range && candidate.Hits(lot,.35f))return false;
            }
            return true;
        }
        static float Clearance(CityMap.Road road,Lot lot)
        {
            var x=lot.U;var y=lot.V;var origin=lot.Center;
            Vector2 Local(int i)
            {
                var q=new Vector2(road.points[i*3],road.points[i*3+2])-origin;
                return new Vector2(Vector2.Dot(q,x),Vector2.Dot(q,y));
            }
            Vector2 h=new Vector2(lot.width,lot.depth)*.5f;
            float margin=road.width*.5f+road.pavement+(road.bridge?12:0);
            var a=Local(0);
            for(int i=1;i<road.points.Length/3;i++)
            {
                var b=Local(i);
                if(Mathf.Min(a.x,b.x)<h.x+margin && Mathf.Max(a.x,b.x)>-h.x-margin &&
                   Mathf.Min(a.y,b.y)<h.y+margin && Mathf.Max(a.y,b.y)>-h.y-margin)
                {
                    // Clip segment against the expanded footprint, including corner approaches.
                    float s=0,t=1;
                    for(int k=0;k<2;k++)
                    {
                        float delta=b[k]-a[k],cap=h[k]+margin;
                        if(Mathf.Abs(delta)<.0001f){if(Mathf.Abs(a[k])>cap)s=2;continue;}
                        float l=(-cap-a[k])/delta,u=(cap-a[k])/delta;
                        s=Mathf.Max(s,Mathf.Min(l,u)); t=Mathf.Min(t,Mathf.Max(l,u));
                    }
                    if(s<=t)return -1;
                }
                a=b;
            }
            return 1;
        }
        static bool ClearOfRoads(CityMap m,Lot lot)
        {
            for(int i=0;i<m.cityRoads;i++)if(Clearance(m.roads[i],lot)<0)return false;
            return true;
        }
        public static Plan Cut()
        {
            var m=CityMap.Now;
            var plan=new Plan();
            var used=new List<Lot>();
            foreach(var p in m.places)used.Add(new Lot{x=p.x,z=p.z,width=p.wide,depth=p.deep});
            foreach(var p in m.stations)used.Add(new Lot{x=p.at[0],z=p.at[2],width=50,depth=50});
            var catalogue=JsonUtility.FromJson<Catalogue>(File.ReadAllText(CityPart.Art("buildings.json")));
            var seed=new System.Random(71);
            float R(float lo,float hi)=>Mathf.Lerp(lo,hi,(float)seed.NextDouble());
            foreach(var type in catalogue.types)
            {
                int count=0;
                for(int pass=0;pass<5 && count<type.target;pass++)
                foreach(var block in m.blocks)
                {
                    if(block.kind!=type.district||count>=type.target)continue;
                    var pts=block.outline;
                    var poly=new Vector2[pts.Length/3];
                    for(int k=0;k<poly.Length;k++)poly[k]=new Vector2(pts[3*k],pts[3*k+2]);
                    for(int i=0;i<poly.Length && count<type.target;i++)
                    {
                        var start=poly[i]; var end=poly[(i+1)%poly.Length];
                        float span=Vector2.Distance(start,end);
                        if(span<type.width)continue;
                        var u=(end-start).normalized;
                        var v=new Vector2(-u.y,u.x);
                        if(!Inside(poly,(start+end)/2+v*.12f))v=-v;
                        float depth=pass==0?type.depth:type.depth*.7f;
                        float gap=type.district=="village"?8:1;
                        for(float t=pass==0?0:R(0,type.width); t+type.width<=span && count<type.target;)
                        {
                            float w=Mathf.Min(span-t,pass==0?R(type.width,type.wide):type.width);
                            var p=start+u*(t+w/2)+v*(depth/2+1.1f+(pass==0?R(0,type.district=="bazaar"?1:5):0)+(pass>=2?(pass-1)*(depth+1):0));
                            var lot=new Lot{name=type.name,district=block.district,kind=block.kind,x=p.x,z=p.y,width=w,depth=depth,
                                angle=Mathf.Atan2(u.y,u.x),corner=t<1||span-t-w<1, palette=seed.Next(8)};
                            if(!Fits(lot,poly,used)||!ClearOfRoads(m,lot)){t+=Mathf.Max(1,type.width*.19f);continue;}
                            if(block.kind=="hill")
                            {
                                m.Nearest(new Vector3(p.x,25,p.y),out int road,out float along,out _);
                                if(m.roads[road].kind!="hill"){t+=w;continue;}
                                lot.y=m.roads[road].Sample(along,out _).y;
                            }
                            float h=R(type.height,type.tall);
                            if(block.kind=="towers")
                            {
                                float d=Vector2.Distance(p,new Vector2(0,-500));
                                h=Mathf.Lerp(R(105,178),R(25,50),Mathf.InverseLerp(55,260,d));
                            }
                            for(int trial=0;trial<20;trial++)
                            {
                                bool ok=true;
                                foreach(var near in plan.lots)
                                {
                                    float dist=(near.Center-p).sqrMagnitude;
                                    if(dist<80*80 && near.name==lot.name && near.palette==lot.palette &&
                                        Mathf.Abs(near.angle-lot.angle)<.01f){lot.palette=(lot.palette+1)%8;ok=false;}
                                    if(dist<(w+4)*(w+4) && Mathf.Abs(near.height-h)<3 && type.tall-type.height>=8)
                                    {h=type.district=="towers"?Mathf.Clamp(h+(trial%2==0?3.25f:-6.5f),type.height,type.tall):R(type.height,type.tall);ok=false;}
                                }
                                if(ok)break;
                            }
                            lot.height=h;
                            plan.lots.Add(lot);used.Add(lot);
                            count++;t+=w+gap;
                        }
                    }
                }
                Debug.Log($"CITY plots {type.district} {count}/{type.target}");
            }
            int faults=0;
            for(int i=0;i<plan.lots.Count;i++)
            {
                var lot=plan.lots[i];
                // Keep the projecting trim and both meshes inside the land parcel.
                // The largest cornice projects 0.18 m, so allow 0.25 m per side.
                lot.width-=.5f;
                lot.depth-=.5f;
                if(!ClearOfRoads(m,lot))faults++;
                for(int j=0;j<i;j++)if(lot.Hits(plan.lots[j]))faults++;
            }
            Debug.Log($"CITY lots {plan.lots.Count} overlaps {faults}");
            if(faults!=0)throw new InvalidDataException("City building overlap");
            return plan;
        }
    }
}
