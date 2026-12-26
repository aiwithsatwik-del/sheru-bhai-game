using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SheruBhai
{
    [DefaultExecutionOrder(-32)]
    public sealed partial class Railway : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var game=FindAnyObjectByType<Game>();
            if(!game || game.GetComponent<Railway>())return;
            game.gameObject.AddComponent<Railway>();
        }

        public CoastalService Service {get;private set;}
        public bool Riding {get;private set;}
        public int Destination {get;private set;}=-1;
        public int Origin {get;private set;}=-1;
        public int Coach {get;private set;}=1;
        public int Row {get;private set;}=1;
        public Vector3 Counter(int stop)=>StopPoint(stop,new Vector3(-6.12f,1.18f,0));
        public Vector3 StopPoint(int stop,Vector3 offset)
        {
            var p=path.Point(path.stops[stop].along,out var q);
            return p+q*offset;
        }
        Game game;
        Player hero;
        Camera eye;
        RailRoute path;
        Func<bool> previousRest;
        Material basic,shell;
        Transform platform;
        Transform[] passenger,goods,doors;
        readonly List<UnityEngine.Object> owned=new();
        Mesh nearTrack,farTrack;
        MeshFilter[] track;
        int[] piece;
        int active=-1,trackCount;
        float freight;
        bool tracksOn;
        readonly Dictionary<string,Material> paint=new();
        const float Step=19.2f;
        static readonly uint[] FreightColors={0x1f6b73,0x91462e,0x9e3129,0x17446b};
        T Own<T>(T obj) where T:UnityEngine.Object {owned.Add(obj);return obj;}
        Transform Group(string label,Transform parent=null)
        {
            var go=new GameObject(label);
            go.transform.SetParent(parent?parent:transform,false);
            return go.transform;
        }
        MeshFilter Show(Transform root,Mesh mesh,Material mat)
        {
            var mf=root.gameObject.AddComponent<MeshFilter>();
            mf.sharedMesh=mesh;
            var render=root.gameObject.AddComponent<MeshRenderer>();
            render.sharedMaterial=mat;
            render.shadowCastingMode=ShadowCastingMode.Off;
            render.receiveShadows=false;
            return mf;
        }
        static void Solid(Transform tr,Vector3 centre,Vector3 size)
        {
            var box=tr.gameObject.AddComponent<BoxCollider>();box.center=centre;box.size=size;
        }
        Mesh Shape(RailBatch b,string label)=>Own(b.Bake(label));
        Transform Model(string id,Transform parent,Vector3 p,float yaw=0)
        {
            var root=Group(id,parent);
            root.localPosition=p;root.localRotation=Quaternion.Euler(0,yaw,0);
            if(!paint.TryGetValue(id,out var mat))
            {
                mat=basic;
                if(id=="office" || id=="tower" || id=="towers")mat=shell;
                else if(id=="engine" || id=="village" || id=="kirana")
                {
                    var tex=Resources.Load<Texture2D>("City/Rail/"+id);
                    if(tex){mat=Own(new Material(basic));mat.SetTexture("_BaseMap",tex);}
                }
                paint[id]=mat;
            }
            var levels=new List<LOD>();
            for(int i=0;i<3;i++)
            {
                var mesh=Resources.Load<Mesh>("City/Rail/"+id+i);
                if(!mesh)continue;
                var child=Group("Detail "+i,root);
                Show(child,mesh,mat);
                levels.Add(new LOD(i==0?.36f:i==1?.105f:.012f,new Renderer[]{child.GetComponent<Renderer>()}));
            }
            if(levels.Count>0)
            {
                var group=root.gameObject.AddComponent<LODGroup>();
                group.SetLODs(levels.ToArray());group.RecalculateBounds();
            }
            else if(id=="engine" || id=="wagon")
                Show(Group("Running gear",root),Shape(RailBatch.Chassis(id=="engine"),id),basic);
            return root;
        }
        void Start()
        {
            path=RailRoute.Read();
            game=Game.Instance;eye=Camera.main;
            if(path==null || !game || !game.player || !eye){enabled=false;return;}
            hero=game.player;
            Service=new CoastalService(path);
            freight=path.stops[0].along+450;
            var shader=Resources.Load<Shader>("City/Rail/RailExterior");
            basic=Own(new Material(shader));
            shell=Own(new Material(shader));shell.SetFloat("_Office",1);
            trackCount=Mathf.RoundToInt(path.Size/25);
            nearTrack=Shape(RailBatch.Track(true),"Rail and sleepers");
            farTrack=Shape(RailBatch.Track(false),"Far viaduct");
            track=new MeshFilter[27];piece=new int[track.Length];
            for(int i=0;i<track.Length;i++)
            {
                var seg=Group("Rail slab");
                track[i]=Show(seg,farTrack,basic);
                Solid(seg,new Vector3(2.6f,-.34f,0),new Vector3(9.8f,.57f,25.12f));
                piece[i]=-1;seg.gameObject.SetActive(false);
            }
            Station();
            Fleet();

        }
        void Station()
        {
            platform=Group("Coastal Link");
            Show(platform,Shape(RailBatch.Platform(),"Railway halt"),basic);
            Solid(platform,new Vector3(-6.45f,.41f,0),new Vector3(9.1f,1.4f,136));
            Solid(platform,new Vector3(-9,2.38f,0),new Vector3(3,2.6f,4.2f));
            for(int i=-3;i<=3;i++)if(i!=0)Solid(platform,new Vector3(-7.55f,1.74f,i*8),new Vector3(.75f,1.18f,3.5f));
            Solid(platform,new Vector3(12,.41f,0),new Vector3(9.4f,1.4f,136));
            // The inside piers must clear both 3.28 m cars, including their doors.
            var bridge=Model("bridge",platform,new Vector3(2.6f,1.1f,43),90);
            bridge.localScale=new Vector3(1,1.23f,1.36f);
            if(bridge.childCount>0)
            {
                Solid(bridge,new Vector3(0,4.84f,0),new Vector3(1.46f,.32f,20));
                for(int side=-1;side<=1;side+=2)
                {
                    Solid(bridge,new Vector3(side*.68f,5.5f,0),new Vector3(.06f,1,17.26f));
                    var slope=Group("Station steps",platform);
                    slope.localPosition=new Vector3(2.6f+side*9.33f*1.36f,4.12f,43-side*4.125f);
                    slope.localRotation=Quaternion.Euler(-side*40.75f,0,0);
                    Solid(slope,Vector3.zero,new Vector3(1.8f,.24f,9.12f));
                }
            }
            Model("unit",platform,new Vector3(13.5f,1.11f,-23),90);
            var office=Model("office",platform,new Vector3(-66,-9,-67),15);
            if(office.childCount>0)Solid(office,new Vector3(0,4,0),new Vector3(49,8,26));
            var tower=Model("tower",platform,new Vector3(-116,-9,43),15);
            if(tower.childCount>0)Solid(tower,new Vector3(0,4,0),new Vector3(31,8,45));
            var second=Model("tower",platform,new Vector3(-158,-9,-65),-13);
            second.localScale=new Vector3(1.3f,.7f,1.3f);
            if(second.childCount>0)Solid(second,new Vector3(0,4,0),new Vector3(31,8,45));
            var shop=Model("kirana",platform,new Vector3(-8.71f,1.13f,-36),90);
            if(shop.childCount>0)Solid(shop,new Vector3(0,1.42f,0),new Vector3(5.52f,2.84f,3.84f));
            else
            {
                Show(shop,Shape(RailBatch.Tea(),"Tea counter"),basic);
                Solid(shop,new Vector3(0,1.43f,0),new Vector3(4.4f,2.86f,2.36f));
            }
            var ramp=Group("Platform approach",platform);
            var batch=new RailBatch();
            batch.Box(0,-.15f,0,5,.3f,33.1f,0xa99d82);
            for(int i=-1;i<=1;i+=2)batch.Box(i*2.4f,.24f,0,.17f,.54f,33.1f,0xf4a329);
            Show(ramp,Shape(batch,"Access ramp"),basic);
            Solid(ramp,new Vector3(0,-.15f,0),new Vector3(5,.3f,33.1f));
            ramp.localPosition=new Vector3(-26.61f,-3.94f,12);
            ramp.localRotation=Quaternion.Euler(0,90,0)*Quaternion.Euler(-17.78f,0,0);
            platform.gameObject.SetActive(false);
        }
        void Fleet()
        {
            passenger=new Transform[6];goods=new Transform[5];doors=new Transform[5];
            var coach=Shape(RailBatch.Passenger(true),"Chair car");
            var slab=new RailBatch();slab.Box(0,2.19f,0,.1f,2.15f,1.13f,0xd99a32);
            var door=Shape(slab,"Sliding door");
            for(int i=0;i<6;i++)
            {
                var car=passenger[i]=Group("Coastal Express "+i);
                if(i==0)Model("engine",car,Vector3.zero);
                else
                {
                    Show(car,coach,basic);
                    doors[i-1]=Group("Platform door",car);
                    Show(doors[i-1],door,basic);
                }
                car.gameObject.SetActive(false);
            }
            for(int i=0;i<goods.Length;i++)
            {
                var car=goods[i]=Group("Container service "+i);
                if(i==0)Model("engine",car,Vector3.zero);
                else
                {
                    Model("wagon",car,Vector3.zero);
                    Show(car,Shape(RailBatch.Freight(FreightColors[i-1]),"Freight box"),basic);
                }
                car.gameObject.SetActive(false);
            }
        }
        void Track(Vector3 here)
        {
            int distance=path.Nearest(here,out float metres);
            if(distance>340)
            {
                if(tracksOn)foreach(var m in track)m.gameObject.SetActive(false);
                tracksOn=false;return;
            }
            tracksOn=true;
            float length=path.Size/trackCount;
            int middle=Mathf.RoundToInt(metres/length);
            int half=Quality.Lite?10:13;
            for(int k=-13;k<=13;k++)
            {
                int n=middle+k;
                int slot=(n%track.Length+track.Length)%track.Length;
                var m=track[slot];
                if(Mathf.Abs(k)>half){m.gameObject.SetActive(false);continue;}
                int index=(n+trackCount)%trackCount;
                if(piece[slot]!=index)
                {
                    var p=path.Point(index*length,out var rot);
                    m.transform.SetPositionAndRotation(p,rot);piece[slot]=index;
                }
                if(!m.gameObject.activeSelf)m.gameObject.SetActive(true);
                var mesh=Mathf.Abs(k)<(Quality.Lite?2:4)?nearTrack:farTrack;
                if(m.sharedMesh!=mesh)m.sharedMesh=mesh;
            }
        }
        void Place(Transform car,float along,bool inbound)
        {
            var point=path.Point(along,out var q);
            if(inbound){point+=q*Vector3.right*5.2f;q*=Quaternion.Euler(0,180,0);}
            bool show=(point-eye.transform.position).sqrMagnitude<(Quality.Lite?265*265:425*425);
            if(show || Riding)car.SetPositionAndRotation(point,q);
            if(car.gameObject.activeSelf!=show)car.gameObject.SetActive(show);
        }
        bool Rest()=>Riding || selecting || (previousRest?.Invoke()??false);
        void Update()
        {
            if(!hero || !eye || Service==null)return;
            Service.Seek(Service.Clock+Time.deltaTime);
            freight=Mathf.Repeat(freight-Time.deltaTime*22,path.Size);
            Track(eye.transform.position);
            int station=-1;float best=320*320;
            for(int i=0;i<path.stops.Length;i++)
            {
                var p=path.Point(path.stops[i].along,out _);
                float dist=(p-eye.transform.position).sqrMagnitude;
                if(dist<best){station=i;best=dist;}
            }
            if(active!=station)
            {
                active=station;
                if(active>=0)
                {
                    var pos=path.Point(path.stops[active].along,out var q);
                    platform.SetPositionAndRotation(pos,q);
                }
                platform.gameObject.SetActive(active>=0);
            }
            for(int i=0;i<passenger.Length;i++)
            {
                Place(passenger[i],Service.Along+(3-i)*Step,false);
                if(i>0)doors[i-1].localPosition=new Vector3(-1.64f,0,-8.3f+Service.Door*1.16f);
            }
            for(int i=0;i<goods.Length;i++)Place(goods[i],freight+i*20.65f,true);
            Tickets();
        }
        void OnDestroy()
        {
            if(hero && hero.Rest==Rest)hero.Rest=previousRest;
            if(panel!=null)panel.RemoveFromHierarchy();
            foreach(var item in owned)if(item)Destroy(item);
        }
    }
}
