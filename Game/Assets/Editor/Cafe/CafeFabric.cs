using UnityEditor;
using UnityEngine;
using System.IO;
namespace SheruBhai.EditorTools
{
    static class CafeFabric
    {
        const string Source="../Art/Textures/cafe_host_tripo/cafe_host_tripo_";
        const string Output="Assets/Resources/Cafe/cafe_host_tripo_";
        public static void Bake()
        {
            Texture2D Read(string key)
            {
                var tex=new Texture2D(2,2,TextureFormat.RGBA32,false,true);
                tex.LoadImage(File.ReadAllBytes(Source+key+".png"));
                return tex;
            }
            var original=Read("basecolor");var fine=Read("detail");var packed=Read("orm");
            int size=2048;
            var result=new Color32[size*size];var mask=new Color32[result.Length];
            for(int y=0;y<size;y++)for(int x=0;x<size;x++)
            {
                float u=(x+.5f)/size,v=(y+.5f)/size;
                Color a=original.GetPixelBilinear(u,v),b=fine.GetPixelBilinear(u,v),orm=packed.GetPixelBilinear(u,v);
                var delta=a-b;
                // Trust the original UV bake at seam displacements and around small facial features.
                float error=Mathf.Sqrt(delta.r*delta.r+delta.g*delta.g+delta.b*delta.b);
                float blend=Mathf.SmoothStep(.93f,.015f,Mathf.InverseLerp(.13f,.48f,error));
                if((v<.16f || (v>.60f && v<.74f && u>.82f) || (v>.29f && v<.45f && u<.16f)))blend*=.35f;
                var paint=Color.Lerp(a,b,blend);
                paint.a=1;
                result[y*size+x]=paint;
                float gold=Mathf.Clamp01((paint.r-paint.b-.22f)*7)*Mathf.Clamp01((paint.g-.39f)*9);
                float silk=Mathf.Clamp01((paint.g-paint.r)*5);
                float gloss=Mathf.Clamp(.85f-orm.g*.81f+silk*.09f+gold*.19f,.13f,.63f);
                mask[y*size+x]=new Color(Mathf.Max(orm.b,gold*.48f),orm.r,0,gloss);
            }
            void Save(string name,Color32[] pixels,bool linear)
            {
                var tex=new Texture2D(size,size,TextureFormat.RGBA32,false,linear);
                tex.SetPixels32(pixels);tex.Apply();
                string path=Output+name+".png";
                File.WriteAllBytes(path,tex.EncodeToPNG());
                Object.DestroyImmediate(tex);
                AssetDatabase.ImportAsset(path,ImportAssetOptions.ForceSynchronousImport);
                var imp=(TextureImporter)AssetImporter.GetAtPath(path);
                imp.sRGBTexture=!linear;imp.maxTextureSize=2048;imp.anisoLevel=4;
                imp.textureCompression=TextureImporterCompression.CompressedHQ;
                imp.SaveAndReimport();
            }
            Save("woven",result,false);Save("mask",mask,true);
            Object.DestroyImmediate(original);Object.DestroyImmediate(fine);Object.DestroyImmediate(packed);
        }
    }
}
