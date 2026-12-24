using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Watches Sheru walk and run in the real game and measures how far his planted feet slide.
    /// It only wakes up when the game is started like this: SheruBhai.exe -motiontest C:\some\folder
    /// It saves report.txt and one side and one front picture for every 1/30 second, and then closes the game.
    /// </summary>
    [DefaultExecutionOrder(1000)]
    public class MotionTest : MonoBehaviour
    {
        const int Rate = 30, Pictures = 24;
        string folder;
        Player player;
        Transform[] toes;
        Camera cam;
        Vector2 push;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Wake()
        {
            var words = System.Environment.GetCommandLineArgs();
            int i = System.Array.IndexOf(words, "-motiontest");
            if (i < 0) return;
            var test = new GameObject("Motion test").AddComponent<MotionTest>();
            test.folder = i + 1 < words.Length ? words[i + 1] : Path.Combine(Application.persistentDataPath, "MotionTest");
        }

        void Update() => GameInput.TouchMove = push;        // the player reads it in the next frame

        IEnumerator Start()
        {
            Directory.CreateDirectory(folder);
            yield return new WaitForSecondsRealtime(3);
            player = Game.Instance.player;
            foreach (var ui in FindObjectsByType<UnityEngine.UIElements.UIDocument>()) ui.rootVisualElement.style.display = UnityEngine.UIElements.DisplayStyle.None;
            var animator = player.model.GetComponentInChildren<Animator>();
            toes = new[] { animator.GetBoneTransform(HumanBodyBones.LeftToes), animator.GetBoneTransform(HumanBodyBones.RightToes) };

            // A long, flat floor high above the map, so nothing is in the way
            var floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
            floor.transform.position = new Vector3(0, 79.9f, 60);
            floor.transform.localScale = new Vector3(6, .2f, 160);
            cam = new GameObject("Side camera").AddComponent<Camera>();
            cam.depth = 50;
            cam.fieldOfView = 22;

            var report = new StringBuilder();
            report.AppendLine($"clip speeds read by the game: walk {player.clips.speeds.walk}, run {player.clips.speeds.run}, sprint {player.clips.speeds.sprint}");
            Time.captureFramerate = Rate;
            // How far the stick is pushed. Between a walk and a full run the game mixes two clips.
            yield return Watch("walk", .413f, 1, report);
            yield return Watch("jog", .7f, 1, report);
            yield return Watch("run", 1, 1, report);
            yield return Watch("sprint", 1, 1.53f, report);
            if (player.Swim.Ready) yield return Water(report);
            File.WriteAllText(Path.Combine(folder, "report.txt"), report.ToString());
            Debug.Log("SHERU motion test\n" + report);
            Application.Quit();
        }

        /// <summary>The same for swimming, in the sea: pictures from the side, from behind and from the front, just above the water.</summary>
        IEnumerator Water(StringBuilder report)
        {
            foreach (var (name, stick, run, down) in new[] { ("swim_idle", 0f, false, false), ("swim_slow", .5f, false, false), ("swim", 1f, false, false), ("swim_fast", 1f, true, false), ("swim_under", 1f, false, true) })
            {
                push = Vector2.zero;
                player.runBoost = 1;
                player.Teleport(new Vector3(0, World.SeaLevel - 1.5f, 150), Quaternion.identity);
                Game.Instance.follow.Snap();
                yield return new WaitForSeconds(1);
                push = new Vector2(0, stick);
                GameInput.TouchRun = run;
                GameInput.TouchDown = down;
                yield return new WaitForSeconds(down ? .9f : 0);
                GameInput.TouchDown = false;
                yield return new WaitForSeconds(2.5f);
                var end = new WaitForEndOfFrame();
                float from = player.transform.position.z, high = float.MinValue, low = float.MaxValue;
                for (int view = 0; view < 3; view++)
                    for (int i = 0; i < Pictures; i++)
                    {
                        var at = player.transform.position + Vector3.up * 1.35f;
                        cam.transform.position = at + (view == 0 ? Vector3.right * 6.5f : (view == 1 ? Vector3.back : Vector3.forward) * 6) + Vector3.up * (down ? 0 : 1.3f);
                        cam.transform.LookAt(at);
                        yield return end;
                        high = Mathf.Max(high, player.transform.position.y);
                        low = Mathf.Min(low, player.transform.position.y);
                        var picture = ScreenCapture.CaptureScreenshotAsTexture();
                        File.WriteAllBytes(Path.Combine(folder, $"{name}_{(view == 0 ? "side" : view == 1 ? "back" : "front")}_{i:00}.jpg"), picture.EncodeToJPG(85));
                        Destroy(picture);
                    }
                float pace = (player.transform.position.z - from) / (3 * Pictures) * Rate;
                report.AppendLine(string.Format(CultureInfo.InvariantCulture, "{0}: moves {1:0.00} m/s, clip {2}, in water {3}, goes up and down {4:0.0} cm", name, pace, player.clips.Playing, player.Swim.InWater, (high - low) * 100));
                GameInput.TouchRun = false;
            }
            push = Vector2.zero;
        }

        IEnumerator Watch(string name, float stick, float boost, StringBuilder report)
        {
            push = Vector2.zero;
            player.runBoost = boost;
            player.Teleport(new Vector3(0, 80.1f, 0), Quaternion.identity);
            Game.Instance.follow.Snap();
            yield return new WaitForSeconds(.6f);
            push = new Vector2(0, stick);
            yield return new WaitForSeconds(1.2f);          // up to speed, and the clips have finished blending

            var end = new WaitForEndOfFrame();
            var feet = new List<Vector3>[] { new List<Vector3>(), new List<Vector3>() };
            var body = new List<float>();
            for (int i = 0; i < 60; i++)
            {
                yield return end;
                for (int f = 0; f < 2; f++) feet[f].Add(toes[f].position);
                body.Add(player.transform.position.z);
            }
            for (int view = 0; view < 2; view++)
                for (int i = 0; i < Pictures; i++)
                {
                    var at = player.transform.position + Vector3.up;
                    cam.transform.position = at + (view == 0 ? Vector3.right : Vector3.forward) * 6.5f;
                    cam.transform.LookAt(at);
                    yield return end;
                    var picture = ScreenCapture.CaptureScreenshotAsTexture();
                    File.WriteAllBytes(Path.Combine(folder, $"{name}_{(view == 0 ? "side" : "front")}_{i:00}.jpg"), picture.EncodeToJPG(85));
                    Destroy(picture);
                }
            push = Vector2.zero;

            float pace = (body[body.Count - 1] - body[0]) / (body.Count - 1) * Rate;
            report.Append(string.Format(CultureInfo.InvariantCulture, "{0}: body moves {1:0.00} m/s, clip {2}", name, pace, player.clips.Playing));
            for (int f = 0; f < 2; f++)
            {
                float low = float.MaxValue, slid = 0, worst = 0;
                int still = 0;
                foreach (var p in feet[f]) low = Mathf.Min(low, p.y);
                for (int i = 1; i < feet[f].Count; i++)
                {
                    if (feet[f][i].y > low + .012f || feet[f][i - 1].y > low + .012f) continue;
                    float moved = feet[f][i].z - feet[f][i - 1].z;
                    slid += moved;
                    worst = Mathf.Max(worst, Mathf.Abs(moved));
                    still++;
                }
                report.Append(string.Format(CultureInfo.InvariantCulture, " | {0} foot: planted {1} of {2} frames, slides {3:0.0} cm a second, worst {4:0.0} cm in one frame",
                    f == 0 ? "left" : "right", still, feet[f].Count - 1, slid / Mathf.Max(1, still) * Rate * 100, worst * 100));
            }
            report.AppendLine();
        }
    }
}
