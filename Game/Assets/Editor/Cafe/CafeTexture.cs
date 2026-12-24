using UnityEditor;

namespace SheruBhai.EditorTools
{
    internal sealed class CafeTexture : AssetPostprocessor
    {
        void OnPreprocessTexture()
        {
            if(!assetPath.StartsWith("Assets/Resources/Cafe/")) return;
            var t=(TextureImporter)assetImporter;
            if(assetPath.EndsWith("_normal.png")) t.textureType=TextureImporterType.NormalMap;
            t.maxTextureSize=1024;
            t.mipmapEnabled=true;
            t.wrapMode=UnityEngine.TextureWrapMode.Clamp;
            t.alphaSource=TextureImporterAlphaSource.None;
            t.isReadable=assetPath.EndsWith("_dye.png") || assetPath.EndsWith("news_van_basecolor.png");
        }
    }
}
