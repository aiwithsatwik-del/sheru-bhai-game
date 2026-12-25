using UnityEditor;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    /// <summary>The radio's long songs are read from the disk while they play. Unpacked in memory, each would take about 16 MB of a budget phone.</summary>
    public class RadioImport : AssetPostprocessor
    {
        void OnPreprocessAudio()
        {
            if (!assetPath.StartsWith("Assets/Resources/Radio/")) return;
            var audio = (AudioImporter)assetImporter;
            var how = audio.defaultSampleSettings;
            bool song = new System.IO.FileInfo(assetPath).Length > 200000;
            how.loadType = song ? AudioClipLoadType.Streaming : AudioClipLoadType.DecompressOnLoad;
            how.compressionFormat = AudioCompressionFormat.Vorbis;
            how.quality = .55f;
            audio.defaultSampleSettings = how;
        }
    }
}
