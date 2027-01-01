using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Profiling;

namespace SheruBhai
{
    // Main scene owns collision, interaction points and coarse silhouettes.
    // The drawing mesh itself is a separate resource, never a serialized scene reference.
    [DefaultExecutionOrder(120)]
    public sealed class WorldStream : MonoBehaviour
    {
        [Serializable] public class Piece
        {
            public string path;
            public bool outer;
            public Bounds bounds;
            public float reach;
            public MeshFilter slot;
            public LiteRoom room;
            public bool highOnly,lightOnly;
            [NonSerialized] public Mesh mesh;
            [NonSerialized] public AsyncOperation request;
            [NonSerialized] public bool wanted,failed,resident;
            [NonSerialized] public float distance2;
            [NonSerialized] public long bytes;
            public void Display()
            {
                if(!slot)return;
                if(room)
                {
                    if(lightOnly)room.light=mesh;else room.full=mesh;
                    room.Refresh();
                }
                else slot.sharedMesh=mesh;
            }
        }
        public long outerBytes;
        public Piece[] pieces=Array.Empty<Piece>();
        public long ResidentBytes {get;private set;}
        public int Loaded {get;private set;}
        public int Evicted {get;private set;}
        public int Pending {get;private set;}
        public float WorstMs {get;private set;}
        const int Parallel=4;
        readonly List<Piece> active=new List<Piece>(Parallel);
        Transform eye;
        int cursor;
        UnityEngine.ThreadPriority previous;
        void Awake()
        {
            AreaDelivery.Begin(gameObject,outerBytes);
            previous=Application.backgroundLoadingPriority;
            Application.backgroundLoadingPriority=UnityEngine.ThreadPriority.Low;
            foreach(var item in pieces)
            {
                if(!item.slot)continue;
                var r=item.slot.GetComponent<Renderer>();
                if(!r)continue;
                // Keep the occlusion bounds valid before the first async completion.
                if(!r.isPartOfStaticBatch)r.bounds=item.bounds;
            }
        }
        void Start(){eye=Camera.main?Camera.main.transform:transform;}
        void LateUpdate()
        {
            if(!eye || pieces.Length==0)return;
            double begin=Time.realtimeSinceStartupAsDouble;
            var here=eye.position;
            bool lite=Quality.Lite;
            float range=lite?335:Mathf.Max(335,450*World.Sight+70);
            for(int i=active.Count-1;i>=0;i--)
            {
                var p=active[i];
                if(!p.request.isDone)continue;
                p.mesh=(p.request is ResourceRequest resource ? resource.asset : ((AssetBundleRequest)p.request).asset) as Mesh;
                p.request=null;
                active.RemoveAt(i);
                if(p.mesh)
                {
                    p.bytes=Profiler.GetRuntimeMemorySizeLong(p.mesh);
                    p.resident=true;
                    ResidentBytes+=p.bytes;Loaded++;
                    p.Display();
                }
                else
                {
                    p.failed=true;
                    Debug.LogError("Missing streamed mesh "+p.path);
                }
                if(Time.realtimeSinceStartupAsDouble-begin>.00125)break;
            }
            int waiting=0;
            for(int i=0;i<pieces.Length;i++)
            {
                var p=pieces[i];
                float distance=p.reach>0?p.reach:range;
                if(p.wanted)distance+=42;
                p.distance2=p.bounds.SqrDistance(here);
                // Compact room furniture is also the through-glass LOD. Keep
                // both meshes in the approach band so a loaded room never
                // flashes empty while the other mesh is being streamed.
                if (p.highOnly && p.room) distance = p.wanted ? 32 : 22;
                p.wanted=(!p.outer || AreaDelivery.Ready) && !p.failed && !(lite && p.highOnly || !lite && p.lightOnly && !p.room)
                    && p.distance2<=distance*distance;
                if (p.room && p.lightOnly) p.room.Distance(p.distance2);
                if(p.wanted && !p.resident)waiting++;
            }
            Pending=waiting;
            while(active.Count<Parallel && waiting>0 && Time.realtimeSinceStartupAsDouble-begin<.00125)
            {
                float best=float.PositiveInfinity;Piece next=null;
                foreach(var p in pieces)
                {
                    if(!p.wanted||p.resident||p.request!=null)continue;
                    float d=p.distance2;
                    if(d>=best)continue;
                    best=d;next=p;
                }
                if(next==null)break;
                next.request=next.outer ? AreaDelivery.Load(next.path) : Resources.LoadAsync<Mesh>(next.path);
                active.Add(next);waiting--;
            }
            // Release actual mesh storage, not just the renderer. Spread frees across frames.
            for(int i=0;i<Mathf.Min(128,pieces.Length) && Time.realtimeSinceStartupAsDouble-begin<.0016;i++)
            {
                var p=pieces[cursor++];
                if(cursor>=pieces.Length)cursor=0;
                if(!p.resident || p.wanted)continue;
                var asset=p.mesh;
                p.mesh=null;
                p.resident=false;
                p.Display();
                ResidentBytes-=p.bytes;
                Evicted++;
                Resources.UnloadAsset(asset);
                break;
            }
            WorstMs=Mathf.Max(WorstMs,(float)(Time.realtimeSinceStartupAsDouble-begin)*1000);
        }
        void OnDestroy(){Application.backgroundLoadingPriority=previous;}
    }
}
