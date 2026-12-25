using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using Unity.Profiling;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Records all films of the auction house, one picture for every 1/30 second, and then closes the game.
    /// It only wakes up when the game is started like this: SheruBhai.exe -auctiontest C:\some\folder -screen-width 1280 -screen-height 720 -screen-fullscreen 0
    /// "-auctionevery 10" keeps only each tenth picture. "-auctionspeed" makes no pictures and writes speed.csv: pictures per second and triangles of each shot.
    /// shots.csv says which film and shot each picture belongs to, and sounds.csv says which sound begins at which picture. Tools/auction_video.py makes a video from both.
    /// </summary>
    [DefaultExecutionOrder(1000)]
    public class AuctionTest : MonoBehaviour
    {
        string folder;
        int frame, every = 1;
        bool recording;
        readonly StringBuilder heard = new StringBuilder("picture,sound,loud,from\n"), shots = new StringBuilder("picture,film,shot,part\n");
        readonly Dictionary<string, List<float>> times = new Dictionary<string, List<float>>();
        readonly Dictionary<string, long> most = new Dictionary<string, long>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Wake()
        {
            var words = System.Environment.GetCommandLineArgs();
            int i = System.Array.IndexOf(words, "-auctiontest");
            if (i < 0) return;
            new GameObject("Auction test").AddComponent<AuctionTest>().folder = i + 1 < words.Length ? words[i + 1] : Path.Combine(Application.persistentDataPath, "AuctionTest");
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(folder);
            Application.runInBackground = true;
            yield return new WaitForSecondsRealtime(3);
            var auction = FindAnyObjectByType<Auction>();
            var player = Game.Instance.player;
            QualitySettings.SetQualityLevel(2);
            Random.InitState(7);
            player.Teleport(auction.door.position, auction.door.rotation);
            yield return new WaitForSecondsRealtime(2);
            var words = System.Environment.GetCommandLineArgs();
            int e = System.Array.IndexOf(words, "-auctionevery");
            if (e > 0) every = Mathf.Max(1, int.Parse(words[e + 1], CultureInfo.InvariantCulture));
            if (words.Contains("-auctionspeed"))
            {
                QualitySettings.vSyncCount = 0;
                Application.targetFrameRate = -1;
                recording = true;
                StartCoroutine(Speed(auction));
                yield return auction.StartCoroutine(auction.Demo());
                recording = false;
                var text = new StringBuilder("film,shot,average fps,slowest 1% fps,most triangles\n");
                foreach (var (shot, t) in times)
                    text.AppendLine(string.Format(CultureInfo.InvariantCulture, "{0},{1:0},{2:0},{3}", shot, t.Count / t.Sum(), 1 / t.OrderByDescending(x => x).ElementAt(t.Count / 100), most[shot]));
                File.WriteAllText(Path.Combine(folder, "speed.csv"), text.ToString());
                Application.Quit();
                yield break;
            }
            Time.captureFramerate = 30;
            AuctionFilm.Heard = (name, loud, from) => heard.AppendLine(string.Format(CultureInfo.InvariantCulture, "{0},{1},{2:0.00},{3:0.00}", frame, name, loud, from));
            recording = true;
            StartCoroutine(Pictures(auction));
            yield return auction.StartCoroutine(auction.Demo());
            yield return new WaitForSeconds(1);
            recording = false;
            AuctionFilm.Heard = null;
            File.WriteAllText(Path.Combine(folder, "sounds.csv"), heard.ToString());
            File.WriteAllText(Path.Combine(folder, "shots.csv"), shots.ToString());
            Debug.Log("SHERU auction test: " + frame + " pictures");
            Application.Quit();
        }

        IEnumerator Speed(Auction auction)
        {
            using var triangles = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
            while (recording)
            {
                yield return null;
                var shot = auction.film.Showing;
                if (shot == "") continue;
                if (!times.ContainsKey(shot))
                {
                    times[shot] = new List<float>();
                    most[shot] = 0;
                }
                times[shot].Add(Time.unscaledDeltaTime);
                most[shot] = System.Math.Max(most[shot], triangles.LastValue);
            }
        }

        IEnumerator Pictures(Auction auction)
        {
            var end = new WaitForEndOfFrame();
            while (recording)
            {
                yield return end;
                shots.AppendLine(frame + "," + auction.film.Showing + "," + auction.film.Part.ToString("0.00", CultureInfo.InvariantCulture));
                if (frame % every != 0)
                {
                    frame++;
                    continue;
                }
                var picture = ScreenCapture.CaptureScreenshotAsTexture();
                File.WriteAllBytes(Path.Combine(folder, frame.ToString("00000") + ".jpg"), picture.EncodeToJPG(82));
                Destroy(picture);
                frame++;
            }
        }
    }
}
