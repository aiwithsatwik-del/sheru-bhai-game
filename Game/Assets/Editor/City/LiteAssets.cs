using System.IO;
using UnityEngine;
using UnityEditor;

namespace SheruBhai.EditorTools
{
    public static class LiteAssets
    {
        public const string Scenery="City surfaces";
        public static void Prepare()
        {
            if(!TextureMipmapLimitGroups.HasGroup(Scenery))TextureMipmapLimitGroups.CreateGroup(Scenery);
            // The procedural DXT/ASTC assets default to ignoring the quality limit.
            // Opt in on the generated assets, including earlier cached bakes.
            foreach(var guid in AssetDatabase.FindAssets("t:Texture2D", new[]{"Assets/Settings/Generated"}))
            {
                var path=AssetDatabase.GUIDToAssetPath(guid);
                if(!path.EndsWith(".asset"))continue;
                var tex=AssetDatabase.LoadAssetAtPath<Texture2D>(path);
                if(!tex || tex.mipmapCount<=1 || Mathf.Max(tex.width,tex.height)<=512)continue;
                var s=new SerializedObject(tex);
                s.FindProperty("m_IgnoreMipmapLimit").boolValue=false;
                s.FindProperty("m_MipmapLimitGroupName").stringValue=Scenery;
                s.ApplyModifiedPropertiesWithoutUndo();
            }
            // Existing imports also need the new player compression rules.
            foreach(var id in AssetDatabase.FindAssets("t:AudioClip",new[]{"Assets/Resources","Assets/Art"}))
            {
                string path=AssetDatabase.GUIDToAssetPath(id);
                if(AssetImporter.GetAtPath(path) is AudioImporter a && Sound(a))a.SaveAndReimport();
            }
        }
        public static bool Sound(AudioImporter importer)
        {
            var p=importer.assetPath;
            if(!File.Exists(p))return false;
            var how=importer.defaultSampleSettings;
            long bytes=new FileInfo(p).Length;
            bool longForm=bytes>=1000000 || p.StartsWith("Assets/Resources/Radio/") && bytes>200000;
            var type=longForm?AudioClipLoadType.Streaming:AudioClipLoadType.CompressedInMemory;
            if(how.loadType==type && how.compressionFormat==AudioCompressionFormat.Vorbis)return false;
            how.loadType=type;
            how.compressionFormat=AudioCompressionFormat.Vorbis;
            how.quality=longForm?.54f:.66f;
            importer.defaultSampleSettings=how;
            return true;
        }
    }
    public class LiteAudioImport:AssetPostprocessor
    {
        public override int GetPostprocessOrder()=>100;
        void OnPreprocessAudio()
        {
            if(assetPath.StartsWith("Assets/Art/")||assetPath.StartsWith("Assets/Resources/"))
                LiteAssets.Sound((AudioImporter)assetImporter);
        }
    }
}
