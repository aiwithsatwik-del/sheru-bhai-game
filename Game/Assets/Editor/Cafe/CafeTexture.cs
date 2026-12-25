using UnityEditor;

namespace SheruBhai.EditorTools
{
    internal sealed class CafeTexture : AssetPostprocessor
    {
        public override uint GetVersion() => 2;
        void OnPreprocessTexture()
        {
            if(!assetPath.StartsWith("Assets/Resources/Cafe/")) return;
            var t=(TextureImporter)assetImporter;
            bool mask=assetPath.EndsWith("_mask.png");
            bool detail=mask || assetPath.EndsWith("_woven.png");
            if(assetPath.EndsWith("_normal.png"))t.textureType=TextureImporterType.NormalMap;
            if(mask)t.sRGBTexture=false;
            t.maxTextureSize=detail?2048:1024;
            t.mipmapEnabled=true;
            t.wrapMode=UnityEngine.TextureWrapMode.Clamp;
            t.alphaSource=mask?TextureImporterAlphaSource.FromInput:TextureImporterAlphaSource.None;
            if(detail){t.anisoLevel=4;t.textureCompression=TextureImporterCompression.CompressedHQ;}
            t.isReadable=assetPath.EndsWith("_dye.png") || assetPath.EndsWith("news_van_basecolor.png");
        }
    }
}
