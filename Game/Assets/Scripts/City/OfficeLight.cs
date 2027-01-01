using UnityEngine;
using UnityEngine.Rendering;

namespace SheruBhai
{
    // One shared, time-sliced neighbourhood probe. No per-window cameras or rooms.
    [DefaultExecutionOrder(430)]
    public sealed class OfficeLight : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
            var game=FindAnyObjectByType<Game>();
            if(game && !game.GetComponent<OfficeLight>())game.gameObject.AddComponent<OfficeLight>();
        }
        ReflectionProbe probe;
        RenderTexture staging,front;
        int resolution;
        RenderTexture Cube()
        {
            var rt=new RenderTexture(resolution,resolution,16,RenderTextureFormat.ARGB32)
            {
                dimension=TextureDimension.Cube,useMipMap=true,autoGenerateMips=false,
                filterMode=FilterMode.Trilinear,name="Office reflection"
            };
            rt.Create();return rt;
        }
        void Release()
        {
            Shader.SetGlobalFloat("_OfficeLive",0);
            Shader.SetGlobalTexture("_OfficeProbe",null);
            if(front)Destroy(front);
            if(staging)Destroy(staging);
            ready=false;
        }
        Camera eye;
        int ticket=-1;
        Vector3 location;
        float next,dusk,last=-1;
        bool ready,previous;
        public int Captures { get; private set; }

        void Start()
        {
            eye=Camera.main;
            var day=Resources.Load<Texture2D>("City/Rail/Day");
            var night=Resources.Load<Texture2D>("City/Rail/Night");
            var surface=Resources.Load<Texture2D>("City/Rail/Surface");
            Shader.SetGlobalTexture("_OfficeSurface",surface);
            Shader.SetGlobalTexture("_OfficeDay",day);
            Shader.SetGlobalTexture("_OfficeNight",night);
            Shader.SetGlobalFloat("_OfficeReady",day && night && surface ? 1:0);
            previous=QualitySettings.realtimeReflectionProbes;
        }
        void LateUpdate()
        {
            if(!eye || !Game.Instance || !Game.Instance.world)return;
            dusk=Mathf.MoveTowards(dusk,Game.Instance.world.CurrentMood==World.Mood.Night ? 1:0,Time.unscaledDeltaTime*.8f);
            Shader.SetGlobalFloat("_OfficeDusk",dusk);
            if(ticket>=0 && probe && probe.IsFinishedRendering(ticket))
            {
                ticket=-1;
                (front,staging)=(staging,front);
                Shader.SetGlobalTexture("_OfficeProbe",front);
                ready=true;Captures++;
            }
            // Outside the office district the shader already has day/night
            // panoramas. Avoid re-rendering the island into the office probe.
            if(Quality.Level<1 || IslandWays.FromCity(eye.transform.position)>200 || eye.transform.position.y>220)
            {
                Shader.SetGlobalFloat("_OfficeLive",0);
                if(ticket<0 && probe && probe.enabled)
                {
                    probe.enabled=false;
                    QualitySettings.realtimeReflectionProbes=previous;
                    Release();
                }
                return;
            }
            if(!probe)
            {
                var go=new GameObject("District glass probe");
                go.transform.SetParent(transform,false);
                probe=go.AddComponent<ReflectionProbe>();
                probe.mode=ReflectionProbeMode.Realtime;
                probe.refreshMode=ReflectionProbeRefreshMode.ViaScripting;
                probe.timeSlicingMode=ReflectionProbeTimeSlicingMode.IndividualFaces;
                probe.size=Vector3.one;
                probe.nearClipPlane=3;
                probe.farClipPlane=165;
                probe.renderDynamicObjects=false;
                probe.hdr=false;

                probe.cullingMask=eye.cullingMask;
                ready=false;
            }
            int size=Quality.Level==2?128:64;
            if(ticket<0 && (!staging || size!=resolution))
            {
                Release();
                probe.resolution=resolution=size;
                staging=Cube();front=Cube();
            }
            QualitySettings.realtimeReflectionProbes=true;
            probe.enabled=true;
            var pos=eye.transform.position+Vector3.up*8;
            if(ticket<0 && Time.unscaledTime>=next && (!ready || (location-pos).sqrMagnitude>48*48 || Mathf.Abs(last-dusk)>.49f))
            {
                location=pos;last=dusk;
                probe.transform.position=pos;
                ticket=probe.RenderProbe(staging);
                next=Time.unscaledTime+2;
            }
            Shader.SetGlobalFloat("_OfficeLive",ready?1:0);
        }
        void OnDestroy()
        {
            Release();
            if(probe)Destroy(probe.gameObject);
            Shader.SetGlobalFloat("_OfficeReady",0);
            Shader.SetGlobalFloat("_OfficeLive",0);
            QualitySettings.realtimeReflectionProbes=previous;
        }
    }
}
