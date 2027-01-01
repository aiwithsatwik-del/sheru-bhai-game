using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SheruBhai.EditorTools
{
    /// <summary>
    /// What makes the picture deep instead of flat: film colours, contrast, a soft glow on bright gold, and shaded
    /// corners. Medium and high graphics have the colours and the glow, only high has the shaded corners, and low
    /// graphics has none of it, so budget phones stay fast.
    /// </summary>
    public static class Picture
    {
        const string ProfilePath = "Assets/Settings/Picture.asset";
        const string PostData = "Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset";

        /// <summary>Prepares the drawing settings of one quality level: 0 low, 1 medium, 2 high.</summary>
        public static void Renderer(ScriptableRendererData renderer, int level)
        {
            if (renderer == null) return;
            var s = new SerializedObject(renderer);
            var post = s.FindProperty("postProcessData");
            if (post != null) post.objectReferenceValue = level == 0 ? null : AssetDatabase.LoadAssetAtPath<ScriptableObject>(PostData);
            var way = s.FindProperty("m_RenderingMode");
            if (way != null) way.intValue = 0;                            // plain Forward: Finish.shader has no version for the others
            s.ApplyModifiedPropertiesWithoutUndo();
            try
            {
                if (level == 2) Corners(renderer);
            }
            catch (Exception e)
            {
                Debug.LogWarning("SHERU: no shaded corners in this Unity version: " + e.Message);
            }
            EditorUtility.SetDirty(renderer);
        }

        /// <summary>Unity's ambient occlusion. Its class has no public name, so it is found by its text name.</summary>
        static void Corners(ScriptableRendererData renderer)
        {
            var type = typeof(UniversalRenderPipelineAsset).Assembly.GetType("UnityEngine.Rendering.Universal.ScreenSpaceAmbientOcclusion");
            if (type == null) return;
            string path = AssetDatabase.GetAssetPath(renderer);
            var feature = AssetDatabase.LoadAllAssetsAtPath(path).FirstOrDefault(a => a != null && a.GetType() == type);
            if (feature == null)
            {
                feature = ScriptableObject.CreateInstance(type);
                feature.name = "Shaded corners";
                AssetDatabase.AddObjectToAsset(feature, renderer);
                AssetDatabase.SaveAssets();
                AssetDatabase.TryGetGUIDAndLocalFileIdentifier(feature, out _, out long id);
                var list = new SerializedObject(renderer);
                var features = list.FindProperty("m_RendererFeatures");
                var map = list.FindProperty("m_RendererFeatureMap");
                features.arraySize = map.arraySize = 1;
                features.GetArrayElementAtIndex(0).objectReferenceValue = feature;
                map.GetArrayElementAtIndex(0).longValue = id;
                list.ApplyModifiedPropertiesWithoutUndo();
            }
            var s = new SerializedObject(feature);
            void Number(string name, float value)
            {
                var p = s.FindProperty("m_Settings." + name);
                if (p == null) return;
                if (p.propertyType == SerializedPropertyType.Float) p.floatValue = value;
                else if (p.propertyType == SerializedPropertyType.Boolean) p.boolValue = value > 0;
                else p.intValue = (int)value;
            }
            Number("Downsample", 1);
            Number("AfterOpaque", 1);                 // drawn over the finished picture, so it also works on the game's own shaders
            Number("Source", 0);                      // from depth only: no second drawing of all models
            Number("Intensity", 1.4f);
            Number("Radius", .4f);
            Number("Falloff", 60);
            s.ApplyModifiedPropertiesWithoutUndo();
        }

        // URP 6000.7 reads the volume, not the legacy renderer fields above.
        // The default GTAO path redraws the opaque world for depth and normals.
        // Reconstruct normals from the finished opaque depth instead. Only the
        // High renderer has the ambient occlusion feature.
        internal static void ShadedCorners(VolumeProfile profile)
        {
#if UNITY_6000_7_OR_NEWER
            if (!profile.TryGet<ScreenSpaceAmbientOcclusionVolumeOverride>(out var ao))
            {
                ao = profile.Add<ScreenSpaceAmbientOcclusionVolumeOverride>();
                ao.name = "Shaded corners";
                AssetDatabase.AddObjectToAsset(ao, profile);
            }
            ao.SetAllOverridesTo(true);
            ao.mode = ScreenSpaceAmbientOcclusionMode.SSAO;
            ao.quality = ScreenSpaceAmbientOcclusionQuality.Custom;
            ao.depthSource = ScreenSpaceAmbientOcclusionDepthSource.Depth;
            ao.afterOpaque = true;
            ao.normalQuality = ScreenSpaceAmbientOcclusionNormalQuality.High;
            ao.sampleCount = ScreenSpaceAmbientOcclusionSampleCount.Medium;
            ao.downsample = true;
            ao.intensity = 1.4f;
            ao.radius = .4f;
            ao.falloffDistance = 60;
            EditorUtility.SetDirty(ao);
            EditorUtility.SetDirty(profile);
#endif
        }

        /// <summary>Puts the colours into the scene and switches them on for the main camera.</summary>
        public static void Colours(Camera camera)
        {
            AssetDatabase.DeleteAsset(ProfilePath);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, ProfilePath);
            T Add<T>() where T : VolumeComponent
            {
                var c = profile.Add<T>();
                c.name = typeof(T).Name;
                AssetDatabase.AddObjectToAsset(c, profile);
                return c;
            }
            Add<Tonemapping>().mode.Override(TonemappingMode.Neutral);
            var colour = Add<ColorAdjustments>();
            colour.postExposure.Override(.18f);
            colour.contrast.Override(14);
            colour.saturation.Override(10);
            var glow = Add<Bloom>();
            glow.threshold.Override(1.05f);
            glow.intensity.Override(.35f);
            glow.scatter.Override(.6f);
            var edge = Add<Vignette>();
            edge.intensity.Override(.17f);
            edge.smoothness.Override(.5f);
            ShadedCorners(profile);
            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            var volume = new GameObject("Picture").AddComponent<Volume>();
            volume.isGlobal = true;
            volume.sharedProfile = profile;
            camera.GetUniversalAdditionalCameraData().renderPostProcessing = true;
        }
    }
}
