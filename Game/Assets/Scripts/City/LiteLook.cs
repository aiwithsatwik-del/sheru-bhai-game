using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SheruBhai
{
    [DefaultExecutionOrder(370)]
    public sealed class LiteLook : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Attach()
        {
            var game=FindAnyObjectByType<Game>();
            if(game && !game.TryGetComponent<LiteLook>(out _))game.gameObject.AddComponent<LiteLook>();
        }

        const int Capacity=40;
        readonly Vector3[] positions=new Vector3[4*Capacity];
        readonly RaycastHit[] hits=new RaycastHit[12];
        readonly Dictionary<ParticleSystem,(int max,float rate,float distance)> originals=new();
        ParticleSystem[] effects;
        ClipPlayer[] actors;
        Rooms[] rooms;
        float exposure=1;
        Mesh spots;
        Material ink;
        Texture2D sky;
        Camera eye;
        UniversalAdditionalCameraData extra;
        UniversalRenderPipelineAsset pipeline;
        float scale,refresh;
        bool applied,post,hdr,msaa;
        AntialiasingMode aa;
        int count;

        void Prepare()
        {
            eye=Camera.main;
            rooms=FindObjectsByType<Rooms>(FindObjectsInactive.Include);
            sky=new Texture2D(32,16,TextureFormat.RGB24,false,true){wrapMode=TextureWrapMode.Clamp};
            for(int y=0;y<16;y++)
            for(int x=0;x<32;x++)
            {
                var c=y<7?new Color(.14f,.095f,.065f):Color.Lerp(Color.white,new Color(.12f,.35f,.72f),(y-7)/8f);
                if(y>=7 && y<=9 && (x%8)<4)c*=.29f;
                sky.SetPixel(x,y,c);
            }
            sky.Apply(false,true);
            ink=new Material(Resources.Load<Shader>("City/LiteContact"));
            spots=new Mesh{name="Contact shadows"};
            var uv=new Vector2[positions.Length];
            var indices=new int[Capacity*6];
            for(int i=0;i<Capacity;i++)
            {
                int n=i*4,t=i*6;
                uv[n]=new(-1,-1);uv[n+1]=new(1,-1);uv[n+2]=new(1,1);uv[n+3]=new(-1,1);
                indices[t]=n;indices[t+1]=n+1;indices[t+2]=n+2;
                indices[t+3]=n;indices[t+4]=n+2;indices[t+5]=n+3;
            }
            spots.MarkDynamic();spots.vertices=positions;spots.uv=uv;spots.triangles=indices;
        }

        void Spot(Transform root,float width,float length)
        {
            var p=root.position;
            if(count>=Capacity || (eye.transform.position-p).sqrMagnitude>48*48)return;
            int n=Physics.RaycastNonAlloc(p+Vector3.up*.72f,Vector3.down,hits,2.7f,~0,QueryTriggerInteraction.Ignore);
            float best=float.PositiveInfinity;
            int index=-1;
            for(int j=0;j<n;j++)
            {
                var h=hits[j];
                if(h.distance>=best || h.normal.y<.5f || h.transform.IsChildOf(root))continue;
                index=j;best=h.distance;
            }
            if(index<0)return;
            var floor=hits[index];
            p=floor.point+floor.normal*.018f;
            var forward=Vector3.ProjectOnPlane(root.forward,floor.normal).normalized;
            var right=Vector3.Cross(floor.normal,forward)*width;
            forward*=length;
            int i=count++*4;
            positions[i]=p-right-forward;positions[i+1]=p+right-forward;
            positions[i+2]=p+right+forward;positions[i+3]=p-right+forward;
        }

        void Scan()
        {
            actors=FindObjectsByType<ClipPlayer>(FindObjectsInactive.Include);
            effects=FindObjectsByType<ParticleSystem>(FindObjectsInactive.Include);
            foreach(var fx in effects)
            {
                if(originals.ContainsKey(fx))continue;
                var e=fx.emission;
                originals.Add(fx,(fx.main.maxParticles,e.rateOverTimeMultiplier,e.rateOverDistanceMultiplier));
                if(Game.Instance && Game.Instance.world && Game.Instance.world.rain==fx)continue;
                e.rateOverTimeMultiplier*=.25f;
                e.rateOverDistanceMultiplier*=.25f;
            }
        }

        void Limit()
        {
            int left=150;
            foreach(var fx in effects)
            {
                if(!fx)continue;
                var main=fx.main;
                int limit=Mathf.Min(originals[fx].max/4,fx.emission.enabled?64:32);
                int cap=(fx.isPlaying || !fx.emission.enabled)?Mathf.Min(left,limit):0;
                if(main.maxParticles!=cap)
                {
                    if(fx.particleCount>cap)fx.Clear(false);
                    main.maxParticles=cap;
                }
                left-=cap;
            }
        }

        void LateUpdate()
        {
            if(!Quality.Lite){if(applied)Restore();return;}
            if(!spots)Prepare();
            if(!eye)return;
            if(!applied)
            {
                Shader.SetGlobalTexture("_LiteSky",sky);
                Shader.SetGlobalFloat("_LiteWorld",1);
                pipeline=GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
                if(pipeline)scale=pipeline.renderScale;
                hdr=eye.allowHDR;msaa=eye.allowMSAA;
                if(eye.TryGetComponent(out extra)){post=extra.renderPostProcessing;aa=extra.antialiasing;}
                applied=true;
                refresh=-1;
            }
            // Lamps are in the baked light. Fade the directional fill across doorways
            // so unbaked trim and furniture do not receive full outdoor daylight.
            var world=Game.Instance ? Game.Instance.world : null;
            if(world && world.sun)
            {
                float distance=4;
                foreach(var house in rooms)
                {
                    if(!house || !house.isActiveAndEnabled)continue;
                    foreach(var room in house.rooms)
                        distance=Mathf.Min(distance,room.bounds.SqrDistance(eye.transform.position));
                }
                float target=Mathf.Lerp(.20f,1,Mathf.SmoothStep(0,1,distance*.25f));
                exposure=Mathf.MoveTowards(exposure,target,Time.unscaledDeltaTime*4);
                world.sun.intensity*=exposure;
            }
            if(pipeline)pipeline.renderScale=Mathf.Min(1,PhoneHeat.Lines/Mathf.Max(1,Screen.height));
            eye.allowHDR=false;eye.allowMSAA=false;
            if(extra){extra.renderPostProcessing=false;extra.antialiasing=AntialiasingMode.None;}
            if(Time.unscaledTime>=refresh){Scan();refresh=Time.unscaledTime+2;}
            Limit();
            count=0;
            foreach(var a in actors)if(a && a.isActiveAndEnabled)Spot(a.transform,.59f,.47f);
            foreach(var v in Vehicle.All)if(v && v.isActiveAndEnabled)
                Spot(v.transform,v is Bike ? .65f:1.36f,v is Bike?1.44f:2.76f);
            if(count==0)return;
            System.Array.Clear(positions,count*4,positions.Length-count*4);
            spots.vertices=positions;
            spots.bounds=new Bounds(eye.transform.position,Vector3.one*112);
            Graphics.DrawMesh(spots,Matrix4x4.identity,ink,0,eye,0,null,ShadowCastingMode.Off,false);
        }

        void Restore()
        {
            applied=false;
            Shader.SetGlobalFloat("_LiteWorld",0);
            if(pipeline)pipeline.renderScale=scale;
            if(eye){eye.allowHDR=hdr;eye.allowMSAA=msaa;}
            if(extra){extra.renderPostProcessing=post;extra.antialiasing=aa;}
            foreach(var pair in originals)
            {
                if(!pair.Key)continue;
                var main=pair.Key.main;
                main.maxParticles=pair.Value.max;
                var e=pair.Key.emission;
                e.rateOverTimeMultiplier=pair.Value.rate;
                e.rateOverDistanceMultiplier=pair.Value.distance;
            }
            originals.Clear();
        }
        void OnDisable(){if(applied)Restore();}
        void OnDestroy(){Destroy(spots);Destroy(ink);Destroy(sky);}
    }
}
