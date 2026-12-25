using System;
using System.Collections;
using System.IO;
using UnityEngine;

namespace SheruBhai
{
    public class CityTest : MonoBehaviour
    {
        string folder;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Begin()
        {
            var args=Environment.GetCommandLineArgs();
            int i=Array.IndexOf(args,"-citytest");
            if(i>=0 && i+1<args.Length) new GameObject("Road audit").AddComponent<CityTest>().folder=args[i+1];
        }
        readonly Collider[] hits=new Collider[24];
        IEnumerator Start()
        {
            yield return null;
            Physics.SyncTransforms();
            Directory.CreateDirectory(folder);
            var m=CityMap.Now;
            int bad=0,samples=0;
            using(var csv=new StreamWriter(Path.Combine(folder,"city_test.csv")))
            {
                csv.WriteLine("road,forward,lane,distance,x,z,issue,object");
                void Probe(int i,bool forward,int lane,float d,Vector3 p,Vector3 way,ref float last)
                {
                    samples++;
                    void Fault(string type,string name)
                    {
                        bad++;
                        csv.WriteLine(FormattableString.Invariant($"{i},{forward},{lane},{d:F2},{p.x:F2},{p.z:F2},{type},{name}"));
                    }
                    if(!Physics.Raycast(p+Vector3.up*.7f,Vector3.down,out var hit,1.45f,~0,QueryTriggerInteraction.Ignore))
                    { Fault("hole","");return; }
                    float delta=hit.point.y-p.y;
                    if(Mathf.Abs(delta)>.07f) Fault("height",hit.collider.name);
                    if(d>0 && Mathf.Abs(last-delta)>.03f) Fault("step",hit.collider.name);
                    if(Vector3.Angle(hit.normal,Vector3.up)>Mathf.Atan(.10f)*Mathf.Rad2Deg+.05f) Fault("slope",hit.collider.name);
                    last=delta;
                    int count=Physics.OverlapBoxNonAlloc(hit.point+Vector3.up*.92f,new Vector3(.93f,.72f,2.15f),
                        hits,Quaternion.LookRotation(way),~0,QueryTriggerInteraction.Ignore);
                    for(int h=0;h<count;h++) if(!hits[h].attachedRigidbody) Fault("obstruction",hits[h].name);
                }
                // Junction centres are graph nodes. The drivable path around an island
                // follows the entry bend, circulating lane and exit bend instead.
                foreach(var j in m.junctions)
                {
                    if(j.id>=m.cityNodes || j.kind!="roundabout")continue;
                    foreach(int from in j.links)
                    foreach(int to in j.links)
                    {
                        if(to==from)continue;
                        int lanes=Mathf.Min(m.roads[from].lanes,m.roads[to].lanes);
                        int steps=Mathf.CeilToInt(m.TurnLength(j.id,from,to,0)*5);
                        for(int lane=0;lane<lanes;lane++)
                        {
                            float last=0,d=0;
                            var previous=Vector3.zero;
                            for(int s=0;s<=steps;s++)
                            {
                                var p=m.Turn(j.id,from,to,lane,(float)s/steps,out var way);
                                if(s!=0)d+=Vector3.Distance(p,previous);
                                Probe(from,m.roads[from].b==j.id,lane,d,p,way,ref last);
                                previous=p;
                            }
                        }
                    }
                }
                Debug.Log($"CITY roundabout {samples} turn samples, {bad} issues");
                for(int i=0;i<m.cityRoads;i++)
                {
                    var r=m.roads[i];
                    for(int f=0;f<2;f++)
                    for(int lane=0;lane<r.lanes;lane++)
                    {
                        bool forward=f==0;
                        float last=0;
                        float step=Mathf.Min(.5f,r.speed/180f);
                        for(float d=0;d<=r.Size;d+=step)
                        {
                            var p=m.Lane(i,forward,lane,d,out var way);
                            var entry=m.junctions[forward?r.a:r.b];
                            var exit=m.junctions[forward?r.b:r.a];
                            if(entry.kind=="roundabout" && d<entry.size+1)continue;
                            if(exit.kind=="roundabout" && r.Size-d<exit.size+1)continue;
                            Probe(i,forward,lane,d,p,way,ref last);
                        }
                    }
                }
            }
            Debug.Log($"CITY {(bad==0?"PASS":"FAIL")} {samples} lane samples, {bad} issues");
            File.WriteAllText(Path.Combine(folder,"result.txt"),bad==0?"PASS":"FAIL");
        }
    }
}
