using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    // A player can be rebuilt without regenerating the map.
    sealed class CafeBuildMaterials : UnityEditor.Build.IPreprocessBuildWithReport
    {
        public int callbackOrder => 0;
        public void OnPreprocessBuild(UnityEditor.Build.Reporting.BuildReport report)
        {
            CafePart.KeepPeopleVisible(Shader.Find("Universal Render Pipeline/Lit"));
        }
    }

    public sealed class CafePart : MapPart
    {
        public override int Order => 300;
        public override void Build(Transform map) { }

        // Quoted commas and doubled quotation marks occur in the dialogue sheet.
        static string[] Fields(string row)
        {
            var cells=new List<string>();
            bool quoted=false;
            var part=new System.Text.StringBuilder();
            for(int i=0;i<row.Length;i++)
            {
                char c=row[i];
                if(c=='"')
                {
                    if(quoted && i+1<row.Length && row[i+1]=='"') { part.Append(c); i++; }
                    else quoted=!quoted;
                }
                else if(!quoted && c==',') { cells.Add(part.ToString()); part.Clear(); }
                else part.Append(c);
            }
            cells.Add(part.ToString());
            return cells.ToArray();
        }
        public override void Connect(Game game)
        {
            var cafe=new GameObject("Coast Cafe Service").AddComponent<Cafe>();
            cafe.game=game;
            cafe.lit=Shader.Find("Universal Render Pipeline/Lit");
            KeepPeopleVisible(cafe.lit);
            CafeDress.Build(cafe);
            cafe.telugu=AssetDatabase.LoadAssetAtPath<Font>("Assets/UI/Fonts/AnekTelugu-SemiBold.ttf");
            foreach(var row in File.ReadAllLines("../Dialogue/Telugu/cafe_lines.csv"))
            {
                if(row.StartsWith("file,") || string.IsNullOrWhiteSpace(row)) continue;
                var c=Fields(row);
                if(c.Length!=6) throw new InvalidDataException(row);
                cafe.lines.Add(new Cafe.Line { id=c[0],speaker=c[1],mood=c[3],text=c[4] });
            }
            foreach(var point in SceneBuilder.Places())
                if(point.name=="cafe_seller") cafe.counter=point.at;
            var items=JsonUtility.FromJson<CafeMenu.Listing>(File.ReadAllText("Assets/Resources/Cafe/menu.json")).items;
            const string path="Assets/Art/cafe_food/";
            cafe.trays=Array.ConvertAll(new[]{"medium","large","feast"},s=>AssetDatabase.LoadAssetAtPath<GameObject>(path+"tray_"+s+".fbx"));
            cafe.pan=AssetDatabase.LoadAssetAtPath<GameObject>(path+"pan.fbx");
            foreach(var item in items)
            {
                cafe.icons.Add(AssetDatabase.LoadAssetAtPath<Texture2D>(path+"food_"+item.key+".png"));
                cafe.plates.Add(AssetDatabase.LoadAssetAtPath<GameObject>(path+item.key+".fbx"));
                cafe.empty.Add(AssetDatabase.LoadAssetAtPath<GameObject>(path+item.key+"_empty.fbx"));
            }
            cafe.food=AssetDatabase.LoadAssetAtPath<Texture2D>(path+"cafe_food_basecolor.png");
            if(!cafe.pan || Array.Exists(cafe.trays,t=>!t) || !cafe.lit || !cafe.telugu || !cafe.food || cafe.plates.Contains(null) || cafe.icons.Contains(null) || cafe.empty.Contains(null))
                throw new Exception("Coast Café assets incomplete");
            Debug.Log($"CAFE3 connected {cafe.lines.Count} lines, {items.Length} items, register {cafe.counter}");
        }
        // Keep the exact keyword sets requested by materials made in play.
        // Scene generation and incremental builds both need these Resources assets.
        internal static void KeepPeopleVisible(Shader lit)
        {
            Material Keep(string name,Shader shader)
            {
                if(!shader)throw new Exception("Missing shader for "+name);
                string path="Assets/Resources/Cafe/"+name+".mat";
                var material=AssetDatabase.LoadAssetAtPath<Material>(path);
                if(!material){material=new Material(shader);AssetDatabase.CreateAsset(material,path);}
                material.shader=shader;
                material.shaderKeywords=Array.Empty<string>();
                EditorUtility.SetDirty(material);
                return material;
            }
            Texture2D Texture(string name)
            {
                var t=AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Resources/Cafe/"+name+".png");
                if(!t)throw new Exception("Missing cafe texture "+name);
                return t;
            }
            Keep("PlainLit",lit); // food, mouths and untextured props
            Keep("Mist",Resources.Load<Shader>("Cafe/Soft"));
            Keep("RimFinish",Shader.Find("Sheru/Finish")); // CustomLook removes _DETAIL
            var people=Keep("PeopleLit",lit);
            people.SetTexture("_BumpMap",Texture("cafe_chef_tripo_normal"));
            people.EnableKeyword("_NORMALMAP");
            var host=Keep("HostLit",lit);
            var mask=Texture("cafe_host_tripo_mask");
            host.SetTexture("_BumpMap",Texture("cafe_host_tripo_normal"));
            host.SetTexture("_MetallicGlossMap",mask);
            host.SetTexture("_OcclusionMap",mask);
            host.EnableKeyword("_NORMALMAP");
            host.EnableKeyword("_METALLICSPECGLOSSMAP");
            host.EnableKeyword("_OCCLUSIONMAP");
            var lamp=Keep("LampLit",lit);
            lamp.globalIlluminationFlags=MaterialGlobalIlluminationFlags.None;
            lamp.SetColor("_EmissionColor",Color.white);
            lamp.EnableKeyword("_EMISSION");
            AssetDatabase.SaveAssets();
        }
        public static void FabricTest()
        {
            CafeFabric.Bake();
            RefreshTest();
        }
        static void SeatClips()
        {
            foreach(string suffix in new[]{"seat_slide","seat_turn","sit_down","sit_get_up","sit_idle","sit_nod","sit_relaxed","throne_idle"})
            {
                string name="sheru_"+suffix+".fbx";
                string path="Assets/Art/Animations/"+name;
                if(!File.Exists(path)) File.Copy("../Art/Animations/"+name,path);
            }
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
        }
        public static void TestBuild()
        {
            SeatClips();
            ProjectSetup.All();
            PlayerSettings.productName="Sheru Cafe Three Tests";
            ProjectSetup.BuildWindows();
        }
        public static void RefreshTest()
        {
            SceneBuilder.Build();
            PlayerSettings.productName="Sheru Cafe Three Tests";
            Incremental();
        }
        static void Incremental()
        {
            var result=BuildPipeline.BuildPlayer(new BuildPlayerOptions {
                scenes=new[]{SceneBuilder.ScenePath},
                locationPathName="Builds/Windows/SheruBhai.exe",
                target=BuildTarget.StandaloneWindows64,
                options=BuildOptions.Development | BuildOptions.CompressWithLz4
            });
            Debug.Log("CAFE3 build "+result.summary.result);
            if(result.summary.result!=UnityEditor.Build.Reporting.BuildResult.Succeeded) EditorApplication.Exit(1);
        }
        public static void Windows()
        {
            SeatClips();
            ProjectSetup.All();
            Incremental();
        }
    }
}
