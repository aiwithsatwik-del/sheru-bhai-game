using System.IO;
using UnityEditor;
using UnityEngine;
using static SheruBhai.EditorTools.SceneBuilder;

namespace SheruBhai.EditorTools
{
    /// <summary>
    /// The big island around the city. Its land, roads, sea, towns and plants are made while the game runs, from Resources/City/island.bytes,
    /// island_lots.bytes and world.json (Tools/island makes these). Here they only get their place in the scene and their materials.
    /// Without island.bytes the world stays as small as it was.
    /// </summary>
    public class IslandPart : MapPart
    {
        const string Generated = "Assets/Settings/Generated/";
        static bool There => File.Exists("Assets/Resources/City/island.bytes");

        public override int Order => 50;                       // its map picture is the one that counts
        public override bool Joined => false;
        public override Rect? World => There ? new Rect(-7000, -12000, 14000, 17000) : (Rect?)null;

        public override Texture2D DrawnMap(out Rect area)
        {
            area = new Rect(-8500, -12000, 17000, 17000);      // the world with a strip of sea on both sides, so it is a square
            string file = CityPart.Art("island_map.png");
            if (!There || !File.Exists(file))
            {
                if (There) Debug.LogError("ISLAND: Art/City/island_map.png is missing, so the maps show only the city");
                return null;
            }
            var tex = new Texture2D(2, 2, TextureFormat.RGB24, true);
            tex.LoadImage(File.ReadAllBytes(file));
            tex.filterMode = FilterMode.Trilinear;
            tex.wrapMode = TextureWrapMode.Clamp;
            tex.name = "Sheru Island";
            EditorUtility.CompressTexture(tex, EditorUserBuildSettings.activeBuildTarget == BuildTarget.Android ? TextureFormat.ASTC_6x6 : TextureFormat.DXT1, TextureCompressionQuality.Normal);
            tex.Apply(false, true);
            const string path = Generated + "island_chart.asset";
            var old = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if (!old)
            {
                AssetDatabase.CreateAsset(tex, path);
                return tex;
            }
            EditorUtility.CopySerialized(tex, old);
            EditorUtility.SetDirty(old);
            Object.DestroyImmediate(tex);
            return old;
        }

        static Texture2D Picture(string name) => AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/" + name + ".png");

        /// <summary>A material in a file, because a build only contains the shader variants that some material uses.</summary>
        static Material Own(string name, string shader)
        {
            var s = Shader.Find(shader);
            if (s == null) throw new System.InvalidOperationException("ISLAND: the shader " + shader + " is missing or broken");
            string path = Generated + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) AssetDatabase.CreateAsset(m = new Material(s), path);
            m.shader = s;
            m.CopyPropertiesFromMaterial(new Material(s));
            EditorUtility.SetDirty(m);
            return m;
        }

        static T Put<T>(Transform map, string name) where T : MonoBehaviour => CityPart.Group(map, name).gameObject.AddComponent<T>();

        public override void Build(Transform map)
        {
            if (!There) return;
            map.gameObject.AddComponent<StreamedPart>();       // ViewKeeper leaves all of this alone: each piece knows its own distance

            var city = new CityPart();                          // its road materials are used again, or made now
            var ground = Own("island_land", "Sheru/Island");
            ground.SetTexture("_Grass", Picture("tex_grass_basecolor"));
            ground.SetTexture("_GrassNormal", Picture("tex_grass_normal"));
            ground.SetTexture("_Red", city.FinishRoad("tex_red_earth").GetTexture("_DetailMap"));
            ground.SetTexture("_Rock", Picture("tex_stone_basecolor"));
            ground.SetTexture("_Sand", Picture("tex_sand_basecolor"));
            Put<IslandLand>(map, "Island land").land = ground;

            var roads = Put<IslandRoads>(map, "Island roads");
            roads.road = city.FinishRoad("tex_asphalt");
            roads.paving = city.FinishRoad("tex_concrete");
            roads.dirt = city.FinishRoad("tex_red_earth");
            roads.paint = roads.yellow = city.FinishRoad("city_street");      // the colour of a line is in the mesh
            var steel = Own("island_rail", "Sheru/CityRoad");
            steel.SetTexture("_LargeRoad", roads.road.GetTexture("_LargeRoad"));
            steel.SetTexture("_WearMap", roads.road.GetTexture("_WearMap"));
            steel.SetFloat("_Metallic", .7f);
            steel.SetFloat("_Smoothness", .52f);
            steel.SetFloat("_Outdoor", 1);
            steel.SetFloat("_Wear", .2f);
            steel.SetFloat("_Grime", .25f);
            roads.rail = steel;

            var sea = Own("island_sea", "Sheru/Water");
            sea.SetFloat("_Clear", .5f);
            sea.SetFloat("_Floor", 5);
            sea.SetFloat("_Bright", .12f);
            var dry = IslandWays.City;
            sea.SetVector("_Dry", new Vector4(dry.xMin, dry.yMin, dry.xMax, 93));
            Put<IslandSea>(map, "Island sea").water = sea;

            var facades = AssetDatabase.LoadAssetAtPath<Material>(Generated + "facades.mat");
            if (facades == null) Debug.LogError("ISLAND: facades.mat is missing, so the towns have no walls. CityPart must be built first");
            Put<IslandTown>(map, "Island towns").facade = facades;

            var leaf = Own("island_leaf", "Sheru/IslandLeaf");
            leaf.enableInstancing = true;
            const string leaves = "Assets/Resources/City/island_leaves.png";
            if (AssetImporter.GetAtPath(leaves) is TextureImporter t && (!t.alphaIsTransparency || t.wrapMode != TextureWrapMode.Clamp || t.maxTextureSize != 1024))
            {
                t.sRGBTexture = t.alphaIsTransparency = t.mipmapEnabled = t.mipMapsPreserveCoverage = true;
                t.wrapMode = TextureWrapMode.Clamp;
                t.maxTextureSize = 1024;
                t.SaveAndReimport();
            }
            leaf.SetTexture("_MainTex", AssetDatabase.LoadAssetAtPath<Texture2D>(leaves));
            Put<IslandNature>(map, "Island nature").leaf = leaf;
        }
    }
}
