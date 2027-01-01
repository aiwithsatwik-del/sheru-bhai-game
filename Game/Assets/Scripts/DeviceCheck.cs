using System;
using System.Collections;
using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    public sealed class DeviceCheck : MonoBehaviour
    {
        const string Manual="quality", Automatic="graphics.auto", Tested="graphics.tested";
        public static bool Auto => !PlayerPrefs.HasKey(Manual);
        public static string Choice => Auto ? "Auto ("+Quality.Name(Quality.Index)+")" : Quality.Name(Quality.Index);
        static int Rank(int index)=>index==3?0:index+1;
        static int Index(int rank)=>rank<=0?3:Math.Min(rank-1,2);
        public struct Phone
        {
            public int memory,cores,mhz,video;
            public string chip,api;
            public bool mobile;
        }
        static Phone Read()=>new Phone{
            memory=SystemInfo.systemMemorySize,cores=SystemInfo.processorCount,
            mhz=SystemInfo.processorFrequency,video=SystemInfo.graphicsMemorySize,
            chip=SystemInfo.graphicsDeviceName,api=SystemInfo.graphicsDeviceType.ToString(),
            mobile=Application.isMobilePlatform
        };
        static int Memory(int value)=>value<3000?0:value<3600?1:value<6500?2:3;
        static int Chip(string name,bool mobile)
        {
            var s=(name??"").ToLowerInvariant().Replace("(tm)","").Replace("-","").Replace(" ","");
            if(!mobile && (s.Contains("geforce")||s.Contains("radeon")||s.Contains("applem")||s.Contains("intelarc")))return 3;
            if(s.Contains("powervr")||s.Contains("malit")||s.Contains("mali4"))return 0;
            int Number(string token)
            {
                int i=s.IndexOf(token,StringComparison.Ordinal);
                if(i<0)return -1;
                i+=token.Length;
                int n=0;
                while(i<s.Length && s[i]>='0' && s[i]<='9' && n<10000)n=n*10+s[i++]-'0';
                return n;
            }
            int adreno=Number("adreno");
            if(adreno>=0)return adreno<610?0:adreno<640?1:adreno<730?2:3;
            int mali=Number("malig");
            if(mali>=0)return mali<52?0:mali<68?1:mali<710?2:3;
            if(s.Contains("applea")||s.Contains("immortalis"))return 2;
            return 0;
        }
        public static int Predict(Phone p)
        {
            int cpu=Math.Min(p.cores<4?0:p.cores<6?1:p.cores<8?2:3,
                p.mhz<1500?0:p.mhz<1900?1:p.mhz<2300?2:3);
            int gpu=Chip(p.chip,p.mobile);
            int video=p.video<384?0:p.video<768?1:p.video<1536?2:3;
            int api=p.api switch {
                "OpenGLES3"=>1,"Vulkan" or "Metal" or "Direct3D11" or "Direct3D12"=>3,
                _=>0
            };
            return Index(Math.Min(Memory(p.memory),Math.Min(Math.Min(cpu,gpu),Math.Min(video,api))));
        }
        // A capped frame cannot prove headroom. Never promote above the weakest component.
        public static int Result(int estimate,float meanMs)=>Index(Rank(estimate)-(meanMs>1000f/27?1:0));
        static string Version=>Application.version+"-1";
        static bool Cached=>PlayerPrefs.GetString(Tested)==Version && PlayerPrefs.HasKey(Automatic);
        bool running;
        bool islandBenchmark;
        void Awake()
        {
            var args=Environment.GetCommandLineArgs();
            if(Array.IndexOf(args,"-islandtest")>=0 &&
               (Array.IndexOf(args,"-islandlow")>=0 || Array.IndexOf(args,"-islandhigh")>=0))
            {
                islandBenchmark=true;
                Quality.Apply(Array.IndexOf(args,"-islandlow")>=0?0:2);
                return;
            }
            int guess=Cached?PlayerPrefs.GetInt(Automatic):Predict(Read());
            Quality.Apply(PlayerPrefs.GetInt(Manual,guess));
        }
        IEnumerator Start()
        {
            if(islandBenchmark)yield break;
            yield return null;
            if(Auto && !Cached && !Application.isBatchMode)yield return Measure(null);
            if(SystemInfo.systemMemorySize>0 && SystemInfo.systemMemorySize<1400 && Hud.Now)
                Hud.Now.Toast("Low memory. The game may run slowly even on Lite.");
        }
        public static void Cycle()
        {
            var check=Game.Instance.GetComponent<DeviceCheck>();
            if(check.running)return;
            if(!Auto && Quality.Index==2)
            {
                PlayerPrefs.DeleteKey(Manual);
                Quality.Apply(Cached?PlayerPrefs.GetInt(Automatic):Predict(Read()));
                if(!Cached)check.StartCoroutine(check.Measure(null));
            }
            else
            {
                int next=Auto?3:Index(Rank(Quality.Index)+1);
                PlayerPrefs.SetInt(Manual,next);
                Quality.Apply(next);
            }
            PlayerPrefs.Save();
        }
        public static void Again(Action done)
        {
            var c=Game.Instance.GetComponent<DeviceCheck>();
            if(!c.running)c.StartCoroutine(c.Measure(done));
        }
        IEnumerator Measure(Action done)
        {
            var game=Game.Instance;
            var cam=Camera.main;
            var hud=Hud.Now;
            if(!hud||!cam||!game.follow)yield break;
            var root=hud.GetComponent<UIDocument>().rootVisualElement;
            var cover=new Label("SHERU BHAI\n\nChecking graphics…");
            var style=cover.style;
            style.position=Position.Absolute;
            style.left=style.top=style.right=style.bottom=0;
            style.backgroundColor=new Color(.03f,.08f,.12f);
            style.color=new Color(1,.8f,.42f);style.fontSize=40;
            style.unityTextAlign=TextAnchor.MiddleCenter;
            cover.pickingMode=PickingMode.Position;root.Add(cover);
            bool follow=game.follow.enabled;
            float scale=Time.timeScale;
            Vector3 pos=cam.transform.position;
            Quaternion rot=cam.transform.rotation;
            int original=Quality.Index;
            running=true;
            try
            {
                int estimate=Predict(Read());
                Quality.Apply(estimate);
                game.follow.enabled=false;
                Time.timeScale=0;
                cam.transform.position=new Vector3(6,2,-236);
                cam.transform.LookAt(new Vector3(5,7,-420));
                double until=Time.realtimeSinceStartupAsDouble+1.2;
                while(Time.realtimeSinceStartupAsDouble<until)yield return null;
                double start=Time.realtimeSinceStartupAsDouble;
                int frames=0;
                do
                {
                    yield return null;
                    frames++;
                }while(Time.realtimeSinceStartupAsDouble-start<3.8);
                float ms=(float)((Time.realtimeSinceStartupAsDouble-start)*1000/frames);
                int result=Result(estimate,ms);
                PlayerPrefs.SetInt(Automatic,result);
                PlayerPrefs.SetString(Tested,Version);
                PlayerPrefs.Save();
                Debug.Log($"DEVICE {frames} frames {ms:F2} ms {Quality.Name(estimate)} -> {Quality.Name(result)}");
            }
            finally
            {
                Quality.Apply(PlayerPrefs.GetInt(Manual,PlayerPrefs.GetInt(Automatic,original)));
                if(cam)cam.transform.SetPositionAndRotation(pos,rot);
                if(game && game.follow)game.follow.enabled=follow;
                Time.timeScale=scale;
                running=false;
                cover.RemoveFromHierarchy();
            }
            done?.Invoke();
        }
    }
}
