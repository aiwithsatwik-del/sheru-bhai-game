using System;
using UnityEngine;

namespace SheruBhai
{
    [Serializable] public sealed class RailRoute : CityMap.Path
    {
        [Serializable] public class Stop { public string name; public float along; }
        [Serializable] public class Network { public RailRoute[] rails; }
        public Stop[] stops;
        public static RailRoute Read()
        {
            var data=Resources.Load<TextAsset>("City/world");
            if(!data)return null;
            var net=JsonUtility.FromJson<Network>(data.text);
            if(net.rails==null || net.rails.Length==0)return null;
            var path=net.rails[0];
            path.Prepare(true);
            return path;
        }
        public float Distance(int a,int b)=>Mathf.Repeat(stops[b].along-stops[a].along,Size);
        public Vector3 Point(float metres,out Quaternion heading)
        {
            float s=Mathf.Repeat(metres,Size);
            var point=Sample(s,out _);
            var tangent=Sample(Mathf.Repeat(s+1,Size),out _)-Sample(Mathf.Repeat(s-1,Size),out _);
            heading=Quaternion.LookRotation(tangent);
            return point;
        }
        public int Nearest(Vector3 eye,out float along)
        {
            float best=float.MaxValue;
            along=0;
            for(int i=1;i<metres.Length;i++)
            {
                var a=At(i-1);var v=At(i)-a;
                float t=Mathf.Clamp01(Vector3.Dot(eye-a,v)/Mathf.Max(.001f,v.sqrMagnitude));
                float d=(a+v*t-eye).sqrMagnitude;
                if(d>=best)continue;
                along=Mathf.Lerp(metres[i-1],metres[i],t);best=d;
            }
            return Mathf.RoundToInt(Mathf.Sqrt(best));
        }
    }

    // Distances are metres along the surveyed loop. All vehicles use the same
    // clock, sampling their own position instead of rotating a rigid train.
    public sealed class CoastalService
    {
        public const float Dwell=25, Cruise=32, Accel=1.1f;
        public readonly RailRoute Line;
        readonly float[] schedule;
        public float Period {get;}
        public int Station {get;private set;}
        public float Along {get;private set;}
        public float Speed {get;private set;}
        public float Clock {get;private set;}
        public float Door {get;private set;}
        public float Remaining {get;private set;}
        public bool Open=>Door>.985f && Speed==0;
        public int Next(int from)=>(from+1)%Line.stops.Length;
        public int Fare(int from,int to)=>from==to?0:10+5*Mathf.CeilToInt(Line.Distance(from,to)/1200);
        public float Arrival(int station)=>schedule[station];
        public float Wait(int station)=>Station==station && Remaining>0?0:Mathf.Repeat(schedule[station]-Clock,Period);
        public CoastalService(RailRoute path)
        {
            Line=path;
            schedule=new float[path.stops.Length];
            float time=0;
            for(int i=0;i<schedule.Length;i++)
            {
                schedule[i]=time;
                float d=path.Distance(i,Next(i));
                float v=Mathf.Min(Cruise,Mathf.Sqrt(d*Accel));
                time+=Dwell+d/v+v/Accel;
            }
            Period=time;
            Seek(0);
        }
        public void Seek(float time)
        {
            Clock=Mathf.Repeat(time,Period);
            int i=schedule.Length-1;
            while(i>0 && Clock<schedule[i])i--;
            Station=i;
            float local=Clock-schedule[i],t=local-Dwell;
            Along=Line.stops[i].along;
            Remaining=Mathf.Max(0,-t);
            Door=Mathf.SmoothStep(0,1,Mathf.Min(local,Remaining)/1.3f);
            if(t<=0){Speed=0;return;}
            float d=Line.Distance(i,Next(i));
            float v=Mathf.Min(Cruise,Mathf.Sqrt(d*Accel));
            float left=Mathf.Max(0,d/v+v/Accel-t);
            Speed=Mathf.Min(v,Accel*Mathf.Min(t,left));
            float travel=t<v/Accel?.5f*Accel*t*t:left<v/Accel?d-.5f*Accel*left*left:v*(t-.5f*v/Accel);
            Along=Mathf.Repeat(Along+travel,Line.Size);
        }
    }
}
