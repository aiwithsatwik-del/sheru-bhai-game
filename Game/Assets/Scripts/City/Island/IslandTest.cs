using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.Profiling;

namespace SheruBhai
{
    /// <summary>
    /// Looks at the big island and drives over it. It only wakes up when the game is started like this: SheruBhai.exe -islandtest C:\some\folder
    /// It saves pictures from the ground, from the air and of the maps, drives a car along a highway for a minute, and writes report.txt. Then it closes the game.
    /// </summary>
    [DefaultExecutionOrder(1000)]
    public class IslandTest : MonoBehaviour
    {
        /// <summary>Own places for pictures (x, z and where he looks in degrees). Places from the plan of the island are added until there are Most.</summary>
        static readonly (string name, float x, float z, float turn)[] Places =
        {
            ("estate", 0, 26, 0),
            ("city_edge_west", -985, -400, 270),
            ("city_edge_east", 985, -400, 90),
            ("city_edge_south", 0, -1235, 180)
        };
        const int Most = 16;
        const float DriveSeconds = 60;
        /// <summary>From the air: height, how far back from the middle, and how steep it looks down.</summary>
        static readonly (float x, float y, float z, float down, float turn)[] Air =
        {
            (0, 260, 700, 18, 180), (0, 900, -3500, 25, 180), (0, 6000, -3500, 90, 0)
        };

        string folder;
        Player player;
        Camera cam;
        readonly StringBuilder report = new StringBuilder();
        int faults, errors;

        // Measured over a piece of time
        float worst, total;
        int frames;
        long mostTriangles, mostDraws;
        ProfilerRecorder triangles, draws;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Wake()
        {
            var words = System.Environment.GetCommandLineArgs();
            int i = System.Array.IndexOf(words, "-islandtest");
            if (i < 0) return;
            new GameObject("Island test").AddComponent<IslandTest>().folder = i + 1 < words.Length ? words[i + 1] : Path.Combine(Application.persistentDataPath, "IslandTest");
        }

        void OnEnable()
        {
            triangles = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
            draws = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
        }

        void OnDisable()
        {
            triangles.Dispose();
            draws.Dispose();
        }

        void Update()
        {
            float dt = Time.unscaledDeltaTime;
            frames++;
            total += dt;
            worst = Mathf.Max(worst, dt);
            if (triangles.Valid) mostTriangles = System.Math.Max(mostTriangles, triangles.LastValue);
            if (draws.Valid) mostDraws = System.Math.Max(mostDraws, draws.LastValue);
        }

        void Restart()
        {
            worst = total = 0;
            frames = 0;
            mostTriangles = mostDraws = 0;
        }

        string Measured() => string.Format(CultureInfo.InvariantCulture, "{0:0} FPS, worst frame {1:0} ms, {2:0}k triangles, {3} draws, {4} MB",
            frames / Mathf.Max(.001f, total), worst * 1000, mostTriangles / 1000f, mostDraws, Profiler.GetTotalAllocatedMemoryLong() >> 20);

        void Say(string words)
        {
            report.AppendLine(words);
            Debug.Log("SHERU island test: " + words);
            File.WriteAllText(Path.Combine(folder, "report.txt"), report.ToString());       // also there when the game stops
        }

        void Fault(string words)
        {
            faults++;
            Say("FAULT " + words);
        }

        void Heard(string words, string trace, LogType kind)
        {
            if (kind != LogType.Exception && kind != LogType.Error || ++errors > 40) return;
            report.AppendLine("ERROR " + words + " " + trace);
        }

        IEnumerator Start()
        {
            Directory.CreateDirectory(folder);
            Application.runInBackground = true;                               // the test window is not in front
            AudioListener.volume = 0;
            Application.logMessageReceived += Heard;
            yield return new WaitForSecondsRealtime(5);
            player = Game.Instance.player;
            cam = Game.Instance.follow.GetComponent<Camera>();
            Say($"quality {Quality.Level}, {Screen.width}x{Screen.height}, {SystemInfo.graphicsDeviceName}, island ready {IslandData.Ready}, {IslandData.Nx}x{IslandData.Nz} points, {CityMap.Now.roads.Length} roads");
            if (!IslandData.Ready) Fault("the island is not there");

            var places = new List<(string name, float x, float z, float turn)>(Places);
            Spread(places);
            int n = 0;
            foreach (var p in places) yield return Look(n++, p.name, p.x, p.z, p.turn);
            yield return Drive();
            yield return FromAir();
            yield return Maps();
            Say($"{(faults == 0 && errors == 0 ? "PASS" : "FAIL")}: {faults} faults, {errors} errors");
            Application.Quit();
        }

