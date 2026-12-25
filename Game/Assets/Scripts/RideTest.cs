using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Gets on every bike, rides it and gets off again, and saves one picture sheet for each bike and a report.
    /// It only wakes up when the game is started like this: SheruBhai.exe -ridetest C:\some\folder
    /// Names of extra cars after the folder, such as car_p1, are tried too: getting in by the door, driving, turning and getting out.
    /// Top row from the left, middle row from the front, bottom row from behind on the right. Then it closes the game.
    /// </summary>
    [DefaultExecutionOrder(1000)]
    public class RideTest : MonoBehaviour
    {
        const int Wide = 400, High = 400;
        string folder;
        Player player;
        Animator body;
        Camera cam;
        Vector2 push;
        bool gas, brake, left, right, wheelie, boost, held;
        readonly StringBuilder report = new StringBuilder();
        readonly List<Texture2D> pictures = new List<Texture2D>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Wake()
        {
            var words = System.Environment.GetCommandLineArgs();
            int i = System.Array.IndexOf(words, "-ridetest");
            if (i < 0) return;
            var test = new GameObject("Ride test").AddComponent<RideTest>();
            test.folder = i + 1 < words.Length ? words[i + 1] : Path.Combine(Application.persistentDataPath, "RideTest");
        }

        void Update()
        {
            if (!held) return;
            GameInput.TouchMove = push;
            GameInput.TouchGas = gas;
            GameInput.TouchBrake = brake;
            GameInput.TouchLeft = left;
            GameInput.TouchRight = right;
            GameInput.TouchWheelie = wheelie;
            GameInput.TouchBoost = boost;
        }

        void Say(string words)
        {
            report.AppendLine(words);
            Debug.Log("SHERU ride test: " + words);
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(folder);
            Application.logMessageReceived += (words, trace, kind) =>
            {
                if (kind == LogType.Exception || kind == LogType.Error) report.AppendLine("ERROR " + words + " " + trace);
            };
            yield return new WaitForSecondsRealtime(3);
            var game = Game.Instance;
            player = game.player;
            body = player.model.GetComponentInChildren<Animator>();
            foreach (var ui in FindObjectsByType<UnityEngine.UIElements.UIDocument>()) ui.rootVisualElement.style.display = UnityEngine.UIElements.DisplayStyle.None;
            var floor = GameObject.CreatePrimitive(PrimitiveType.Cube);        // a long, flat road high above the map
            floor.transform.position = new Vector3(0, 89.5f, 1400);
            floor.transform.localScale = new Vector3(400, 1, 3000);
            cam = new GameObject("Test camera").AddComponent<Camera>();
            cam.enabled = false;
            cam.fieldOfView = 24;
            cam.targetTexture = new RenderTexture(Wide, High, 24) { antiAliasing = 4 };
            Time.captureFramerate = 30;
            held = true;

            var bikes = new List<(string, GameObject)> { ("bike_sport", game.bikePrefab) };
            if (game.superBikePrefab != null) bikes.Add(("bike_super", game.superBikePrefab));
            foreach (var b in game.moreBikes) bikes.Add((b.picture, b.prefab));
            foreach (var (name, prefab) in bikes) yield return Ride(name, prefab);
            foreach (var c in game.moreCars) if (System.Array.IndexOf(System.Environment.GetCommandLineArgs(), c.file) > 0) yield return Drive(c.file);
            File.WriteAllText(Path.Combine(folder, "report.txt"), report.ToString());
            Application.Quit();
        }

        IEnumerator Ride(string name, GameObject prefab)
        {
            Let();
            var bike = Instantiate(prefab, new Vector3(0, 90.1f, 0), Quaternion.identity).GetComponent<Bike>();
            player.Teleport(new Vector3(-2.4f, 90.1f, -1.2f), Quaternion.identity);
            yield return new WaitForSeconds(1.2f);
            Say($"{name}: own clips {player.clips.Has(bike.riding + "_ride")}");
            GameInput.PressUse();
            float wait = 0;
            while (player.clips.Playing != bike.riding + "_get_on" && wait < 5)
            {
                wait += Time.deltaTime;
                yield return null;
            }
            Say($"  the clip of getting on began after {wait:0.0} s, on the bike {player.Vehicle == bike}");
            foreach (float moment in new[] { .25f, .45f, .6f, .75f, .9f, 1.1f, 1.35f, 1.6f }) yield return At(bike, "get_on", moment);
            yield return new WaitForSeconds(1);
            yield return Shoot(bike, "idle", true);
            gas = true;
            yield return new WaitForSeconds(.4f);
            yield return Shoot(bike, "start", false);
            yield return new WaitForSeconds(1);
            gas = false;
            yield return new WaitForSeconds(.6f);
            yield return Shoot(bike, "ride", true);
            gas = left = true;
            yield return new WaitForSeconds(1.2f);
            yield return Shoot(bike, "left", true);
            left = false;
            right = true;
            yield return new WaitForSeconds(1.8f);
            yield return Shoot(bike, "right", true);
            right = false;
            wheelie = true;
            yield return new WaitForSeconds(1.1f);
            yield return Shoot(bike, "wheelie", true);
            wheelie = false;
            boost = true;
            yield return new WaitForSeconds(4);
            Say($"  {bike.Speed * 3.6f:0} km/h after a few seconds of boost");
            yield return Shoot(bike, "tuck", true);
            gas = boost = false;
            brake = true;
            yield return new WaitForSeconds(.7f);
            yield return Shoot(bike, "brake", true);
            while (bike.Speed > 1 && wait < 30)
            {
                wait += Time.deltaTime;
                yield return null;
            }
            brake = false;
            yield return new WaitForSeconds(1);
            var from = body.GetBoneTransform(HumanBodyBones.Hips).position;
            player.GetOff();
            foreach (float moment in new[] { .3f, .6f, .85f, 1.1f, 1.4f }) yield return At(bike, "get_off", moment);
            yield return new WaitForSeconds(1);
            Say($"  off the bike {player.Vehicle == null}, stands {Vector3.Distance(player.transform.position, bike.Step) * 100:0} cm from his place");
            yield return Shoot(bike, "off", false);
            Save(name);
            Destroy(bike.gameObject);
            yield return null;
        }

        void Let() => gas = brake = left = right = wheelie = boost = false;

        /// <summary>Waits until the clip has come this far.</summary>
        IEnumerator At(Bike bike, string clip, float moment)
        {
            float wait = 0;
            while ((player.clips.Playing != bike.riding + "_" + clip || player.clips.Clock < moment) && wait < 3)
            {
                wait += Time.deltaTime;
                yield return null;
            }
            yield return Shoot(bike, clip + " " + moment.ToString(CultureInfo.InvariantCulture), false);
        }

        IEnumerator Shoot(Bike bike, string what, bool measure)
        {
            yield return new WaitForEndOfFrame();
            if (measure) Measure(bike, what);
            Pictures(bike.transform, new Vector3(-7, .5f, 0), new Vector3(0, .7f, 7), new Vector3(3.6f, 1.8f, -5.6f));
        }

        /// <summary>The car's three rows: from its right side, from the front right, and close to the driver's door.</summary>
        IEnumerator Drive(string file)
        {
            Let();
            var car = Instantiate(Resources.Load<GameObject>("Cars/" + file), new Vector3(0, 90.4f, 0), Quaternion.identity).GetComponent<Car>();
            player.Teleport(new Vector3(3, 90.1f, -2), Quaternion.identity);
            yield return new WaitForSeconds(1.5f);
            Say(file + ": door " + (car.door != null));
            IEnumerator Look()
            {
                yield return new WaitForEndOfFrame();
                Pictures(car.transform, new Vector3(13, .6f, 0), new Vector3(7, 2, 10), new Vector3(7, 2.2f, -3.5f));
            }
            GameInput.PressUse();
            for (int i = 0; i < 12; i++)
            {
                yield return new WaitForSeconds(.45f);
                yield return Look();
                Say($"  getting in {i * .45f + .45f:0.0} s: inside {player.Vehicle == car}, door {car.DoorOpen:0.00}");
            }
            gas = true;
            yield return new WaitForSeconds(2);
            yield return Look();
            left = true;
            yield return new WaitForSeconds(1);
            yield return Look();
            left = false;
            right = true;
            yield return new WaitForSeconds(1.4f);
            yield return Look();
            right = false;
            yield return new WaitForSeconds(4);
            Say($"  {car.Speed * 3.6f:0} km/h");
            yield return Look();
            gas = false;
            brake = true;
            float wait = 0;
            while (car.Speed > .5f && wait < 12)
            {
                wait += Time.deltaTime;
                yield return null;
            }
            brake = false;
            yield return new WaitForSeconds(.6f);
            player.GetOff();
            for (int i = 0; i < 8; i++)
            {
                yield return new WaitForSeconds(.45f);
                yield return Look();
                Say($"  getting out {i * .45f + .45f:0.0} s: inside {player.Vehicle == car}, door {car.DoorOpen:0.00}");
            }
            Save(file);
            Destroy(car.gameObject);
            yield return null;
        }

        void Pictures(Transform it, params Vector3[] places)
        {
            var middle = it.position + Vector3.up * .95f;
            foreach (var at in places)
            {
                cam.transform.position = middle + it.rotation * at;
                cam.transform.LookAt(middle);
                cam.Render();
                RenderTexture.active = cam.targetTexture;
                var picture = new Texture2D(Wide, High, TextureFormat.RGB24, false);
                picture.ReadPixels(new Rect(0, 0, Wide, High), 0, 0);
                RenderTexture.active = null;
                pictures.Add(picture);
            }
        }

        /// <summary>How far wrists, ankles and hips are from their places on this bike.</summary>
        void Measure(Bike bike, string what)
        {
            string line = $"  {what}: clip {player.clips.Playing}, {bike.Speed * 3.6f:0} km/h, leans {bike.LeanAngle:0}, wheelie {bike.WheelieAngle:0}, misses in cm:";
            foreach (var (bone, place, turns) in new[]
            {
                (HumanBodyBones.LeftHand, Mirror(bike.rider.wrist), true), (HumanBodyBones.RightHand, bike.rider.wrist, true),
                (HumanBodyBones.LeftFoot, Mirror(bike.rider.ankle), false), (HumanBodyBones.RightFoot, bike.rider.ankle, false), (HumanBodyBones.Hips, bike.rider.hips, false)
            })
            {
                var want = place;
                if (turns && bike.fork != null)
                {
                    var bars = bike.visible.InverseTransformPoint(bike.fork.position);
                    want = bars + Quaternion.AngleAxis(bike.SteerAmount * 20, bike.forkAxis) * (place - bars);
                }
                line += $" {bone} {Vector3.Distance(body.GetBoneTransform(bone).position, bike.visible.TransformPoint(want)) * 100:0.0}";
            }
            Say(line);
        }

        static Vector3 Mirror(Vector3 v) => new Vector3(-v.x, v.y, v.z);

        void Save(string name)
        {
            int columns = pictures.Count / 3;
            for (int part = 0; part * 8 < columns; part++)
            {
                int wide = Mathf.Min(8, columns - part * 8);
                var sheet = new Texture2D(wide * Wide, 3 * High, TextureFormat.RGB24, false);
                for (int i = 0; i < wide; i++)
                    for (int row = 0; row < 3; row++) sheet.SetPixels32(i * Wide, (2 - row) * High, Wide, High, pictures[(part * 8 + i) * 3 + row].GetPixels32());
                File.WriteAllBytes(Path.Combine(folder, $"{name}_{part + 1}.jpg"), sheet.EncodeToJPG(88));
                Destroy(sheet);
            }
            foreach (var p in pictures) Destroy(p);
            pictures.Clear();
        }
    }
}
