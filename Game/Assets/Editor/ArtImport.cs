using System.IO;
using UnityEditor;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    /// <summary>Right import settings for every model, clip and picture, so nobody has to click through them.</summary>
    public class ArtImport : AssetPostprocessor
    {
        const string Art = "Assets/Art/";
        const string RigPath = Art + "sheru/sheru.fbx";

        void OnPreprocessModel()
        {
            if (!assetPath.StartsWith(Art)) return;
            var m = (ModelImporter)assetImporter;
            m.importCameras = m.importLights = false;
            m.importBlendShapes = false;
            m.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            m.meshCompression = ModelImporterMeshCompression.Low;
            m.isReadable = assetPath.Contains("/car_") || assetPath.Contains("/bike_");         // crashes push their metal in
            bool clip = assetPath.StartsWith(Art + "Animations/");
            bool character = assetPath.Contains("/sheru/") || assetPath.Contains("/gorilla_bodyguard/");
            if (clip || character)
            {
                m.animationType = ModelImporterAnimationType.Human;
                m.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
                m.importAnimation = clip;
                m.optimizeGameObjects = false;
                m.preserveHierarchy = true;                     // or a clip file loses "sheru_rig" and no longer fits his avatar
                m.importTangents = ModelImporterTangents.CalculateMikk;
                if (!clip)
                {
                    m.importBlendShapes = true;                 // the talking faces
                    m.importBlendShapeNormals = ModelImporterNormals.None;       // cheaper, and the lips look the same
                    return;
                }
                var avatar = AssetDatabase.LoadAssetAtPath<Avatar>(RigPath);
                if (avatar != null)
                {
                    m.avatarSetup = ModelImporterAvatarSetup.CopyFromOther;
                    m.sourceAvatar = avatar;
                }
                // The normal setting may turn a bone by half a degree, and that makes planted feet tremble
                m.animationCompression = ModelImporterAnimationCompression.Optimal;
                m.animationRotationError = m.animationPositionError = .1f;
                return;
            }
            m.animationType = ModelImporterAnimationType.None;
            m.importAnimation = false;
        }

        void OnPreprocessAnimation()
        {
            if (!assetPath.StartsWith(Art + "Animations/")) return;
            var m = (ModelImporter)assetImporter;
            var clips = m.defaultClipAnimations;
            var name = Path.GetFileNameWithoutExtension(assetPath);
            foreach (var c in clips)
            {
                c.name = name;
                c.loopTime = Loops(name);
                c.lockRootRotation = c.lockRootHeightY = c.lockRootPositionXZ = true;
                c.keepOriginalOrientation = c.keepOriginalPositionY = c.keepOriginalPositionXZ = true;
            }
            m.clipAnimations = clips;
        }

        static bool Loops(string clip)
        {
            foreach (var word in new[] { "_start", "_stop", "_to_", "jump_land", "turn_", "roar", "punch", "kick", "get_", "door_", "case_", "keys_", "phone_take", "phone_put", "wave", "look_around", "dizzy", "hit_", "finisher", "throw", "dodge", "swim_dive", "swim_up", "splash_in", "climb_out", "shake_dry" })
                if (clip.Contains(word)) return false;
            return true;
        }

        void OnPreprocessTexture()
        {
            var t = (TextureImporter)assetImporter;
            if (assetPath.Contains("/Resources/Icons/") || assetPath.Contains("/Resources/Hud/"))
            {
                t.alphaIsTransparency = true;
                t.mipmapEnabled = true;
                t.maxTextureSize = 256;
                return;
            }
            if (assetPath.Contains("/Resources/Garage/"))
            {
                t.maxTextureSize = 512;
                t.mipmapEnabled = false;
                return;
            }
            if (!assetPath.StartsWith(Art)) return;
            bool normal = assetPath.EndsWith("_normal.png");
            bool data = assetPath.EndsWith("_mask.png") || assetPath.EndsWith("_orm.png") || assetPath.EndsWith("_bake.png");
            if (assetPath.Contains("/light_"))
            {
                data = true;
                t.wrapMode = TextureWrapMode.Clamp;
                t.alphaSource = TextureImporterAlphaSource.None;
            }
            if (normal) t.textureType = TextureImporterType.NormalMap;
            t.sRGBTexture = !normal && !data;
            t.mipmapEnabled = true;
            t.streamingMipmaps = true;
            t.anisoLevel = assetPath.Contains("/tex_") ? 4 : 1;
            t.maxTextureSize = 2048;
            // ASTC works on every phone the game supports. Colour gets more detail than the other maps.
            t.SetPlatformTextureSettings(new TextureImporterPlatformSettings
            {
                name = "Android",
                overridden = true,
                maxTextureSize = assetPath.Contains("/sheru/") || assetPath.EndsWith("_bake.png") || assetPath.EndsWith("/light_hall.png") ? 2048 : 1024,
                format = normal ? TextureImporterFormat.ASTC_5x5 : TextureImporterFormat.ASTC_6x6
            });
        }
    }
}
