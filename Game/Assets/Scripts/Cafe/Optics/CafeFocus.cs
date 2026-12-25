using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SheruBhai
{
    // Keep URP references local to the optional High quality camera rig.
    [DefaultExecutionOrder(79)]
    public sealed class CafeFocus : MonoBehaviour
    {
        Volume layer;
        DepthOfField focus;
        VolumeProfile profile;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Attach()
        {
            var cafe=FindFirstObjectByType<Cafe>();
            if(cafe)cafe.gameObject.AddComponent<CafeFocus>();
        }

        void LateUpdate()
        {
            var cafe=Cafe.Now;
            bool high=cafe && cafe.Directed && QualitySettings.GetQualityLevel()>=2;
            if(!high){if(layer)layer.enabled=false;return;}
            if(!layer)
            {
                layer=gameObject.AddComponent<Volume>();
                layer.isGlobal=true;layer.priority=48;
                profile=ScriptableObject.CreateInstance<VolumeProfile>();
                layer.sharedProfile=profile;
                focus=profile.Add<DepthOfField>();
                focus.mode.Override(DepthOfFieldMode.Gaussian);
                focus.gaussianMaxRadius.Override(.92f);
                focus.highQualitySampling.Override(true);
                var tone=profile.Add<ColorAdjustments>();
                tone.postExposure.Override(.37f);
                tone.contrast.Override(9);
                var balance=profile.Add<WhiteBalance>();
                balance.temperature.Override(7);
            }
            layer.enabled=true;
            focus.gaussianStart.Override(cafe.FocusDistance+.35f);
            focus.gaussianEnd.Override(cafe.FocusDistance+2.3f);
        }
        void OnDestroy()
        {
            if(profile){foreach(var c in profile.components)Destroy(c);Destroy(profile);}
        }
    }
}
