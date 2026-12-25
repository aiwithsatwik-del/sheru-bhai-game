using System.Collections;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Records all films of the auction house, one picture for every 1/30 second, and then closes the game.
    /// It only wakes up when the game is started like this: SheruBhai.exe -auctiontest C:\some\folder -screen-width 1280 -screen-height 720 -screen-fullscreen 0
    /// sounds.csv says which sound begins at which picture. Tools/auction_video.py makes a video from both.
    /// </summary>
    [DefaultExecutionOrder(1000)]
    public class AuctionTest : MonoBehaviour
    {
        string folder;
        int frame;
        bool recording;
        readonly StringBuilder heard = new StringBuilder("picture,sound,loud,from\n");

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
            Time.captureFramerate = 30;
            AuctionFilm.Heard = (name, loud, from) => heard.AppendLine(string.Format(CultureInfo.InvariantCulture, "{0},{1},{2:0.00},{3:0.00}", frame, name, loud, from));
            recording = true;
            StartCoroutine(Pictures());
            yield return auction.StartCoroutine(auction.Demo());
            yield return new WaitForSeconds(1);
            recording = false;
            AuctionFilm.Heard = null;
            File.WriteAllText(Path.Combine(folder, "sounds.csv"), heard.ToString());
            Debug.Log("SHERU auction test: " + frame + " pictures");
            Application.Quit();
        }

        IEnumerator Pictures()
        {
            var end = new WaitForEndOfFrame();
            while (recording)
            {
                yield return end;
                var picture = ScreenCapture.CaptureScreenshotAsTexture();
                File.WriteAllBytes(Path.Combine(folder, frame.ToString("00000") + ".jpg"), picture.EncodeToJPG(82));
                Destroy(picture);
                frame++;
            }
        }
    }
}
