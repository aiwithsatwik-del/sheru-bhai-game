using UnityEngine;
using UnityEngine.Assertions;

namespace SheruBhai.EditorTools
{
    public static class CheckCity
    {
        public static void Network()
        {
            var m=CityMap.Now;
            int turns=0,lights=0;
            foreach(var r in m.roads)
            {
                Assert.IsTrue(m.Length(r.id)>1);
                Assert.IsTrue(m.Route(0,r.b).Count>0);
                Assert.IsTrue(m.Nearest(r.Sample(r.Size*.5f,out _),out int id,out _,out _) && id==r.id);
            }
            foreach(var j in m.junctions)
            {
                foreach(int a in j.links)
                foreach(int b in j.links)
                    if(a!=b)
                    {
                        Assert.IsTrue(m.TurnLength(j.id,a,b,0)>0);
                        turns++;
                    }
                if(j.kind!="signal") continue;
                lights++;
                for(float t=0;t<CityLights.Interval*j.arms;t+=.25f)
                {
                    int active=0;
                    foreach(int a in j.links) if(CityLights.Phase(j.id,a,t)!=0) active++;
                    Assert.IsTrue(active<=1);
                }
            }
            foreach(var w in m.walks)
                Assert.IsTrue(Vector3.Distance(m.Walk(w.id,0,out _),m.Walk(w.id,m.WalkLength(w.id),out _))<.01f);
            Debug.Log($"CITY PASS {m.roads.Length} roads {m.junctions.Length} nodes {turns} turns {lights} signals {m.walks.Length} loops");
        }
    }
}
