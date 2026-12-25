using System.IO;
using UnityEditor;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    public partial class CityPart
    {
        public override Texture2D DrawnMap(out Rect area)
        {
            area=new Rect(-1000,-1380,2000,2000);
            var tex=new Texture2D(2,2,TextureFormat.RGB24,false);
            tex.LoadImage(File.ReadAllBytes(Art("route_map.png")));
            tex.filterMode=FilterMode.Bilinear;
            tex.wrapMode=TextureWrapMode.Clamp;
            tex.name="Sheru City";
            var format=EditorUserBuildSettings.activeBuildTarget==BuildTarget.Android?TextureFormat.ASTC_8x8:TextureFormat.DXT1;
            EditorUtility.CompressTexture(tex,format,TextureCompressionQuality.Normal);
            tex.Apply(false,true);
            const string path=Generated+"city_chart.asset";
            var old=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if(!old){AssetDatabase.CreateAsset(tex,path);return tex;}
            EditorUtility.CopySerialized(tex,old);
            EditorUtility.SetDirty(old);
            Object.DestroyImmediate(tex);return old;
        }
    }
}
