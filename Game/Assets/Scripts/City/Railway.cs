using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SheruBhai
{
    public sealed class Railway : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var game=FindAnyObjectByType<Game>();
            if(game && !game.GetComponent<Railway>())game.gameObject.AddComponent<Railway>();
        }
        const int Pieces=549;
        const float Span=RailCircuit.Length/Pieces;
        readonly Transform[] train=new Transform[6];
        readonly List<Object> owned=new();
        MeshFilter[] spans;
        Vector3[] centres;
        Mesh plain,sleepers,support,coach,distant;
        MeshFilter[] coaches;
        Material basic;
        Camera eye;
        Vector3 lastEye;
        float nextRefresh;
        int lastQuality=-1;
        public float Along {get;private set;}
        public Transform Engine=>train[0];
        T Own<T>(T o) where T:Object {owned.Add(o);return o;}
        Transform Group(string name,Transform parent=null)
        {
            var t=new GameObject(name).transform;
            t.SetParent(parent?parent:transform,false);
            return t;
        }
        MeshFilter Show(Transform t,Mesh shape,Material material)
        {
            var m=t.gameObject.AddComponent<MeshFilter>();m.sharedMesh=shape;
            var r=t.gameObject.AddComponent<MeshRenderer>();r.sharedMaterial=material;
            r.shadowCastingMode=ShadowCastingMode.Off;r.receiveShadows=false;
            return m;
        }
        void Start()
        {
            eye=Camera.main;
            var shader=Resources.Load<Shader>("City/Rail/RailExterior");
            if(!eye || !shader){enabled=false;return;}
            basic=Own(new Material(shader));
            var paint=Own(new Material(basic));
            paint.SetTexture("_BaseMap",Resources.Load<Texture2D>("City/Rail/engine"));
            train[0]=Group("City express");
            var levels=new List<LOD>();
            for(int k=0;k<3;k++)
            {
                var mesh=Resources.Load<Mesh>("City/Rail/engine"+k);
                if(!mesh)continue;
                var part=Group("Engine LOD "+k,train[0]);
                Show(part,mesh,paint);
                levels.Add(new LOD(k==0?.46f:k==1?.14f:.01f,new[]{part.GetComponent<Renderer>()}));
            }
            if(levels.Count>0)
            {
                var group=train[0].gameObject.AddComponent<LODGroup>();
                group.SetLODs(levels.ToArray());group.RecalculateBounds();
            }
            else Show(train[0],Own(RailBatch.Chassis(true).Bake("Electric engine")),basic);
            coach=Own(RailBatch.Express(true).Bake("Express coach"));
            distant=Own(RailBatch.Express(false).Bake("Distant coach"));
            coaches=new MeshFilter[train.Length];
            for(int k=1;k<train.Length;k++)
            {
                train[k]=Group("Blue line "+k);
                coaches[k]=Show(train[k],distant,basic);
            }
            var lamp=new RailBatch();
            for(int side=-1;side<=1;side+=2)
                lamp.Box(side*1.16f,1.9f,-9.28f,.24f,.22f,.09f,0xff3019,true);
            Show(Group("Tail lamps",train[5]),Own(lamp.Bake("Tail lamps")),basic);
            plain=Own(RailBatch.Track(false).Bake("Viaduct"));
            sleepers=Own(RailBatch.Track(true).Bake("Broad gauge"));
            support=Own(RailBatch.Pier().Bake("Pier"));
            centres=new Vector3[Pieces];spans=new MeshFilter[Pieces];
            for(int i=0;i<Pieces;i++)centres[i]=RailCircuit.Point(i*Span);
            Along=47;
            Update();
        }

        void Track(Vector3 cameraPosition,float reach)
        {
            int level=Quality.Index;
            if(level==lastQuality && Time.unscaledTime<nextRefresh && (cameraPosition-lastEye).sqrMagnitude<144)return;
            nextRefresh=Time.unscaledTime+.25f;lastEye=cameraPosition;lastQuality=level;
            for(int i=0;i<Pieces;i++)
            {
                float d=(centres[i]-cameraPosition).sqrMagnitude;
                var part=spans[i];
                if(d>reach*reach)
                {
                    if(part && part.gameObject.activeSelf)part.gameObject.SetActive(false);
                    continue;
                }
                var shape=d<(Quality.Lite?36*36:82*82)?sleepers:plain;
                if(!part)
                {
                    var t=Group("Coastal viaduct");
                    RailCircuit.Pose(i*Span,Span,out var p,out var q);
                    t.SetPositionAndRotation(p,q);
                    t.localScale=new Vector3(1,1,Span/11);
                    spans[i]=part=Show(t,shape,basic);
                    if(i%3==0 && RailCircuit.PierAllowed(p))
                    {
                        Show(Group("Pier",t),support,basic);
                        var col=t.gameObject.AddComponent<BoxCollider>();
                        col.center=new Vector3(0,-10.9f,0);col.size=new Vector3(1.67f,18.6f,1.55f);
                    }
                }
                if(!part.gameObject.activeSelf)part.gameObject.SetActive(true);
                if(part.sharedMesh!=shape)part.sharedMesh=shape;
            }
        }
        void Update()
        {
            if(!eye || spans==null)return;
            Along=Mathf.Repeat(Along+RailCircuit.Speed*Time.deltaTime,RailCircuit.Length);
            var here=eye.transform.position;
            float reach=Quality.Lite?300:Quality.Level==2?780:520;
            Track(here,reach);
            for(int i=0;i<train.Length;i++)
            {
                float s=Along-i*RailCircuit.Pitch;
                var car=train[i];
                float d=(RailCircuit.Point(s)-here).sqrMagnitude;
                bool visible=d<(reach-30)*(reach-30);
                if(visible)
                {
                    RailCircuit.Pose(s,12.9f,out var pos,out var facing);
                    car.SetPositionAndRotation(pos,facing);
                    if(i>0)
                    {
                        var mesh=d<(Quality.Lite?60*60:155*155)?coach:distant;
                        if(coaches[i].sharedMesh!=mesh)coaches[i].sharedMesh=mesh;
                    }
                }
                if(car.gameObject.activeSelf!=visible)car.gameObject.SetActive(visible);
            }
        }
        void OnDestroy(){foreach(var o in owned)if(o)Destroy(o);}
    }
}
