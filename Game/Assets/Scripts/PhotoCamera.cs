using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>Takes pictures without buttons on them and keeps the newest ones in the game's own folder.</summary>
    public class PhotoCamera : MonoBehaviour
    {
        const int Most = 24;

        static string Folder => Path.Combine(Application.persistentDataPath, "Photos");

        /// <summary>Newest first.</summary>
        public static List<string> Files()
        {
            var files = new List<string>();
            if (Directory.Exists(Folder)) files.AddRange(Directory.GetFiles(Folder, "*.jpg"));
            files.Sort((a, b) => string.CompareOrdinal(b, a));
            return files;
        }

        public void Take(System.Action hide, System.Action show) => StartCoroutine(Shoot(hide, show));

        IEnumerator Shoot(System.Action hide, System.Action show)
        {
            hide();
            yield return null;
            yield return new WaitForEndOfFrame();
            var picture = ScreenCapture.CaptureScreenshotAsTexture();
            try
            {
                Directory.CreateDirectory(Folder);
                File.WriteAllBytes(Path.Combine(Folder, System.DateTime.Now.ToString("yyyyMMdd_HHmmss_fff") + ".jpg"), picture.EncodeToJPG(88));
                var files = Files();
                for (int i = Most; i < files.Count; i++) File.Delete(files[i]);
            }
            catch (IOException e)
            {
                Debug.LogWarning("SHERU: the photo could not be saved: " + e.Message);
            }
            Destroy(picture);
            show();
        }

        public static Texture2D Load(string file)
        {
            var t = new Texture2D(2, 2, TextureFormat.RGB24, false);
            t.LoadImage(File.ReadAllBytes(file), true);
            return t;
        }
    }
}
