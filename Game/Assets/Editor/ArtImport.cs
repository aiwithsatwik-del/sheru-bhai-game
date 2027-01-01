using System.IO;
using UnityEditor;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    /// <summary>Right import settings for every model, clip and picture, so nobody has to click through them.</summary>
    public class ArtImport : AssetPostprocessor
    {
        const string Art = "Assets/Art/";

        /// <summary>Models on the shared skeleton, and the folder in Animations for the clips only they use.</summary>
        static readonly string[,] Characters =
        {
            { "sheru", "" }, { "gorilla_bodyguard", "gorilla" }, { "sherini", "sherini" }, { "chhota_sheru", "chhota" },
            { "tiger_bhai", "tiger" }, { "kaal_bhai", "kaal" }, { "black_panther", "panther" },
            { "cafe_host", "cafe" }, { "cafe_chef", "chef" }, { "town_uncle", "people" }, { "town_girl", "town_girl" },
            { "auctioneer", "" }, { "guest_jackal", "" }, { "guest_bear", "" }, { "guest_tigress", "" }, { "guest_hornbill", "" }, { "guest_uncle", "" }
        };

        public static string ClipsOf(string character)
        {
            for (int i = 0; i < Characters.GetLength(0); i++) if (Characters[i, 0] == character) return Characters[i, 1] == "" ? character : Characters[i, 1];
            return character;
        }

        public static bool IsCharacterName(string name)
        {
            for (int i = 0; i < Characters.GetLength(0); i++) if (Characters[i, 0] == name) return true;
            return false;
        }

        static bool IsCharacter(string path)
        {
            for (int i = 0; i < Characters.GetLength(0); i++) if (path.StartsWith($"{Art}{Characters[i, 0]}/")) return true;
            return false;
        }

        /// <summary>
        /// Unity guesses which bone is which, and leaves out fingers of some characters, whose hands then never close. All of them
        /// are on the shared skeleton with Unity's own names, so the missing fingers can be named here. True if one was missing.
        /// </summary>
        public static bool Fingers(string character)
        {
            string path = $"{Art}{character}/{character}.fbx";
            var body = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (body == null || !(AssetImporter.GetAtPath(path) is ModelImporter m) || m.animationType != ModelImporterAnimationType.Human) return false;
            var bones = new System.Collections.Generic.HashSet<string>();
            foreach (var t in body.GetComponentsInChildren<Transform>(true)) bones.Add(t.name);
            var about = m.humanDescription;
            if (about.human == null || about.human.Length == 0) return false;
            var known = new System.Collections.Generic.List<HumanBone>(about.human);
            foreach (var name in HumanTrait.BoneName)
            {
                string bone = name.Replace(" ", "");
                bool finger = bone.EndsWith("Proximal") || bone.EndsWith("Intermediate") || bone.EndsWith("Distal");
                if (!finger || !bones.Contains(bone) || known.Exists(k => k.humanName == name)) continue;
                known.Add(new HumanBone { boneName = bone, humanName = name, limit = new HumanLimit { useDefaultValues = true } });
            }
            if (known.Count == about.human.Length) return false;
            Debug.Log($"SHERU: {character} gets {known.Count - about.human.Length} finger bones that Unity left out");
            about.human = known.ToArray();
            m.humanDescription = about;
            m.SaveAndReimport();
            return true;
        }

        public static void AllFingers()
        {
            for (int i = 0; i < Characters.GetLength(0); i++) Fingers(Characters[i, 0]);
        }

        /// <summary>Whose folder a clip is in: "sherini" for Animations/sherini/sherini_walk.fbx, and "sheru" for the top folder.</summary>
        static string OwnerOf(string clipPath)
        {
            var words = clipPath.Substring((Art + "Animations/").Length).Split('/');
            if (words.Length < 2) return "sheru";
            for (int i = 0; i < Characters.GetLength(0); i++) if (Characters[i, 1] == words[0]) return Characters[i, 0];
            return words[0];
        }

        /// <summary>Add one when a rule here changes, or files that are already imported keep the old settings.</summary>
        public override uint GetVersion() => 5;

        void OnPreprocessModel()
        {
            if (!assetPath.StartsWith(Art)) return;
            var m = (ModelImporter)assetImporter;
            m.importCameras = m.importLights = false;
            m.importBlendShapes = false;
            m.materialImportMode = ModelImporterMaterialImportMode.ImportViaMaterialDescription;
            m.meshCompression = ModelImporterMeshCompression.Low;
            if (assetPath.StartsWith(Art + "places/"))
            {
                m.meshCompression = ModelImporterMeshCompression.Off;       // the tiles repeat often, and rounded UVs would shift them
                m.importTangents = ModelImporterTangents.CalculateMikk;
            }
            m.isReadable = assetPath.Contains("/car_") || assetPath.Contains("/bike_");         // crashes push their metal in
            bool clip = assetPath.StartsWith(Art + "Animations/");
            bool character = !clip && IsCharacter(assetPath);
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
                var owner = OwnerOf(assetPath);
                var avatar = AssetDatabase.LoadAssetAtPath<Avatar>($"{Art}{owner}/{owner}.fbx");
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
                c.loopTime = OwnerOf(assetPath) == "sheru" ? Loops(name) : LoopsForOthers(name);
                c.lockRootRotation = c.lockRootHeightY = c.lockRootPositionXZ = true;
                c.keepOriginalOrientation = c.keepOriginalPositionY = c.keepOriginalPositionXZ = true;
            }
            m.clipAnimations = clips;
        }

        static bool Loops(string clip)
        {
            if (clip.EndsWith("_idle")) return true;
            if (clip.Contains("_auction_"))
            {
                foreach (var word in new[] { "_sit", "_calm", "_boss", "_slow", "_whisper", "_photo", "_ovation", "_talk" }) if (clip.EndsWith(word)) return true;
                return false;
            }
            foreach (var word in new[] { "_start", "_stop", "_to_", "jump_air", "jump_land", "turn_", "roar", "punch", "kick", "get_", "door_", "case_", "keys_", "phone_take", "phone_put", "wave", "look_around", "dizzy", "hit_", "block_hit", "finisher", "box_", "kb_", "hero_", "lion_", "stagger", "fall_back", "throw", "dodge", "swim_dive", "swim_up", "splash_in", "climb_out", "shake_dry", "sit_down", "seat_turn", "lie_down", "wake_up", "wash_", "brush_teeth_end", "towel_dry" })
                if (clip.Contains(word)) return false;
            return true;
        }

        /// <summary>The others have many gestures that play once, so here the few clips that go round are named.</summary>
        static bool LoopsForOthers(string clip)
        {
            foreach (var word in new[] { "_idle", "_walk", "_skip", "_run", "_sprint", "_listen" }) if (clip.EndsWith(word)) return true;
            return clip.Contains("_talk_");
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
            if (assetPath.StartsWith(Art + "places/places_"))
            {
                Tiles(t);
                return;
            }
            bool normal = assetPath.EndsWith("_normal.png");
            bool data = assetPath.EndsWith("_mask.png") || assetPath.EndsWith("_orm.png") || assetPath.EndsWith("_bake.png");
            if (assetPath.StartsWith(Art + "places/") && assetPath.EndsWith("_bake.png"))
                t.wrapMode = TextureWrapMode.Clamp; // UV2 is unique. Do not bleed dirt from the opposite edge.
            if (assetPath.Contains("/light_"))
            {
                data = true;
                t.wrapMode = TextureWrapMode.Clamp;
                t.alphaSource = TextureImporterAlphaSource.None;
            }
            if (normal) t.textureType = TextureImporterType.NormalMap;
            t.sRGBTexture = !normal && !data;
            t.mipmapEnabled = true;
            t.streamingMipmaps = !LiteAssets.FixedChain(assetPath);
            // The road lies right in front of the camera, and the whole city shares one facade picture
            bool road = assetPath.Contains("/tex_asphalt") || assetPath.Contains("/tex_concrete") || assetPath.Contains("/tex_lane_paving") || assetPath.Contains("/city_street");
            bool facade = assetPath.Contains("/city_facade");
            t.anisoLevel = road ? 8 : assetPath.Contains("/tex_") || assetPath.Contains("/town_") || facade ? 4 : 1;
            if (assetPath.EndsWith("/town_decals_basecolor.png")) t.alphaIsTransparency = true;
            t.maxTextureSize = facade ? 4096 : 2048;
            // ASTC works on every phone the game supports. Colour gets more detail than the other maps.
            t.SetPlatformTextureSettings(new TextureImporterPlatformSettings
            {
                name = "Android",
                overridden = true,
                maxTextureSize = facade ? 4096 : road || assetPath.Contains("/sheru/") || assetPath.EndsWith("_bake.png") || assetPath.EndsWith("/light_hall.png") || assetPath.EndsWith("/light_workshop.png") || assetPath.EndsWith("/light_tearoom.png") || assetPath.EndsWith("/light_auctionhall.png") || assetPath.Contains("/town_pictures") ? 2048 : 1024,
                format = normal ? TextureImporterFormat.ASTC_5x5 : TextureImporterFormat.ASTC_6x6
            });
        }

        /// <summary>The pictures all 36 places share: 16 x 9 tiles that become a stack, so that each tile can repeat by itself.</summary>
        void Tiles(TextureImporter t)
        {
            bool normal = assetPath.EndsWith("_normal.png");
            t.textureType = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            t.textureShape = TextureImporterShape.Texture2DArray;
            var s = new TextureImporterSettings();
            t.ReadTextureSettings(s);
            s.flipbookColumns = 16;
            s.flipbookRows = 9;
            t.SetTextureSettings(s);
            t.npotScale = TextureImporterNPOTScale.None; // keep nine complete rows in the 8192 x 4608 source
            t.sRGBTexture = assetPath.EndsWith("_basecolor.png");
            t.mipmapEnabled = true;
            t.wrapMode = TextureWrapMode.Repeat;
            t.anisoLevel = 4;
            t.maxTextureSize = 8192;
            t.SetPlatformTextureSettings(new TextureImporterPlatformSettings
            {
                name = "Android",
                overridden = true,
                maxTextureSize = 4096,                          // 256 for each tile, about 27 MB for all three
                format = normal ? TextureImporterFormat.ASTC_5x5 : TextureImporterFormat.ASTC_6x6
            });
        }

        void OnPostprocessTexture2DArray(Texture2DArray tiles)
        {
            if (!assetPath.StartsWith(Art + "places/places_")) return;
            if (tiles.depth != 16 * 9 || tiles.width != tiles.height)
            {
                Debug.LogError($"SHERU: {assetPath} must import as 144 square tiles, got {tiles.width}x{tiles.height}x{tiles.depth}.");
                return;
            }
            if (assetPath != Art + "places/places_mask.png") return;
            // Tools/places/ext.py fills green in fields 0..129 and leaves 130..143 empty.
            // A bottom-first import exchanges field 2 with 130. Check before compression.
            bool Filled(int slice) => tiles.GetPixels32(slice)[0].g != 0;
            if (!Filled(2) || !Filled(129) || Filled(130))
                Debug.LogError("SHERU: places mask fields are out of order or missing. Expect 130 tiles from top left, then 14 empty fields.");
        }
    }
}