        /// <summary>Districts first, then sites, each as far as possible from those already in the list.</summary>
        static void Spread(List<(string name, float x, float z, float turn)> places)
        {
            var open = new List<(string name, float x, float z, float turn)>();
            foreach (var d in CityMap.Now.districts) open.Add((d.name, d.x, d.z, 0));
            foreach (var s in IslandData.Sites) open.Add((s.name, s.x, s.z, s.turn));
            while (places.Count < Most && open.Count > 0)
            {
                int best = 0;
                float far = -1;
                for (int i = 0; i < open.Count; i++)
                {
                    float near = float.PositiveInfinity;
                    foreach (var p in places) near = Mathf.Min(near, (p.x - open[i].x) * (p.x - open[i].x) + (p.z - open[i].z) * (p.z - open[i].z));
                    if (near <= far) continue;
                    far = near;
                    best = i;
                }
                places.Add(open[best]);
                open.RemoveAt(best);
            }
        }

        static float Ground(float x, float z) => IslandData.Ready && !IslandData.Hole(x, z) ? IslandData.Height(x, z) : 0;

        IEnumerator Look(int number, string name, float x, float z, float turn)
        {
            // A place next to a house may be inside it, so he comes from above
            float ground = Ground(x, z), from = Mathf.Max(ground, World.SeaLevel) + 60;
            player.Teleport(new Vector3(x, from, z), Quaternion.Euler(0, turn, 0));
            yield return null;
            Physics.SyncTransforms();
            float top = Mathf.Max(ground, World.SeaLevel);
            if (Physics.Raycast(new Vector3(x, from, z), Vector3.down, out var hit, 90, ~(1 << 2), QueryTriggerInteraction.Ignore) && !hit.collider.transform.IsChildOf(player.transform)) top = Mathf.Max(top, hit.point.y);
            else if (ground > World.SeaLevel) Fault($"{name}: no solid ground at {x:0} {z:0} in the first frame");
            player.Teleport(new Vector3(x, top + .1f, z), Quaternion.Euler(0, turn, 0));
            Game.Instance.follow.Snap();
            float began = Time.realtimeSinceStartup;
            Restart();
            yield return new WaitForSecondsRealtime(3);
            string coming = Measured();
            Restart();
            yield return new WaitForSecondsRealtime(1.5f);
            var p = player.transform.position;
            if (Mathf.Abs(p.x - x) + Mathf.Abs(p.z - z) > 6 || p.y < top - 3 && ground > World.SeaLevel) Fault($"{name}: he is at {p} and not at {x:0} {top:0.0} {z:0}");
            Say($"{number:00} {name} ({x:0}, {top:0.0}, {z:0}) {IslandWays.Area(p)}: {Measured()}; while it came in: {coming}");
            yield return Shot($"{number:00}_{name}");
        }

        IEnumerator Shot(string name)
        {
            foreach (var c in Path.GetInvalidFileNameChars()) name = name.Replace(c, '_');
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.Combine(folder, name.Replace(' ', '_') + ".png"));
            yield return null;
            yield return null;
        }

        /// <summary>The longest line of highway outside the city, as places on the left lane.</summary>
        static List<Vector3> Highway()
        {
            var m = CityMap.Now;
            var way = new List<Vector3>();
            int first = -1;
            for (int i = m.cityRoads; i < m.roads.Length; i++)
                if (m.roads[i].kind == "highway" && (first < 0 || m.roads[i].Size > m.roads[first].Size)) first = i;
            for (int i = m.cityRoads; first < 0 && i < m.roads.Length; i++)
                if (first < 0 || m.roads[i].Size > m.roads[first].Size) first = i;
            if (first < 0) return way;
            var used = new HashSet<int>();
            int road = first, from = m.roads[first].a;
            float length = 0;
            while (road >= 0 && length < 4000)
            {
                used.Add(road);
                var r = m.roads[road];
                bool forward = r.a == from;
                for (float s = way.Count == 0 ? 20 : 8; s < r.Size - 8; s += 8) way.Add(m.Lane(road, forward, 0, s, out _));
                length += r.Size;
                int at = r.Other(from);
                var end = r.Sample(forward ? r.Size : 0, out var heading);
                if (!forward) heading = -heading;
                road = -1;
                float best = .3f;                                             // no sharp turns
                foreach (int id in m.junctions[at].links)
                {
                    if (used.Contains(id)) continue;
                    var next = m.roads[id];
                    next.Sample(next.a == at ? 1 : next.Size - 1, out var goes);
                    if (next.a != at) goes = -goes;
                    float score = Vector3.Dot(goes, heading) + (next.kind == r.kind ? .5f : 0);
                    if (score <= best) continue;
                    best = score;
                    road = id;
                }
                from = at;
            }
            return way;
        }

