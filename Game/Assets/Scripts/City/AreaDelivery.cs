using System;
using System.IO;
using UnityEngine;
using UnityEngine.UIElements;
#if UNITY_ANDROID && !UNITY_EDITOR
using UnityEngine.Android;
#endif

namespace SheruBhai
{
    // The owner build has no catalogue. Shipping can opt in with a fresh Android
    // scene bake and an on-demand pack. No data is ever downloaded on startup.
    public sealed class AreaDelivery : MonoBehaviour
    {
        const string Pack="city_outer";
        const string Pref="areas.wifi";
        static readonly string[] Names={Pack};
        static AreaDelivery current;
        AssetBundle bundle;
        AssetBundleCreateRequest mounting;
        bool wifiOnly,active,waiting,paused;
        string status="Download";
        long bytes;
        int generation;
        public static bool Ready=>current && current.bundle;
        public static AssetBundleRequest Load(string name)=>current.bundle.LoadAssetAsync<Mesh>(name+".asset");
        public static bool Allowed(bool wifi,NetworkReachability net)=>
            net==NetworkReachability.ReachableViaLocalAreaNetwork ||
            (!wifi && net==NetworkReachability.ReachableViaCarrierDataNetwork);

        public static void Begin(GameObject host,long size)
        {
            if(size<=0 || current)return;
            current=host.AddComponent<AreaDelivery>();
            current.bytes=size;
            current.wifiOnly=PlayerPrefs.GetInt(Pref,1)!=0;
            current.CheckLocal();
        }
        void CheckLocal()
        {
            if(bundle || mounting!=null)return;
            #if UNITY_ANDROID && !UNITY_EDITOR
            string root=AndroidAssetPacks.GetAssetPackPath(Pack);
            if(string.IsNullOrEmpty(root))return;
            string path=Path.Combine(root,Pack);
            if(!File.Exists(path)){status="Missing file";return;}
            mounting=AssetBundle.LoadFromFileAsync(path);
            status="Opening";
            #endif
        }
        void Pause(bool network)
        {
            ++generation;
            waiting=network;
            paused=!network;
            status=network?"Waiting for network":"Paused · Resume";
            #if UNITY_ANDROID && !UNITY_EDITOR
            if(active)AndroidAssetPacks.CancelAssetPackDownload(Names);
            #endif
            active=false;
        }
        void StartDownload()
        {
            if(bundle || mounting!=null)return;
            if(!Allowed(wifiOnly,Application.internetReachability)){Pause(true);return;}
            CheckLocal();
            if(mounting!=null)return;
            #if UNITY_ANDROID && !UNITY_EDITOR
            int ticket=++generation;
            status="Starting";active=true;waiting=paused=false;
            AndroidAssetPacks.DownloadAssetPackAsync(Names,info=>{
                if(!this || ticket!=generation)return;
                if(info.size>0)bytes=(long)info.size;
                status=$"{100.0*info.bytesDownloaded/Math.Max(1,bytes):F0}% · Pause";
                switch(info.status)
                {
                    case AndroidAssetPackStatus.Completed:
                        active=false;status="Open";CheckLocal();break;
                    case AndroidAssetPackStatus.Canceled:
                    case AndroidAssetPackStatus.Failed:
                    case AndroidAssetPackStatus.RequiresUserConfirmation:
                        active=false;status="Retry · "+info.error;break;
                    case AndroidAssetPackStatus.WaitingForWifi:
                        status="Waiting for Wi-Fi";break;
                }
            });
            #else
            status="Play build only";
            #endif
        }
        void Update()
        {
            if(mounting!=null && mounting.isDone)
            {
                bundle=mounting.assetBundle;
                mounting=null;status=bundle?"Installed":"Retry";
            }
            if(!active && !waiting)return;
            bool can=Allowed(wifiOnly,Application.internetReachability);
            if(active && !can)Pause(true);
            else if(waiting && can && !paused)StartDownload();
        }
        void Toggle()
        {
            if(active || waiting)Pause(false);
            else StartDownload();
        }
        void OnDestroy()
        {
            ++generation;
            if(bundle)bundle.Unload(false);
            if(current==this)current=null;
        }
        public static void Settings(VisualElement list)
        {
            var owner=current;
            if(!owner)return;
            var row=new Button(owner.Toggle);
            var wifi=new Button(()=>{
                owner.wifiOnly=!owner.wifiOnly;
                PlayerPrefs.SetInt(Pref,owner.wifiOnly?1:0);
            });
            foreach(var button in new[]{row,wifi})
            {
                button.AddToClassList("row");
                button.Wear(Skin.Tile);
                list.Add(button);
            }
            var name=Hud.Words("Outer city","row-name",row);
            var value=Hud.Words(owner.status,"row-on",row);
            Hud.Words("Wi-Fi only","row-name",wifi);
            var choice=Hud.Words("","row-on",wifi);
            row.schedule.Execute(()=>{
                if(!owner)return;
                name.text=$"Outer city · {owner.bytes/1000000f:F1} MB";
                value.text=owner.status;
                choice.text=owner.wifiOnly?"On":"Off";
            }).Every(500);
        }
    }
}
