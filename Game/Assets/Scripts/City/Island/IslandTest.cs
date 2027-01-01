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
        long peak;
        Vector3 peakAt;
        Quaternion peakTurn;
        long viewPeak;
        string peakView;
        string manifest;
        static int Limit => Quality.Level == 0 ? 300000 : 600000;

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
            var test = new GameObject("Island test").AddComponent<IslandTest>();
            test.folder = i + 1 < words.Length ? words[i + 1] : Path.Combine(Application.persistentDataPath, "IslandTest");
            int j = System.Array.IndexOf(words, "-islandplaces");
            if (j >= 0) test.manifest = j + 1 < words.Length ? words[j + 1] : "";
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

        // Capture both streaming and settled peaks. A minimized window can report zero for the entire run.
        void CheckView(string view)
        {
            if (mostTriangles <= 0 || mostDraws <= 0) Fault(view + ": missing rendering counters");
            if (mostTriangles > viewPeak) (viewPeak, peakView) = (mostTriangles, view);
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
            yield return Costs();
            yield return FromAir();
            yield return Maps();
            yield return Look(n++, "mirror_cliff", -3288, -7280, 0);
            yield return Look(n++, "east_bank", -3120, -7152, 90);
            yield return Look(n++, "grass", 985, -400, 90);
            var follow = Game.Instance.follow;
            follow.enabled = false;
            var eye = player.transform.position + Vector3.up * 1.65f;
            cam.transform.SetPositionAndRotation(eye + Vector3.right * .5f, Quaternion.Euler(54, 90, 0));
            yield return new WaitForSecondsRealtime(1);
            yield return Shot("ground_close");
            follow.enabled = true;
            if (manifest != null) yield return Buildings();
            Say($"peak {viewPeak} triangles at {peakView}, limit {Limit}");
            if (viewPeak > Limit) Fault("view exceeds triangle budget");
            Say($"{(faults == 0 && errors == 0 ? "PASS" : "FAIL")}: {faults} faults, {errors} errors");
            Application.Quit(faults == 0 && errors == 0 ? 0 : 1);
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
            CheckView(name + " loading");
            Restart();
            yield return new WaitForSecondsRealtime(1.5f);
            var p = player.transform.position;
            if (Mathf.Abs(p.x - x) + Mathf.Abs(p.z - z) > 6 || p.y < top - 3 && ground > World.SeaLevel) Fault($"{name}: he is at {p} and not at {x:0} {top:0.0} {z:0}");
            Say($"{number:00} {name} ({x:0}, {top:0.0}, {z:0}) {IslandWays.Area(p)}: {Measured()}; while it came in: {coming}");
            CheckView(name);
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
            // Seat Sheru with the normal animation and streaming anchor. Only input comes from the pilot.
            player.Drive(car);
            car.StopDriving();
            car.pilot = pilot;
            var follow = Game.Instance.follow;
            follow.enabled = false;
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
                if (triangles.Valid && triangles.LastValue > peak) (peak, peakAt, peakTurn) = (triangles.LastValue, cam.transform.position, cam.transform.rotation);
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
            CheckView("drive at " + peakAt);
            pilot.gas = pilot.steer = 0;
            pilot.brake = 1;
            pilot.handbrake = true;
            float until = Time.realtimeSinceStartup + 12;
            while (Mathf.Abs(car.Speed) > 1 && Time.realtimeSinceStartup < until) yield return null;
            player.GetOff();
            while (player.Vehicle != null && Time.realtimeSinceStartup < until) yield return null;
            follow.enabled = true;
            if (player.Vehicle != null)
            {
                Fault("driver could not leave test vehicle");
                Application.Quit(1);
                yield break;
            }
            Destroy(car.gameObject);
            player.Teleport(way[at] + Vector3.up * .5f, Quaternion.identity);
            yield return null;
        }

        /// <summary>Stands where the drive had the most triangles and hides one part of the world after the other.</summary>
        IEnumerator Costs()
        {
            if (peak == 0) yield break;
            var follow = Game.Instance.follow;
            follow.enabled = player.enabled = false;
            player.transform.position = peakAt;
            cam.transform.SetPositionAndRotation(peakAt, peakTurn);
            yield return new WaitForSecondsRealtime(8);
            Restart();
            yield return new WaitForSecondsRealtime(1.5f);
            Say($"most triangles of the drive at {peakAt}, {peak / 1000}k. Standing there: {Measured()}");
            yield return Shot("drive_peak_static");
            foreach (string name in new[] { "Island towns", "Island roads", "Island land", "Island sea", "Island nature" })
            {
                var thing = GameObject.Find(name);
                if (thing == null) { Say($"  {name}: not found"); continue; }
                var hidden = new List<Renderer>();
                foreach (var r in thing.GetComponentsInChildren<Renderer>()) if (!r.forceRenderingOff) { r.forceRenderingOff = true; hidden.Add(r); }
                var nature = thing.GetComponent<IslandNature>();
                if (nature != null) nature.enabled = false;
                yield return new WaitForSecondsRealtime(.5f);
                Restart();
                yield return new WaitForSecondsRealtime(1.5f);
                Say($"  without {name}: {Measured()}");
                foreach (var r in hidden) if (r != null) r.forceRenderingOff = false;
                if (nature != null) nature.enabled = true;
                yield return new WaitForSecondsRealtime(.5f);
            }
            var lights = new List<(Light light, LightShadows kind)>();
            foreach (var l in FindObjectsByType<Light>()) { lights.Add((l, l.shadows)); l.shadows = LightShadows.None; }
            yield return new WaitForSecondsRealtime(.5f);
            Restart();
            yield return new WaitForSecondsRealtime(1.5f);
            Say($"  without shadows: {Measured()}");
            foreach (var (light, kind) in lights) if (light != null) light.shadows = kind;
            follow.enabled = player.enabled = true;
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
                yield return new WaitForSecondsRealtime(i == 0 ? 15 : 3);         // the city needs time to come in
                Say($"air {i + 1} at {a.y:0} m: {Measured()}");
                CheckView("air " + (i + 1));
                yield return Shot("air_" + (i + 1));
            }
            World.FogOff = false;
            cam.farClipPlane = old;
            follow.enabled = true;
        }

        [System.Serializable] class Entry { public string name = ""; public float x = 0, z = 0, turn = 0; }
        [System.Serializable] class Manifest { public Entry[] places = System.Array.Empty<Entry>(); }

        // -islandplaces PATH reads the existing places.json outside the player. A planned site alone
        // does not prove a building shipped. Check the actual scene objects and their materials.
        IEnumerator Buildings()
        {
            if (!File.Exists(manifest)) { Fault("missing -islandplaces manifest"); yield break; }
            var entries = JsonUtility.FromJson<Manifest>(File.ReadAllText(manifest)).places;
            if (entries.Length != 36) Fault($"expected 36 places, found {entries.Length}");
            var groups = FindObjectsByType<LODGroup>(FindObjectsInactive.Include);
            var seen = new HashSet<string>();
            var follow = Game.Instance.follow;
            follow.enabled = player.enabled = false;
            foreach (var e in entries)
            {
                if (!seen.Add(e.name)) { Fault("duplicate " + e.name); continue; }
                var group = System.Array.Find(groups, g => g.name == e.name);
                if (!group) { Fault(e.name + ": missing building"); continue; }
                var t = group.transform;
                var front = Quaternion.Euler(0, e.turn, 0) * Vector3.forward;
                if (Flat(t.position - new Vector3(e.x, 0, e.z)) > .01f) Fault(e.name + ": wrong position");
                var lods = group.GetLODs();
                if (lods.Length != 3) Fault(e.name + ": missing LOD");
                foreach (var lod in lods)
                {
                    if (lod.renderers.Length == 0) Fault(e.name + ": empty LOD");
                    foreach (var r in lod.renderers)
                    {
                        if (!r) { Fault(e.name + ": missing renderer"); continue; }
                        foreach (var m in r.sharedMaterials)
                            if (!m || !m.shader || !m.shader.isSupported || m.shader.name == "Hidden/InternalErrorShader")
                                Fault(e.name + ": broken material on " + r.name);
                    }
                }
                var hinges = group.GetComponentsInChildren<HingeJoint>(true);
                foreach (var h in hinges)
                    if (!h.connectedBody && Vector3.Distance(h.transform.TransformPoint(h.anchor), h.connectedAnchor) > .05f)
                        Fault(e.name + ": displaced hinge on " + h.name);
                var center = t.TransformPoint(group.localReferencePoint);
                var eye = center + front * Mathf.Max(9, group.size * 1.15f);
                eye.y = Mathf.Max(Ground(eye.x, eye.z), t.position.y) + 1.7f;
                player.transform.position = eye + front * 3;
                cam.transform.SetPositionAndRotation(eye, Quaternion.LookRotation(center - eye));
                Restart();
                yield return new WaitForSecondsRealtime(3);
                if (!group.enabled || !group.gameObject.activeInHierarchy) Fault(e.name + ": inactive near front");
                CheckView(e.name);
                Say($"{e.name} at {t.position}, {hinges.Length} hinges: {Measured()}");
                yield return Shot("place_" + e.name);
            }
            follow.enabled = player.enabled = true;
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