        IEnumerator Drive()
        {
            var way = Highway();
            if (way.Count < 20)
            {
                Fault("no highway to drive on");
                yield break;
            }
            var start = way[0];
            player.Teleport(start + Vector3.up * .5f, Quaternion.LookRotation(way[1] - way[0]));
            yield return new WaitForSecondsRealtime(3);
            var turn = Quaternion.LookRotation(way[1] - way[0]);
            var car = Instantiate(Game.Instance.whiteCarPrefab, start + Vector3.up * .5f, turn).GetComponent<Vehicle>();
            player.Teleport(start + Vector3.up * .5f - turn * Vector3.right * 3, turn);
            yield return new WaitForSeconds(1);
            var pilot = new Vehicle.Pilot();
            car.pilot = pilot;
            // The world follows Sheru, so he flies along over the car. The picture is taken from behind it.
            var follow = Game.Instance.follow;
            follow.enabled = false;
            player.enabled = false;
            Say($"drives {way.Count * 8} m of highway from {start}");
            Restart();
            int at = 0, late = 0, fell = 0, steps = 0;
            float began = Time.time, fastest = 0, gone = 0, high = 0, still = 0;
            var last = car.transform.position;
            bool pictured = false;
            while (Time.time - began < DriveSeconds && at < way.Count - 3)
            {
                var p = car.transform.position;
                while (at < way.Count - 3 && Flat(way[at + 1] - p) < Flat(way[at] - p)) at++;
                int ahead = Mathf.Min(way.Count - 1, at + 1 + Mathf.RoundToInt((6 + car.Speed * .45f) / 8));
                var to = car.transform.InverseTransformPoint(way[ahead]);
                pilot.steer = to.z < 0 ? Mathf.Sign(to.x) : Mathf.Clamp(Mathf.Atan2(to.x, to.z) * 2.2f, -1, 1);
                // The sharper the way ahead turns, the slower
                int far = Mathf.Min(way.Count - 2, at + 2 + Mathf.RoundToInt(car.Speed * 1.6f / 8));
                float angle = Vector3.Angle(way[at + 1] - way[at], way[far + 1] - way[far]);
                float most = Mathf.Lerp(62, 13, angle / 60);
                pilot.gas = car.Speed < most ? 1 : 0;
                pilot.brake = car.Speed > most + 3 ? 1 : 0;
                pilot.handbrake = false;

                steps++;
                fastest = Mathf.Max(fastest, car.Speed);
                gone += Vector3.Distance(p, last) < 30 ? Vector3.Distance(p, last) : 0;
                last = p;
                float off = p.y - way[at].y;
                high = Mathf.Max(high, off);
                if (off < -3) fell++;
                var front = way[Mathf.Min(way.Count - 1, at + 15)];           // 120 m ahead the road must be solid
                if (!Physics.Raycast(front + Vector3.up * 3, Vector3.down, 8, ~(1 << 2), QueryTriggerInteraction.Ignore)) late++;
                still = car.Speed < 1.5f && Time.time - began > 4 ? still + Time.deltaTime : 0;
                if (still > 4)
                {
                    Fault($"the car is stuck at {p}, {Mathf.Sqrt(Flat(p - way[at])):0} m from its lane");
                    yield return Shot("drive_stuck");
                    break;
                }
                player.transform.position = p + Vector3.up * 2.2f - car.transform.forward * .5f;
                cam.transform.position = Vector3.Lerp(cam.transform.position, p - car.transform.forward * 7.5f + Vector3.up * 2.6f, .3f);
                cam.transform.LookAt(p + Vector3.up * 1.2f + car.transform.forward * 4);
                if (!pictured && Time.time - began > 20)
                {
                    pictured = true;
                    ScreenCapture.CaptureScreenshot(Path.Combine(folder, "drive.png"));
                }
                yield return null;
            }
            Say($"drove {gone:0} m in {Time.time - began:0} s, fastest {fastest * 3.6f:0} km/h, highest jump {high:0.0} m: {Measured()}");
            if (late > 0) Fault($"the road 120 m ahead was not solid in {late} of {steps} frames");
            if (fell > 0) Fault($"the car was under its road in {fell} frames");
            if (gone < 300) Fault("the car did not get far");
            Destroy(car.gameObject);
            player.enabled = follow.enabled = true;
            player.Teleport(way[at] + Vector3.up * .5f, Quaternion.identity);
            yield return null;
        }

        static float Flat(Vector3 v) => v.x * v.x + v.z * v.z;

        IEnumerator FromAir()
        {
            var follow = Game.Instance.follow;
            follow.enabled = false;
            float old = cam.farClipPlane;
            for (int i = 0; i < Air.Length; i++)
            {
                var a = Air[i];
                cam.transform.SetPositionAndRotation(new Vector3(a.x, a.y, a.z), Quaternion.Euler(a.down, a.turn, 0));
                cam.farClipPlane = Mathf.Max(cam.farClipPlane, a.y > 3000 ? 14000 : 0);
                World.FogOff = a.y > 3000;
                Restart();
                yield return new WaitForSecondsRealtime(3);
                Say($"air {i + 1} at {a.y:0} m: {Measured()}");
                yield return Shot("air_" + (i + 1));
            }
            World.FogOff = false;
            cam.farClipPlane = old;
            follow.enabled = true;
        }

        IEnumerator Maps()
        {
            var big = FindAnyObjectByType<BigMap>();
            if (big == null)
            {
                Fault("the big map is missing");
                yield break;
            }
            big.Open();
            yield return new WaitForSecondsRealtime(.5f);
            yield return Shot("map_all");
            big.Center();
            yield return new WaitForSecondsRealtime(.3f);
            yield return Shot("map_near");
            big.Close();
        }
    }
}
