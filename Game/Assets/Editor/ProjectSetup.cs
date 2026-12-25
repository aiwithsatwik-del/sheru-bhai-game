using System;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SheruBhai.EditorTools
{
    /// <summary>
    /// One menu, "Sheru", that sets up the project and makes the phone app.
    /// Without opening the editor:  Unity.exe -batchmode -quit -projectPath Game -executeMethod SheruBhai.EditorTools.ProjectSetup.All
    /// </summary>
    public static class ProjectSetup
    {
        public const string AppId = "com.sherubhai.game";
        const string Folder = "Assets/Settings/";
        static readonly string[] Names = { "Low", "Medium", "High", "Lite" };

        [MenuItem("Sheru/1  Set up project and build the map", priority = 1)]
        public static void All()
        {
            JoinedLetters();
            CopyIcons();
            Directory.CreateDirectory(Folder);
            AssetDatabase.Refresh();
            // The rig comes first, because every clip borrows its avatar
            if (File.Exists("Assets/Art/sheru/sheru.fbx")) AssetDatabase.ImportAsset("Assets/Art/sheru/sheru.fbx", ImportAssetOptions.ForceUpdate);
            ArtImport.AllFingers();
            if (AssetDatabase.IsValidFolder("Assets/Art/Animations"))
                AssetDatabase.ImportAsset("Assets/Art/Animations", ImportAssetOptions.ImportRecursive | ImportAssetOptions.ForceUpdate);
            Graphics();
            Player();
            SceneBuilder.Build();
            LiteAssets.Prepare();
            StreamBake.Prepare();
            UnityEditor.SceneManagement.EditorSceneManager.SaveScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene(),SceneBuilder.ScenePath);
            AssetDatabase.SaveAssets();
            Debug.Log("SHERU: project is ready");
        }

        /// <summary>Turns on Unity's Advanced Text Generator. Without it Telugu letters are not joined. Some versions have a project setting for it, which has no public switch for scripts. Unity 6000.7.1f1 has none and joins them through Sheru.uss.</summary>
        static void JoinedLetters()
        {
            foreach (var assembly in AppDomain.CurrentDomain.GetAssemblies())
            {
                var on = assembly.GetType("UnityEditor.UIElements.UIToolkitProjectSettings")?.GetProperty("enableAdvancedText", BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
                if (on == null) continue;
                on.SetValue(null, true);
                Debug.Log("SHERU: joined Telugu letters are " + ((bool)on.GetValue(null) ? "on" : "OFF"));
                return;
            }
            Debug.Log("SHERU: this Unity has no switch for joined Telugu letters. Sheru.uss asks for them, and that was enough in 6000.7.1f1");
        }

        static void CopyIcons()
        {
            var from = Path.GetFullPath("../Art/UI");
            var icons = Path.GetFullPath("../Art/Icons");
            Directory.CreateDirectory("Assets/Resources/Icons");
            foreach (var folder in new[] { from, icons })
            {
                if (!Directory.Exists(folder)) continue;
                foreach (var f in Directory.GetFiles(folder, "icon_*.png", SearchOption.AllDirectories))
                    File.Copy(f, "Assets/Resources/Icons/" + Path.GetFileName(f), true);
            }
            // ChatGPT's pictures of the bike and the car, for the garage in the phone
            Directory.CreateDirectory("Assets/Resources/Garage");
            foreach (var name in new[] { "bike_sport" })
            {
                var picture = Path.GetFullPath("../Art/Concepts/final_" + name + ".png");
                if (File.Exists(picture)) File.Copy(picture, "Assets/Resources/Garage/" + name + ".png", true);
            }
            foreach (var name in SceneBuilder.OwnersBikes.Concat(SceneBuilder.OwnersCars))
            {
                var picture = "Assets/Art/" + name + "/preview.png";
                if (File.Exists(picture)) File.Copy(picture, "Assets/Resources/Garage/" + name + ".png", true);
            }
            foreach (var name in new[] { "car_white_gold", "car_roadster", "car_black_blue" })
            {
                var picture = Path.GetFullPath("../Art/Kits/" + name + "/preview.png");
                if (File.Exists(picture)) File.Copy(picture, "Assets/Resources/Garage/" + name + ".png", true);
            }
        }

        public static void Graphics()
        {
            var pipelines = new RenderPipelineAsset[Names.Length];
            for (int index = 0; index < Names.Length; index++)
            {
                bool lite = index == 3;
                int i = lite ? 0 : index;
                var path = Folder + "URP_" + Names[index] + ".asset";
                var asset = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(path);
                if (asset == null)
                {
                    var renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
                    AssetDatabase.CreateAsset(renderer, Folder + "Renderer_" + Names[index] + ".asset");
                    asset = UniversalRenderPipelineAsset.Create(renderer);
                    AssetDatabase.CreateAsset(asset, path);
                }
                Picture.Renderer(AssetDatabase.LoadAssetAtPath<UniversalRendererData>(Folder + "Renderer_" + Names[index] + ".asset"), i);
                var s = new SerializedObject(asset);
                Set(s, "m_SupportsHDR", i > 0);
                Set(s, "m_MSAA", i == 0 ? 1 : i == 1 ? 2 : 4);
                Set(s, "m_RenderScale", i == 0 ? .75f : i == 1 ? .88f : 1f);
                Set(s, "m_RequireDepthTexture", false);
                Set(s, "m_RequireOpaqueTexture", false);
                Set(s, "m_MainLightShadowmapResolution", i == 0 ? 1024 : 2048);
                Set(s, "m_ShadowDistance", lite ? 0f : i == 0 ? 28f : i == 1 ? 48f : 80f);
                Set(s, "m_ShadowCascadeCount", i == 0 ? 1 : 2);
                Set(s, "m_SoftShadowsSupported", i > 0);
                Set(s, "m_ShadowDepthBias", i == 0 ? .3f : .2f);         // small, so a shadow starts right at his shoes
                Set(s, "m_ShadowNormalBias", i == 0 ? .2f : .1f);
                Set(s, "m_Cascade2Split", .12f);                        // the sharp part is the 8 metres around him
                Set(s, "m_AdditionalLightsRenderingMode", lite ? 0 : 1);              // per pixel
                Set(s, "m_AdditionalLightsPerObjectLimit", i == 0 ? 1 : 2);
                Set(s, "m_AdditionalLightShadowsSupported", false);
                Set(s, "m_MainLightShadowsSupported", !lite);
                Set(s, "m_UseSRPBatcher", true);
                Set(s, "m_ReflectionProbeBoxProjection", i > 0);
                Set(s, "m_ReflectionProbeBlending", false);
                s.ApplyModifiedPropertiesWithoutUndo();
                EditorUtility.SetDirty(asset);
                pipelines[index] = asset;
            }
            GraphicsSettings.defaultRenderPipeline = pipelines[1];

            var quality = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/QualitySettings.asset")[0]);
            var levels = quality.FindProperty("m_QualitySettings");
            levels.arraySize = Names.Length;
            for (int index = 0; index < Names.Length; index++)
            {
                bool lite = index == 3;
                int i = lite ? 0 : index;
                var q = levels.GetArrayElementAtIndex(index);
                Put(q, "name", p => p.stringValue = Names[index]);
                Put(q, "customRenderPipeline", p => p.objectReferenceValue = pipelines[index]);
                Put(q, "lodBias", p => p.floatValue = lite ? .32f : i == 0 ? .7f : i == 1 ? 1f : 1.5f);
                Put(q, "maximumLODLevel", p => p.intValue = lite ? 2 : i == 0 ? 1 : 0);        // budget phones never load the closest versions
                Put(q, "globalTextureMipmapLimit", p => p.intValue = lite ? 2 : i == 0 ? 1 : 0);
                Put(q, "anisotropicTextures", p => p.intValue = i == 0 ? 0 : 1);
                Put(q, "vSyncCount", p => p.intValue = 0);
                Put(q, "skinWeights", p => p.intValue = i == 0 ? 2 : 4);
                Put(q, "streamingMipmapsActive", p => p.boolValue = true);
                Put(q, "streamingMipmapsMemoryBudget", p => p.floatValue = lite ? 72 : i == 0 ? 160 : i == 1 ? 256 : 400);
            }
            var defaults = quality.FindProperty("m_PerPlatformDefaultQuality");
            for (int i = 0; defaults != null && i < defaults.arraySize; i++)
                Put(defaults.GetArrayElementAtIndex(i), "second", p => p.intValue = 1);
            Put(quality.FindProperty("m_CurrentQuality"), null, p => p.intValue = 1);
            quality.ApplyModifiedPropertiesWithoutUndo();
        }

        static void Player()
        {
            PlayerSettings.companyName = "Sheru Bhai";
            PlayerSettings.productName = "Sheru Bhai";
            PlayerSettings.bundleVersion = "0.1.0";
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.AutoRotation;
            PlayerSettings.allowedAutorotateToLandscapeLeft = PlayerSettings.allowedAutorotateToLandscapeRight = true;
            PlayerSettings.allowedAutorotateToPortrait = PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, AppId);
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
            PlayerSettings.SetManagedStrippingLevel(NamedBuildTarget.Android, ManagedStrippingLevel.Low);
            PlayerSettings.stripEngineCode = true;
            PlayerSettings.gcIncremental = true;
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel26;
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARMv7 | AndroidArchitecture.ARM64;
            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);
            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.Vulkan, GraphicsDeviceType.OpenGLES3 });
            var s = new SerializedObject(Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings"));
            Set(s, "activeInputHandler", 1);                  // the new input system only
            s.ApplyModifiedPropertiesWithoutUndo();
            var physics = new SerializedObject(AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/DynamicsManager.asset")[0]);
            Set(physics, "m_AutoSyncTransforms", false);
            physics.ApplyModifiedPropertiesWithoutUndo();
        }

        [MenuItem("Sheru/2  Make the Android test app", priority = 2)]
        public static void BuildAndroid() => Make(BuildTarget.Android, "Builds/SheruBhai-test.apk");

        [MenuItem("Sheru/3  Make the Windows test game", priority = 3)]
        public static void BuildWindows() => Make(BuildTarget.StandaloneWindows64, "Builds/Windows/SheruBhai.exe");

        static void Make(BuildTarget target, string path)
        {
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = new[] { SceneBuilder.ScenePath },
                locationPathName = path,
                target = target,
                options = BuildOptions.Development | BuildOptions.CompressWithLz4 | BuildOptions.CleanBuildCache   // development shows the triangle count
            });
            Debug.Log($"SHERU: build {report.summary.result}, {report.summary.totalSize / 1048576} MB, {report.summary.totalErrors} errors, {path}");
            if (Application.isBatchMode && report.summary.result != BuildResult.Succeeded) EditorApplication.Exit(1);
        }

        static void Put(SerializedProperty parent, string name, Action<SerializedProperty> set)
        {
            var p = name == null ? parent : parent?.FindPropertyRelative(name);
            if (p != null) set(p);
            else Debug.LogWarning("SHERU: setting not found: " + name);
        }

        static void Set(SerializedObject o, string name, object value)
        {
            var p = o.FindProperty(name);
            if (p == null)
            {
                Debug.LogWarning("SHERU: setting not found: " + name);
                return;
            }
            if (value is bool b)
            {
                if (p.propertyType == SerializedPropertyType.Boolean) p.boolValue = b;
                else p.intValue = b ? 1 : 0;
            }
            else if (value is int i) p.intValue = i;
            else if (value is float f) p.floatValue = f;
        }
    }
}
