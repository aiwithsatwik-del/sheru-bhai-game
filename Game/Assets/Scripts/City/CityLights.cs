using UnityEngine;

namespace SheruBhai
{
    public static class CityLights
    {
        public const float GreenTime=10, AmberTime=2.5f, AllRed=2, Interval=GreenTime+AmberTime+AllRed;
        public static int Phase(int junction,int road,float time)
        {
            var j=CityMap.Now.junctions[junction];
            if(j.kind!="signal") return 2;
            int index=j.links.IndexOf(road);
            if(index<0) return 0;
            float s=Mathf.Repeat(time+junction*7.13f-index*Interval,Interval*j.arms);
            return s<GreenTime ? 2 : s<GreenTime+AmberTime ? 1 : 0;
        }
        public static bool Green(int junction,int road) => Phase(junction,road,Time.time)==2;
        public static bool Yellow(int junction,int road) => Phase(junction,road,Time.time)==1;
        public static bool Walk(int crossing)
        {
            var c=CityMap.Now.crossings[crossing];
            return c.junction<0 || CityMap.Now.junctions[c.junction].kind!="signal" ||
                Phase(c.junction,c.road,Time.time)==0;
        }
    }
}
