using System;
using System.Collections;
using System.IO;
using System.Globalization;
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
                            if(Vector3.SqrMagnitude(p-new Vector3(0,0,-500))<29*29) continue;
                            samples++;
                            void Fault(string type,string name)
                            {
                                bad++;
                                csv.WriteLine(FormattableString.Invariant($"{i},{forward},{lane},{d:F2},{p.x:F2},{p.z:F2},{type},{name}"));
                            }
                            if(!Physics.Raycast(p+Vector3.up*.7f,Vector3.down,out var hit,1.45f,~0,QueryTriggerInteraction.Ignore))
                            { Fault("hole","");continue; }
                            float delta=hit.point.y-p.y;
                            if(Mathf.Abs(delta)>.07f) Fault("height",hit.collider.name);
                            if(d>0 && Mathf.Abs(last-delta)>.03f) Fault("step",hit.collider.name);
                            if(Vector3.Angle(hit.normal,Vector3.up)>Mathf.Atan(.10f)*Mathf.Rad2Deg+.05f) Fault("slope",hit.collider.name);
                            last=delta;
                            int count=Physics.OverlapBoxNonAlloc(hit.point+Vector3.up*.92f,new Vector3(.93f,.72f,2.15f),
                                hits,Quaternion.LookRotation(way),~0,QueryTriggerInteraction.Ignore);
                            for(int h=0;h<count;h++) if(!hits[h].attachedRigidbody) Fault("obstruction",hits[h].name);
                        }
                    }
                }
            }
            Debug.Log($"CITY {(bad==0?"PASS":"FAIL")} {samples} lane samples, {bad} issues");
            File.WriteAllText(Path.Combine(folder,"result.txt"),bad==0?"PASS":"FAIL");
        }
    }
}
