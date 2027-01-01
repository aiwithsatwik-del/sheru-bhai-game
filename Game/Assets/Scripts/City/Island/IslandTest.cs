using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.Profiling;
using UnityEngine.UIElements;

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
            Application.logMessageReceived += Heard;
            triangles = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
            draws = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
        }

        void OnDisable()
        {
            WriteTrace();
            Application.logMessageReceived -= Heard;
            triangles.Dispose();
            draws.Dispose();
        }

        void Update()
        {
            float dt = Time.unscaledDeltaTime;
            frames++;
            total += dt;
            worst = Mathf.Max(worst, dt);
            if (triangles.Valid)
            {
                long count = triangles.LastValue;
                SampleFrame(count);
                mostTriangles = System.Math.Max(mostTriangles, count);
            }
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
            yield return new WaitForSecondsRealtime(5);
            player = Game.Instance.player;
            cam = Game.Instance.follow.GetComponent<Camera>();
            Say($"quality {Quality.Level}, {Screen.width}x{Screen.height}, {SystemInfo.graphicsDeviceName}, island ready {IslandData.Ready}, {IslandData.Nx}x{IslandData.Nz} points, {CityMap.Now.roads.Length} roads");
            if (!IslandData.Ready) Fault("the island is not there");
            var args = System.Environment.GetCommandLineArgs();
            bool coast = System.Array.IndexOf(args, "-islandcoast") >= 0;
            survey = coast || System.Array.IndexOf(args, "-islandsurvey") >= 0;
            if (survey)
            {
                if (coast)
                {
                    // Repeat both city boundaries without the overhead of a
                    // full site inspection. Keep the normal follow camera.
                    yield return RoadDrive("city_coast", new[]{15});
                    yield return RoadDrive("island_coast", new[]{185});
                }
                else yield return Survey();
                yield return FromAir();
                WriteTrace();
                if (peakAll > Limit) Fault("view exceeds triangle budget");
                Say($"{(faults==0 && errors==0?"PASS":"FAIL")}: {faults} faults, {errors} errors");
                Application.Quit(faults+errors==0?0:1);
                yield break;
            }
            phase="island_test";
            if (System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-islandnavigation") >= 0)
            {
                var cape = System.Array.Find(IslandData.Sites, s => s.name=="mark_lighthouse");
                if (cape==null) Fault("missing lighthouse");
                else yield return Look(0,cape.name,cape.x,cape.z,cape.turn);
                yield return Maps();
                yield return Doors();
                Say($"Navigation check: {faults} faults, {errors} errors");
                Application.Quit(faults + errors == 0 ? 0 : 1);
                yield break;
            }
            if (System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-islanddoors") >= 0)
            {
                yield return Doors();
                Say($"Door check: {faults} faults, {errors} errors");
                Application.Quit(faults + errors == 0 ? 0 : 1);
                yield break;
            }

            var places = new List<(string name, float x, float z, float turn)>(Places);
            Spread(places);
            int n = 0;
            foreach (var p in places) yield return Look(n++, p.name, p.x, p.z, p.turn);
            phase="travel_highway";
            yield return Drive();
            phase="drive_costs";
            yield return Costs();
            yield return FromAir();
            yield return Maps();
            yield return Cliff("mirror_cliff", new Vector3(-3288, 66, -7280), new Vector3(-3240, 124, -6850));
            yield return Cliff("east_bank", new Vector3(-3350, 84, -7060), new Vector3(-3050, 137, -7140));
            yield return Cliff("cliff_detail", new Vector3(-3160, 76, -7150), new Vector3(-3060, 120, -7150));
            yield return Look(n++, "grass", 985, -400, 90);
            var follow = Game.Instance.follow;
            follow.enabled = false;
            var eye = player.transform.position + Vector3.up * 1.65f;
            cam.transform.SetPositionAndRotation(eye + Vector3.right * .5f, Quaternion.Euler(54, 90, 0));
            yield return new WaitForSecondsRealtime(1);
            yield return Shot("ground_close");
            follow.enabled = true;
            if (manifest != null)
            {
                yield return Doors();
                yield return Buildings();
            }
            // Include the frames between named shots, e.g. switching cameras.
            if (peakAll > viewPeak) (viewPeak, peakView) = (peakAll, highest);
            WriteTrace();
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
            phase="travel_"+name;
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

        // Link the previous render counter to the camera which produced it.
        // Keep file writes out of streaming frames. Flush at the end of a run.
        readonly StringBuilder trace = new StringBuilder(256 * 1024);
        string phase = "load", previousPhase;
        Quaternion previousTurn;
        Camera tracked;
        Vector3 previousEye;
        float previousYaw, previousFov;
        int previousFrame;
        long peakAll;
        string highest;
        bool survey;
        void LateUpdate()
        {
            if (!tracked) tracked = Camera.main;
            if (!tracked) return;
            previousEye = tracked.transform.position;
            previousTurn = tracked.transform.rotation;
            previousYaw = previousTurn.eulerAngles.y;
            previousFov = tracked.fieldOfView;
            previousFrame = Time.frameCount;
            previousPhase = phase;
        }

        void SampleFrame(long count)
        {
            if (previousPhase == null) return;
            if (count > peakAll)
            {
                peakAll = count;
                highest = $"{previousPhase} at {previousEye}, yaw {previousYaw:F0}, fov {previousFov:F0}, frame {previousFrame}";
            }
            trace.Append(previousFrame).Append(',').Append(previousPhase).Append(',')
                 .Append(Mathf.RoundToInt(previousEye.x*10)).Append(',').Append(Mathf.RoundToInt(previousEye.y*10)).Append(',')
                 .Append(Mathf.RoundToInt(previousEye.z*10)).Append(',').Append(Mathf.RoundToInt(previousYaw)).Append(',')
                 .Append(Mathf.RoundToInt(previousFov)).Append(',').Append(count).Append(',')
                 .Append(draws.Valid ? draws.LastValue : 0).Append(',').Append(Mathf.RoundToInt(Time.unscaledDeltaTime*1000)).AppendLine();
        }

        void WriteTrace()
        {
            if (trace.Length==0 || string.IsNullOrEmpty(folder)) return;
            File.WriteAllText(Path.Combine(folder,"frames.csv"),"frame,phase,x_dm,y_dm,z_dm,yaw,fov,triangles,draws,ms\n"+trace);
            Say($"All frames: {peakAll} triangles, {highest}");
            trace.Clear();
        }

        IEnumerator StreetVisit()
        {
            var station = System.Array.Find(CityMap.Now.stations, s => s.district=="Airport Town");
            if(station==null){Fault("Airport Town station missing");yield break;}
            var mark=CityMap.Point(station.at);
            var follow=Game.Instance.follow;
            var facing=Quaternion.Euler(0,station.turn,0);
            phase="travel_station";
            player.Teleport(mark+Vector3.up*.3f, facing);
            follow.Snap();
            yield return new WaitForSecondsRealtime(2);
            follow.enabled=false;
            var street = facing*Vector3.forward;
            var target = mark-street*13 + Vector3.up*2.8f;
            foreach(var mood in new[]{World.Mood.Day,World.Mood.Night})
            {
                var tag=mood==World.Mood.Day?"day":"night";
                phase="station_"+tag;
                Game.Instance.world.SetMood(mood);
                var eye = mark+street*12+Vector3.up*1.85f;
                cam.transform.SetPositionAndRotation(eye, Quaternion.LookRotation(target-eye));
                yield return new WaitForSecondsRealtime(2.8f);
                yield return Shot(phase);
                var head=player.transform.position+Vector3.up*1.68f;
                var front=head+street*1.48f+Vector3.up*.05f;
                cam.transform.SetPositionAndRotation(front,Quaternion.LookRotation(head-front));
                yield return new WaitForSecondsRealtime(.65f);
                yield return Shot("sheru_"+tag);
                var back=head-street*2.5f+Vector3.up*.25f;
                cam.transform.SetPositionAndRotation(back,Quaternion.LookRotation(head-back));
                yield return new WaitForSecondsRealtime(.45f);
                yield return Shot("mane_"+tag);
            }
            Game.Instance.world.SetMood(World.Mood.Day);
            follow.enabled=true;
            yield return new WaitForSecondsRealtime(2.5f);
        }

        IEnumerator RoadDrive(string label, int[] roads)
        {
            var way = new List<Vector3>();
            var map = CityMap.Now;
            foreach (int road in roads)
            {
                var r = map.roads[road];
                for (float d = way.Count == 0 ? 22 : 4; d < r.Size - 6; d += 8)
                    way.Add(map.Lane(road, true, 0, d, out _));
            }
            phase = "travel_" + label;
            yield return Drive(way, label);
        }

        IEnumerator Survey()
        {
            yield return StreetVisit();
            foreach(var route in new (string label,int[] ids)[] {
                ("skyline",new[]{90}), ("city_coast",new[]{15}),
                ("airport_street",new[]{1391,1392,1393}), ("airport_loop",new[]{268}),
                ("port",new[]{923}), ("crown",new[]{235}), ("island_coast",new[]{185})
            })
            {
                yield return RoadDrive(route.label,route.ids);
            }
            var follow=Game.Instance.follow;
            foreach(var site in new (string name,float x,float z)[]{
                ("estate",0,26),("city_edge",-985,-400),("port_goods",3958,-1763),
                ("airport",3750,0),("airport_town",2720,1251),("crown_centre",823,-3952),
                ("tiger_hills",-3288,-7280),("rice",-3500,-4600),("city",0,-450)
            })
            {
                phase="travel_"+site.name;
                var ground=Ground(site.x,site.z);
                var at=new Vector3(site.x,ground+.5f,site.z);
                player.Teleport(at,Quaternion.identity);
                follow.Snap();
                yield return new WaitForSecondsRealtime(1.6f);
                phase="pan_"+site.name;
                follow.enabled=false;
                var lens=at+Vector3.up*4;
                float start=Time.unscaledTime;
                while(Time.unscaledTime-start<3)
                {
                    cam.transform.SetPositionAndRotation(lens,Quaternion.Euler(6,(Time.unscaledTime-start)*120,0));
                    yield return null;
                }
                follow.enabled=true;
            }
            // Revisit the forecourt from the wide driving lens and both
            // parking bays. The starting camera faces away from this cost.
            follow.enabled=false;
            float savedFov=cam.fieldOfView;
            player.Teleport(new Vector3(0,.35f,26),Quaternion.identity);
            foreach(var shot in new (string name,float x,float y,float z,float fov)[] {
                ("facade",0,4.5f,26,60), ("gate",0,4.5f,38,60), ("entrance",0,4.5f,16,60),
                ("bikes",-11,2.3f,22,60), ("cars",12,2.3f,23,60), ("wide",0,2.3f,26,82),
                ("driveway",-14,2.3f,12,82), ("steps",0,2.3f,8,82)
            })
            {
                phase="estate_"+shot.name;
                cam.fieldOfView=shot.fov;
                cam.transform.SetPositionAndRotation(new Vector3(shot.x,shot.y,shot.z),Quaternion.Euler(6,190,0));
                yield return new WaitForSecondsRealtime(shot.name=="facade"?3f:.7f);
                cam.farClipPlane=450*World.Sight*World.More;
                yield return Shot(phase);
                Restart();
                float start=Time.unscaledTime;
                while(Time.unscaledTime-start<3)
                {
                    cam.transform.rotation=Quaternion.Euler(6,190+(Time.unscaledTime-start)*120,0);
                    yield return null;
                }
                CheckView(phase);
                Say(phase+" "+Measured());
            }
            cam.fieldOfView=savedFov;
            follow.enabled=true;
        }

        IEnumerator Drive(List<Vector3> path=null,string label="highway")
        {
            var way = path ?? Highway();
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
            if(survey)follow.Snap();
            else follow.enabled=false;
            phase="drive_"+label;
            peak=0;
            Say($"drives {way.Count * 8} m of {label} from {start}");
            Restart();
            int at = 0, late = 0, fell = 0, steps = 0;
            float began = Time.time, fastest = 0, gone = 0, high = 0, still = 0;
            var last = car.transform.position;
            // Capture the frame on the GPU. A synchronous PNG write in the timed loop
            // previously stalled the simulation once, exactly 20 seconds into a drive.
            var picture = new RenderTexture(Screen.width, Screen.height, 0, RenderTextureFormat.ARGB32);
            picture.Create();
            var samples = new List<float>(8192);
            float worstAt = 0, worstDrive = 0;
            var worstLocation = start;
            bool pictured = false;
            while (Time.time - began < (survey?23:DriveSeconds) && at < way.Count - 3)
            {
                var p = car.transform.position;
                float ms = Time.unscaledDeltaTime * 1000;
                samples.Add(ms);
                if (ms > worstDrive) (worstDrive, worstAt, worstLocation) = (ms, Time.time - began, p);
                while (at < way.Count - 3 && Flat(way[at + 1] - p) < Flat(way[at] - p)) at++;
                int ahead = Mathf.Min(way.Count - 1, at + 1 + Mathf.RoundToInt((6 + car.Speed * .45f) / 8));
                var to = car.transform.InverseTransformPoint(way[ahead]);
                pilot.steer = to.z < 0 ? Mathf.Sign(to.x) : Mathf.Clamp(Mathf.Atan2(to.x, to.z) * 2.2f, -1, 1);
                // The sharper the way ahead turns, the slower
                int far = Mathf.Min(way.Count - 2, at + 2 + Mathf.RoundToInt(car.Speed * 1.6f / 8));
                float angle = Vector3.Angle(way[at + 1] - way[at], way[far + 1] - way[far]);
                float most = Mathf.Lerp(62, 13, angle / 60);
                if (label=="airport_street") most=Mathf.Min(most,30);
                pilot.gas = car.Speed < most ? 1 : 0;
                pilot.brake = car.Speed > most + 3 ? 1 : 0;
                pilot.handbrake = false;

                steps++;
                if (triangles.Valid && triangles.LastValue > peak) (peak, peakAt, peakTurn) = (triangles.LastValue, previousEye, previousTurn);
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
                if (!survey)
                {
                    cam.transform.position = Vector3.Lerp(cam.transform.position, p - car.transform.forward * 7.5f + Vector3.up * 2.6f, .3f);
                    cam.transform.LookAt(p + Vector3.up * 1.2f + car.transform.forward * 4);
                }
                if (!pictured && Time.time - began > (survey?8:20))
                {
                    pictured = true;
                    yield return new WaitForEndOfFrame();
                    ScreenCapture.CaptureScreenshotIntoRenderTexture(picture);
                }
                yield return null;
            }
            Say($"drove {gone:0} m in {Time.time - began:0} s, fastest {fastest * 3.6f:0} km/h, highest jump {high:0.0} m: {Measured()}");
            if (late > 0) Fault($"the road 120 m ahead was not solid in {late} of {steps} frames");
            if (fell > 0) Fault($"the car was under its road in {fell} frames");
            if (gone < 300) Fault("the car did not get far");
            CheckView("drive at " + peakAt);
            samples.Sort();
            if (samples.Count > 0)
                Say($"drive timing: p99 {samples[(samples.Count-1)*99/100]:F1} ms, over 50 ms {samples.FindAll(x => x > 50).Count}/{samples.Count}, worst at {worstAt:F2}s {worstLocation}, peak {peak} triangles");
            pilot.gas = pilot.steer = 0;
            pilot.brake = 1;
            pilot.handbrake = true;
            if (pictured)
            {
                var previous = RenderTexture.active;
                RenderTexture.active = picture;
                var photo = new Texture2D(picture.width, picture.height, TextureFormat.RGB24, false);
                photo.ReadPixels(new Rect(0, 0, picture.width, picture.height), 0, 0);
                RenderTexture.active = previous;
                // The D3D backbuffer has its first row at the top. Flip only
                // after the benchmark, together with the PNG encoding.
                if (SystemInfo.graphicsUVStartsAtTop)
                {
                    var data = photo.GetRawTextureData<byte>();
                    int stride = picture.width * 3;
                    for (int y = 0; y < picture.height / 2; y++)
                    {
                        int a = y * stride, b = (picture.height - 1 - y) * stride;
                        for (int i = 0; i < stride; i++)
                        {
                            byte t = data[a+i];
                            data[a+i] = data[b+i];
                            data[b+i] = t;
                        }
                    }
                }
                File.WriteAllBytes(Path.Combine(folder, survey?phase+".png":"drive.png"), photo.EncodeToPNG());
                Destroy(photo);
            }
            picture.Release();
            Destroy(picture);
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
            float oldFov = cam.fieldOfView;
            for (int i = 0; i < Air.Length; i++)
            {
                var a = Air[i];
                cam.fieldOfView = 60;
                cam.transform.SetPositionAndRotation(new Vector3(a.x, a.y, a.z), Quaternion.Euler(a.down, a.turn, 0));
                // The chase camera is disabled. Never inherit a ground-level
                // courtyard clip distance when jumping to a high overlook.
                phase="aerial_"+i;
                cam.farClipPlane = a.y > 3000 ? 14000 : Mathf.Max(450 * World.Sight * IslandWays.More(cam.transform.position), a.y * 3);
                World.FogOff = a.y > 3000;
                Restart();
                yield return new WaitForSecondsRealtime(i == 0 ? 15 : 3);         // the city needs time to come in
                Say($"air {i + 1} at {a.y:0} m: {Measured()}");
                CheckView("air " + (i + 1));
                yield return Shot("air_" + (i + 1));
                if (a.y == 900)
                {
                    // Keep the real fogged shot and its cost. At this height
                    // Low is above its fog range, so also inspect the meshes.
                    World.FogOff = true;
                    yield return new WaitForSecondsRealtime(.5f);
                    yield return Shot("air_2_clear");
                    CheckView("900 m clear");
                }
            }
            World.FogOff = false;
            cam.farClipPlane = old;
            cam.fieldOfView = oldFov;
            follow.enabled = true;
        }

        IEnumerator Cliff(string label, Vector3 eye, Vector3 target)
        {
            phase=label;
            var follow = Game.Instance.follow;
            player.enabled = follow.enabled = false;
            player.transform.position = eye + (eye - target).normalized * 5;
            cam.transform.SetPositionAndRotation(eye, Quaternion.LookRotation(target - eye));
            Restart();
            yield return new WaitForSecondsRealtime(3);
            CheckView(label);
            Say($"{label}: {Measured()}");
            yield return Shot(label);
            player.enabled = follow.enabled = true;
        }

        // Run independent physical assemblies together. No simulated angles or
        // teleporting the leaves. Each test waits for the real motor to finish.
        IEnumerator Doors()
        {
            phase="doors";
            if (!File.Exists(manifest)) { Fault("door test needs -islandplaces"); yield break; }
            var entries = JsonUtility.FromJson<Manifest>(File.ReadAllText(manifest)).places;
            var groups = FindObjectsByType<LODGroup>(FindObjectsInactive.Include);
            var jobs = new List<Coroutine>();
            int hinges = 0, panels = 0;
            foreach (var e in entries)
            {
                var g = System.Array.Find(groups, candidate => candidate.name == e.name);
                if (!g) { Fault("door test missing " + e.name); continue; }
                hinges += g.GetComponentsInChildren<HingeJoint>(true).Length;
                panels += g.GetComponentsInChildren<SlideDoor>(true).Length;
                jobs.Add(StartCoroutine(IslandDoorTest.Run(g, Say, Fault)));
            }
            foreach (var job in jobs) if (job != null) yield return job;
            Say($"Door inventory: {hinges} hinges, {panels} moving panels");
            if (hinges != 165 || panels != 65) Fault("incomplete door inventory");
        }

        [System.Serializable] class Entry { public string name = ""; public float x = 0, z = 0, turn = 0; }
        [System.Serializable] class Manifest { public Entry[] places = System.Array.Empty<Entry>(); }

        // -islandplaces PATH reads the existing places.json outside the player. A planned site alone
        // does not prove a building shipped. Check the actual scene objects and their materials.
        IEnumerator Buildings()
        {
            phase="buildings";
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
                phase="building_"+e.name;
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
                var site = System.Array.Find(IslandData.Sites, s => s.name == e.name);
                float depth = site != null ? site.deep * .5f : group.size * .5f;
                // Framing by the tallest dimension put the camera in the next block.
                var eye = t.position + front * (depth + Mathf.Clamp(group.size * .5f, 6, 14));
                eye.y = Mathf.Max(Ground(eye.x, eye.z), t.position.y) + 1.7f;
                player.transform.position = eye + front * 3;
                var aim = t.position + Vector3.up * Mathf.Clamp(center.y - t.position.y, 1.65f, 6);
                cam.transform.SetPositionAndRotation(eye, Quaternion.LookRotation(aim - eye));
                Restart();
                yield return new WaitForSecondsRealtime(2);
                string Showing() => string.Join(",", System.Array.ConvertAll(lods, l =>
                    System.Array.Exists(l.renderers, r => r && r.isVisible) ? "on" : "off"));
                if (!group.enabled || !group.gameObject.activeInHierarchy) Fault(e.name + ": inactive near front");
                CheckView(e.name);
                Say($"{e.name} at {t.position}, {hinges.Length} hinges: {Measured()}, levels {Showing()}, bias {QualitySettings.lodBias:F2}");
                yield return Shot("place_" + e.name);
                if (e.name == "airport_private_hangar" || e.name == "base_rescue")
                {
                    var rails = group.GetComponentsInChildren<SlideDoor>(true);
                    if (rails.Length != 6) Fault(e.name + ": missing bay doors");
                    foreach (var r in rails) r.testTarget = 1;
                    Restart();
                    yield return new WaitForSeconds(6.3f);
                    foreach (var r in rails)
                        if (r.Open < .99f) Fault(e.name + ": bay failed to open");
                    CheckView("open " + e.name);
                    yield return Shot("open_" + e.name);
                    foreach (var r in rails) r.testTarget = 0;
                    yield return new WaitForSeconds(6.3f);
                    foreach (var r in rails)
                    {
                        if (r.Open > .01f) Fault(e.name + ": bay failed to close");
                        r.testTarget = -1;
                    }
                    var away = eye + front * 175;
                    away.y = Mathf.Max(eye.y + 10, Ground(away.x, away.z) + 5);
                    cam.transform.SetPositionAndRotation(away, Quaternion.LookRotation(aim - away));
                    Restart();
                    yield return new WaitForSecondsRealtime(.6f);
                    CheckView("distant " + e.name);
                    yield return Shot("distant_" + e.name);
                }
                // One unobstructed view above the approach includes the roof and the side.
                var side = Vector3.Cross(Vector3.up, front);
                var roof = center + (front * .9f + side * .43f + Vector3.up * .72f) * group.size;
                cam.transform.SetPositionAndRotation(roof, Quaternion.LookRotation(center - roof));
                Restart();
                yield return new WaitForSecondsRealtime(.55f);
                CheckView("roof " + e.name);
                yield return Shot("roof_" + e.name);

                var room = System.Array.Find(lods[0].renderers, r => r && r.name == "inside");
                if (room)
                {
                    var at = Interior(t, room.bounds, front, side, out var intoRoom, out var original);
                    cam.transform.SetPositionAndRotation(at, Quaternion.LookRotation(intoRoom));
                    Restart();
                    yield return new WaitForSecondsRealtime(.45f);
                    CheckView("interior " + e.name);
                    if (!room.isVisible) Fault(e.name + ": interior not rendering");
                    yield return Shot("inside_" + e.name);
                    // Repeat the exact earlier sight line to check the original gaps
                    // even if the wider interior camera faces a different wall.
                    cam.transform.SetPositionAndRotation(original, Quaternion.LookRotation(-front + side * .35f));
                    Restart();
                    yield return new WaitForSecondsRealtime(.35f);
                    CheckView("wall " + e.name);
                    yield return Shot("wall_" + e.name);
                }
                else
                {
                    Say(e.name + ": no interior mesh");
                    var rear = t.position - front * (depth + Mathf.Clamp(group.size * .6f, 6, 25));
                    rear.y = Mathf.Max(Ground(rear.x, rear.z), t.position.y) + 1.7f;
                    cam.transform.SetPositionAndRotation(rear, Quaternion.LookRotation(aim - rear));
                    Restart();
                    yield return new WaitForSecondsRealtime(.4f);
                    CheckView("rear " + e.name);
                    yield return Shot("rear_" + e.name);
                }
            }
            follow.enabled = player.enabled = true;
        }

        // Find an eye-height point on the lowest accessible storey. Prefer a
        // clear forward view, with a ceiling above and no wall at the lens.
        static Vector3 Interior(Transform building, Bounds room, Vector3 front, Vector3 side, out Vector3 intoRoom, out Vector3 original)
        {
            Vector3 best = room.center;
            original = best;
            float originalScore = -1;
            var forward = (-front + side * .35f).normalized;
            float score = -1;
            intoRoom = (-front + side * .35f).normalized;
            for (int i = -3; i <= 3; i++)
            for (int j = -2; j <= 3; j++)
            {
                var p = room.center + side * (i * .2f * room.extents.x) + front * (j * .23f * room.extents.z);
                p.y = Mathf.Max(room.min.y, building.position.y) + 2.6f;
                if (!Physics.Raycast(p, Vector3.down, out var floor, 5, ~0, QueryTriggerInteraction.Ignore)) continue;
                p.y = floor.point.y + 1.55f;
                if (Physics.CheckSphere(p, .22f, ~0, QueryTriggerInteraction.Ignore)) continue;
                float value = 0;
                if (Physics.Raycast(p, Vector3.up, out var ceiling, 30, ~0, QueryTriggerInteraction.Ignore)
                    && ceiling.transform.IsChildOf(building)) value += 30;
                if (floor.transform.IsChildOf(building)) value += 20;
                float sight = value + (Physics.Raycast(p, forward, out var wall, 25, ~0, QueryTriggerInteraction.Ignore) ? wall.distance : 12);
                if (sight > originalScore) (originalScore, original) = (sight, p);
                // Avoid rewarding a point on a porch facing out into an empty field.
                // Prefer a room enclosed on multiple sides and a long diagonal view.
                float bestRay = -1;
                Vector3 aim = -front;
                for (int k = 0; k < 8; k++)
                {
                    var dir = Quaternion.AngleAxis(k * 45 + 15, Vector3.up) * front;
                    if (!Physics.Raycast(p, dir, out var hit, 60, ~0, QueryTriggerInteraction.Ignore)
                        || !hit.transform.IsChildOf(building)) continue;
                    value += 4;
                    float depth = Mathf.Min(22, hit.distance) + Vector3.Dot(dir, room.center - p) * .2f;
                    if (depth > bestRay) (bestRay, aim) = (depth, dir);
                }
                value += bestRay;
                if (value > score) (score, best, intoRoom) = (value, p, aim);
            }
            return best;
        }

        IEnumerator Maps()
        {
            phase="maps";
            var big = FindAnyObjectByType<BigMap>();
            if (big == null)
            {
                Fault("the big map is missing");
                yield break;
            }
            var root=Hud.Now.GetComponent<UIDocument>().rootVisualElement;
            void Submit(string key)
            {
                var button=root.Q<UnityEngine.UIElements.Button>(key);
                if(button==null) { Fault("missing navigation button "+key); return; }
                var where=button.worldBound.center;
                var hit=button.panel.Pick(where);
                if(hit==null || hit!=button && !button.Contains(hit))
                {
                    Fault(key+" blocked by "+hit?.name+" at "+where);
                    return;
                }
                var input=new UnityEngine.Event { mousePosition=where, button=0, clickCount=1, type=EventType.MouseDown };
                using(var press=PointerDownEvent.GetPooled(input)) button.SendEvent(press);
                input.type=EventType.MouseUp;
                using(var release=PointerUpEvent.GetPooled(input)) button.SendEvent(release);
            }
            Submit("map-expand");
            yield return new WaitForSecondsRealtime(.5f);
            if(big.Sheet==null) { Fault("Expand did not open the island"); yield break; }
            yield return Shot("map_all");
            big.Center();
            yield return new WaitForSecondsRealtime(.3f);
            yield return Shot("map_near");
            big.Close();
            yield return new WaitForSecondsRealtime(.3f);
            Submit("map-places");
            yield return new WaitForSecondsRealtime(.45f);
            if(big.Sheet==null) { Fault("Places did not open"); yield break; }
            yield return Shot("map_places");
            Submit("pin-Home");
            yield return new WaitForSecondsRealtime(.45f);
            if(big.ActiveRoute==null || !big.ActiveRoute.Connected || big.ActiveRoute.Remaining<=0)
                Fault("Home pin did not produce a road route");
            else Say($"Directions: {big.ActiveRoute.Name}, {big.ActiveRoute.Remaining:F0} m, {big.ActiveRoute.Instruction}");
            yield return Shot("map_route");
            big.Close();
            yield return new WaitForSecondsRealtime(.45f);
            yield return Shot("map_hud");
            Hud.Now.SetGoal(null);
        }
    }
}
