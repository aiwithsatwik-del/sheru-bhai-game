using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SheruBhai
{
    public struct HeatTrend
    {
        public bool Hot {get;private set;}
        int slow,clean;
        float reference;
        // Samples are seconds of gameplay, independent of render rate.
        public void Observe(float frameMs,int thermal)
        {
            if(reference<=0)reference=Mathf.Min(33.34f,frameMs);
            if(thermal>=3){Hot=true;clean=0;slow=0;return;}
            bool dropping=frameMs>37 && frameMs>reference*1.12f;
            slow=dropping?slow+1:Mathf.Max(0,slow-1);
            clean=thermal<2 && frameMs<35?clean+1:0;
            if(slow>=8){Hot=true;clean=0;}
            if(clean>=45){Hot=false;slow=0;}
            if(!Hot && !dropping)reference=Mathf.Lerp(reference,frameMs,.08f);
        }
    }

    [DefaultExecutionOrder(390)]
    public sealed class PhoneHeat:MonoBehaviour
    {
        public static float Relief {get;private set;}
        public static float Lines=>Mathf.Lerp(540,480,Relief);
        float elapsed,baseScale;
        int frames;
        HeatTrend trend;
        UniversalRenderPipelineAsset scaled;
        #if UNITY_ANDROID && !UNITY_EDITOR
        AndroidJavaObject power;
        #endif
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Attach()
        {
            Relief=0;
            var game=FindAnyObjectByType<Game>();
            if(Application.isMobilePlatform && game)game.gameObject.AddComponent<PhoneHeat>();
        }
        void Start()
        {
            #if UNITY_ANDROID && !UNITY_EDITOR
            try
            {
                using var version=new AndroidJavaClass("android.os.Build$VERSION");
                if(version.GetStatic<int>("SDK_INT")<29)return;
                using var player=new AndroidJavaClass("com.unity3d.player.UnityPlayer");
                using var activity=player.GetStatic<AndroidJavaObject>("currentActivity");
                power=activity.Call<AndroidJavaObject>("getSystemService","power");
            }
            catch(AndroidJavaException){power=null;}
            #endif
        }
        int Thermal()
        {
            #if UNITY_ANDROID && !UNITY_EDITOR
            if(power!=null)
            {
                try{return power.Call<int>("getCurrentThermalStatus");}
                catch(AndroidJavaException){power.Dispose();power=null;}
            }
            #endif
            return -1;
        }

        void LateUpdate()
        {
            if(Time.timeSinceLevelLoad<12 || Time.timeScale<=0 || Time.unscaledDeltaTime>.4f)return;
            elapsed+=Time.unscaledDeltaTime;
            frames++;
            if(elapsed>=1)
            {
                trend.Observe(1000*elapsed/frames,Thermal());
                frames=0;elapsed=0;
            }
            Relief=Mathf.MoveTowards(Relief,trend.Hot?1:0,Time.unscaledDeltaTime/(trend.Hot?6:24));
            var active=GraphicsSettings.currentRenderPipeline as UniversalRenderPipelineAsset;
            if(scaled && (scaled!=active || Relief==0 || Quality.Lite))Restore();
            if(Quality.Lite || !active || Relief==0)return;
            if(!scaled){scaled=active;baseScale=active.renderScale;}
            active.renderScale=Mathf.Lerp(baseScale,Mathf.Min(baseScale,480f/Mathf.Max(1,Screen.height)),Relief);
        }
        void Restore(){if(scaled)scaled.renderScale=baseScale;scaled=null;}
        void OnDestroy()
        {
            Relief=0;Restore();
            #if UNITY_ANDROID && !UNITY_EDITOR
            power?.Dispose();
            #endif
        }
    }
}
