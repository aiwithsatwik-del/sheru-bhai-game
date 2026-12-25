using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Object = UnityEngine.Object;

namespace SheruBhai.EditorTools
{
    // Unity -batchmode -projectPath Game -executeMethod SheruBhai.EditorTools.WheelTest.Run
    // Do not pass -quit. Wait for the Play mode callback to finish the suite.
    public static class WheelTest
    {
        static IEnumerable<string> Cars => new[] { "car_white_gold", "car_roadster", "car_black_blue" }.Concat(SceneBuilder.OwnersCars);
        const string Key = "Sheru.WheelTest";
        const string Output = "../Docs/Art/G141/";
        const string Hidden = "../Art/Private/review/G141/";        // this repository is public, so pictures of the owner's cars stay on the PC
        const string Generated = "Assets/Settings/Generated/";

        public static void Run()
        {
            if (!Application.isBatchMode) throw new InvalidOperationException("Use a separate batch editor.");
            Directory.CreateDirectory(Generated);
            Directory.CreateDirectory(SceneBuilder.CalledCars);
            AssetDatabase.Refresh();
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            foreach (var name in Cars)
            {
                if (!SceneBuilder.Load(name)) throw new FileNotFoundException(name);
                SceneBuilder.CarPrefab(name);
            }
            AssetDatabase.SaveAssets();
            SessionState.SetBool(Key, true);
            EditorApplication.EnterPlaymode();
        }

        [InitializeOnLoadMethod]
        static void Register()
        {
            EditorApplication.playModeStateChanged -= OnState;
            EditorApplication.playModeStateChanged += OnState;
        }

        static void OnState(PlayModeStateChange state)
        {
            if (state != PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool(Key, false)) return;
            SessionState.SetBool(Key, false);
            EditorApplication.update += Suite;
        }

        static string FolderOf(string car) => SceneBuilder.OwnersCars.Any(car.StartsWith) ? Hidden : Output;

        static GameObject Block(string name, Vector3 centre, Vector3 size)
        {
            var box = GameObject.CreatePrimitive(PrimitiveType.Cube);
            box.name = name;
            box.transform.position = centre;
            box.transform.localScale = size;
            return box;
        }

        static void Suite()
        {
            if (Time.time < .35f) return; // allow the collision damage cooldown to elapse
            EditorApplication.update -= Suite;
            int failures = 0;
            try
            {
                if (!Application.isPlaying) throw new InvalidOperationException("WheelTest requires Play mode");
                CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
                Physics.simulationMode = SimulationMode.Script;
                Directory.CreateDirectory(Output);
                Directory.CreateDirectory(Hidden);
                Debug.Log($"G141 Play mode {Application.isPlaying} dt {Time.fixedDeltaTime}");
                Lighting(Block("Road", new Vector3(0, -.5f, 500), new Vector3(2000, 1, 3000)));
                using var summary = new StreamWriter(Output + "results.csv");
                summary.WriteLine("car,scenario,steps,maxSpeed_mps,minTravelLeft_mm,worstRoadError_mm,maxUpSpeed_mps,finalHeight_m,minPaint_mm,pictureTick,condition");
                using var trace = new StreamWriter(Output + "wheels.csv");
                trace.WriteLine("car,scenario,tick,wheel,travelLeft_mm,paint_mm,roadError_mm");
                foreach (var name in Cars)
                {
                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(SceneBuilder.PrefabPath(name));
                    Compare(prefab);
                    foreach (string mode in new[] { "stand", "accelerate", "brake", "kerb5", "kerb15", "kerb30",
                        "drop1", "drop3", "drop6", "left", "right", "left10", "right10", "speed", "gravity", "wall", "pair" })
                        if (!Drive(prefab, mode, summary, trace)) failures++;
                }
                Debug.Log($"G141 completed with {failures} failures");
            }
            catch (Exception e) { Debug.LogException(e); failures++; }
            EditorApplication.Exit(failures == 0 ? 0 : 1);
        }

        // Recreate the two travel limits at the same eye height, separate
        // from the simulated cases. Restore the uncut panel meshes on the left.
        static void Compare(GameObject prefab)
        {
            if (camera == null) throw new InvalidOperationException("A graphics device is required for review pictures");
            var original = SceneBuilder.Load(prefab.name).GetComponentsInChildren<MeshFilter>(true);
            var sun = RenderSettings.sun;
            var sky = camera.backgroundColor;
            var rt = RenderTexture.GetTemporary(640, 360, 24);
            var sheet = new Texture2D(1280, 720, TextureFormat.RGB24, false);
            var previous = RenderTexture.active;
            camera.targetTexture = rt;
            camera.transform.position = new Vector3(.32f, 1.7f, 3.6f);
            camera.transform.LookAt(new Vector3(0, .73f, .95f));
            camera.fieldOfView = 35;
            for (int column = 0; column < 2; column++)
            {
                var root = Object.Instantiate(prefab);
                var car = root.GetComponent<Car>();
                if (column == 0)
                    foreach (var panel in SceneBuilder.Panels(car))
                        if (panel.sharedMesh.name.Contains("_arch_"))
                            panel.sharedMesh = original.First(f => f.name == panel.name).sharedMesh;
                foreach (var w in car.frontWheels.Concat(car.rearWheels))
                    w.localPosition += Vector3.up * (column == 0 ? car.springLength*.4f :
                        (car.frontWheels.Contains(w) ? car.roomFront : car.roomRear));
                for (int row = 1; row >= 0; row--)
                {
                    bool day = row == 1;
                    sun.intensity = day ? .92f : .32f;
                    sun.color = day ? Color.white : new Color(.57f, .72f, 1);
                    RenderSettings.ambientLight = day ? Color.gray : new Color(.08f, .1f, .17f);
                    camera.backgroundColor = day ? sky : new Color(.03f, .04f, .08f);
                    camera.Render();
                    camera.Render();
                    RenderTexture.active = rt;
                    sheet.ReadPixels(new Rect(0, 0, 640, 360), column*640, row*360);
                }
                root.SetActive(false);
                Object.Destroy(root);
            }
            sun.intensity = .92f;
            sun.color = Color.white;
            RenderSettings.ambientLight = Color.gray;
            camera.backgroundColor = sky;
            camera.targetTexture = null;
            RenderTexture.active = previous;
            RenderTexture.ReleaseTemporary(rt);
            File.WriteAllBytes(FolderOf(prefab.name) + prefab.name + "_compare.jpg", sheet.EncodeToJPG(92));
            Object.DestroyImmediate(sheet);
        }

        // Record the most compressed pose and then render it from the three
        // review cameras. Use the prefab's own materials, wheel pivots and LODs.
        sealed class Snapshot
        {
            Vector3 position;
            Quaternion rotation;
            readonly Vector3[] local = new Vector3[4];
            readonly Quaternion[] turn = new Quaternion[4];
            public int tick;
            public void Remember(Car car, Transform[] wheels, int step)
            {
                tick = step;
                position = car.transform.position;
                rotation = car.transform.rotation;
                for (int i = 0; i < 4; i++)
                {
                    local[i] = wheels[i].localPosition;
                    turn[i] = wheels[i].localRotation;
                }
            }

            public void Save(Car car, Transform[] wheels, string file)
            {
                if (camera == null) return;
                car.transform.SetPositionAndRotation(position, rotation);
                for (int i = 0; i < 4; i++)
                {
                    wheels[i].localPosition = local[i];
                    wheels[i].localRotation = turn[i];
                }
                var rt = RenderTexture.GetTemporary(640, 360, 24);
                var sheet = new Texture2D(640, 1080, TextureFormat.RGB24, false);
                var previous = RenderTexture.active;
                camera.targetTexture = rt;
                void View(int row, Vector3 offset, Vector3 target, float fov)
                {
                    camera.transform.position = position + rotation * offset;
                    camera.transform.LookAt(position + rotation * target);
                    camera.fieldOfView = fov;
                    camera.Render();
                    RenderTexture.active = rt;
                    sheet.ReadPixels(new Rect(0, 0, 640, 360), 0, row*360);
                }
                if (file.EndsWith("_stand")) camera.Render();
                View(2, new Vector3(0, 1.86f, 3.2f), new Vector3(0, .73f, .92f), 36);
                View(1, new Vector3(6, 1.18f, 0), new Vector3(0, .60f, 0), 31);
                View(0, new Vector3(1.8f, .36f, 4), new Vector3(0, .53f, .63f), 39);
                camera.targetTexture = null;
                RenderTexture.active = previous;
                RenderTexture.ReleaseTemporary(rt);
                File.WriteAllBytes(FolderOf(car.name) + file + ".jpg", sheet.EncodeToJPG(90));
                Object.DestroyImmediate(sheet);
            }
        }

        static Camera camera;
        static void Lighting(GameObject road)
        {
            if (SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null) return;
            if (UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline == null)
                QualitySettings.renderPipeline = UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset.Create();
            camera = new GameObject("Review camera").AddComponent<Camera>();
            camera.enabled = false;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(.47f, .65f, .81f);
            camera.nearClipPlane = .05f;
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.intensity = .92f;
            sun.transform.rotation = Quaternion.Euler(47, -142, 0);
            sun.shadows = LightShadows.Soft;
            RenderSettings.sun = sun;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Flat;
            RenderSettings.ambientLight = Color.gray;
            road.GetComponent<Renderer>().sharedMaterial = new Material(Shader.Find("Universal Render Pipeline/Lit"))
                { color = new Color(.29f, .32f, .36f) };
        }

        // Signed clearance of the cylinder to the actual triangles of all
        // LODs. Expand the slab and the radius together: this conservative
        // distance never overstates separation at the square shoulder.
        sealed class Gauge
        {
            readonly System.Collections.Generic.List<Vector3> triangles = new System.Collections.Generic.List<Vector3>();
            readonly Vector3[] a = new Vector3[8], b = new Vector3[8];
            readonly float halfWidth, radius;

            public Gauge(Car car, Transform wheel, Vector3 home, float radius)
            {
                this.radius = radius;
                halfWidth = wheel.GetComponentsInChildren<MeshFilter>(true).Max(f => f.sharedMesh.vertices.Max(v => Mathf.Abs(wheel.InverseTransformPoint(f.transform.TransformPoint(v)).x)));
                foreach (var filter in SceneBuilder.Panels(car))
                {
                    var matrix = car.transform.worldToLocalMatrix * filter.transform.localToWorldMatrix;
                    var mesh = filter.sharedMesh;
                    var v = mesh.vertices.Select(p => matrix.MultiplyPoint3x4(p) - home).ToArray();
                    var ids = mesh.triangles;
                    for (int k = 0; k < ids.Length; k += 3)
                    {
                        Vector3 p = v[ids[k]], q = v[ids[k+1]], r = v[ids[k+2]];
                        var lo = Vector3.Min(p, Vector3.Min(q,r));
                        var hi = Vector3.Max(p, Vector3.Max(q,r));
                        if (lo.x > .55f || hi.x < -.55f || lo.z > .55f || hi.z < -.55f || lo.y > .55f) continue;
                        triangles.Add(p); triangles.Add(q); triangles.Add(r);
                    }
                }
            }

            public float Gap(float rise, float angle)
            {
                var turn = Quaternion.Euler(0, -angle, 0);
                float best = .1f;
                for (int k = 0; k < triangles.Count; k += 3)
                {
                    Vector3 p = turn*triangles[k], q = turn*triangles[k+1], r = turn*triangles[k+2];
                    var lo = Vector3.Min(p, Vector3.Min(q,r));
                    var hi = Vector3.Max(p, Vector3.Max(q,r));
                    if (lo.x > halfWidth+best || hi.x < -halfWidth-best || lo.y > rise+radius+best ||
                        lo.z > radius+best || hi.z < -radius-best) continue;
                    float low = 0, high = best;
                    bool first = true;
                    while (high-low > .0001f)
                    {
                        float pad = first ? high : (high+low)*.5f;
                        a[0] = p; a[1] = q; a[2] = r;
                        int n = SceneBuilder.Clip(a, 3, b, 0, 1, halfWidth+pad);
                        n = SceneBuilder.Clip(b, n, a, 0, -1, halfWidth+pad);
                        if (n > 0 && SceneBuilder.Distance(a, n, rise, out _) < radius+pad) high = pad;
                        else
                        {
                            if (first) { low = high; break; }
                            low = pad;
                        }
                        first = false;
                    }
                    best = low;
                    if (best <= 0) return 0;
                }
                return best;
            }
        }

        static bool Drive(GameObject prefab, string mode, StreamWriter summary, StreamWriter trace)
        {
            var root = Object.Instantiate(prefab);
            var car = root.GetComponent<Car>();
            var rb = root.GetComponent<Rigidbody>();
            rb.interpolation = RigidbodyInterpolation.None;
            var wheels = car.frontWheels.Concat(car.rearWheels).ToArray();
            var home = wheels.Select(w => w.localPosition).ToArray();
            car.pilot = new Vehicle.Pilot();
            float speed = 0, height = .01f, seconds = 3;
            GameObject obstacle = null;
            if (mode == "stand") seconds = 5;
            if (mode == "accelerate" || mode == "speed") { car.pilot.gas = 1; seconds = 9; }
            if (mode == "brake") { speed = car.topSpeed; car.pilot.brake = 1; seconds = 4; }
            if (mode.StartsWith("kerb"))
            {
                speed = int.Parse(mode.Substring(4));
                obstacle = Block("Kerb", new Vector3(0, .04f, 105), new Vector3(20, .08f, 200));
            }
            if (mode.StartsWith("drop")) { height = int.Parse(mode.Substring(4)); speed = 15; }
            if (mode.StartsWith("left") || mode.StartsWith("right"))
            {
                car.pilot.steer = mode.StartsWith("left") ? -1 : 1;
                if (mode.EndsWith("10")) speed = 10;
            }
            // Same collision box as EstateWall, centred on the test lane.
            if (mode == "wall")
            {
                speed = 24;
                obstacle = Block("Wall", new Vector3(0, 1.5f, 15), new Vector3(47, 3, 1.2f));
            }
            if (mode == "pair")
            {
                speed = 15;
                obstacle = Object.Instantiate(prefab, Vector3.forward*10, Quaternion.Euler(0, 180, 0));
                car.pilot.gas = 1;
            }
            var gravity = Physics.gravity;
            if (mode == "gravity") { Physics.gravity = Vector3.down * 2.6f; height = 1; speed = 15; }
            if (mode == "speed") Vehicle.SpeedCheat = 1.8f;
            car.PutAt(Vector3.up * height, Quaternion.identity);
            rb.linearVelocity = speed * Vector3.forward;
            Physics.SyncTransforms();
            var worst = new Snapshot();
            Gauge[] gauges = null;
            float condition = -1, paint = float.MaxValue;
            float pictureRoom = float.MaxValue, minRoom = float.MaxValue, road = 0, up = 0, peak = 0;
            int steps = Mathf.RoundToInt(seconds / Time.fixedDeltaTime);
            for (int step = 0; step < steps; step++)
            {
                if (mode == "brake" && car.Speed > 0 && car.Speed < 1) car.pilot.brake = 0;
                if (mode == "wall" && step == steps / 2) { obstacle.SetActive(false); car.pilot.gas = 1; }
                car.SendMessage("FixedUpdate");
                if (mode == "pair") obstacle.SendMessage("FixedUpdate");
                Physics.Simulate(Time.fixedDeltaTime);
                car.SendMessage("Update");
                car.SendMessage("LateUpdate");
                if (mode == "pair") obstacle.SendMessage("LateUpdate");
                Physics.SyncTransforms();
                up = Mathf.Max(up, rb.linearVelocity.y);
                peak = Mathf.Max(peak, Mathf.Abs(car.Speed));
                if (condition != car.Condition)
                {
                    gauges = wheels.Select((w,i) => new Gauge(car, w, home[i], i < 2 ? car.frontRadius : car.rearRadius)).ToArray();
                    condition = car.Condition;
                }
                // Wait for the event itself before choosing peak compression.
                bool capture = mode switch
                {
                    "stand" => step == steps-1,
                    "pair" or "wall" => condition < 1,
                    "left" or "right" or "left10" or "right10" => Mathf.Abs(car.SteerAmount) >= .82f,
                    "speed" => peak > car.topSpeed * 1.7f,
                    _ => true
                };
                for (int i = 0; i < 4; i++)
                {
                    var t = car.transform;
                    var w = wheels[i];
                    float radius = i < 2 ? car.frontRadius : car.rearRadius;
                    float remaining = (i < 2 ? car.roomFront : car.roomRear) - (w.localPosition.y - home[i].y);
                    float gapPaint = gauges[i].Gap(w.localPosition.y-home[i].y, i < 2 ? car.SteerAmount * Mathf.Min(car.steeringShown, car.steeringLimit) : 0);
                    if (capture && remaining < pictureRoom - .00001f)
                    {
                        pictureRoom = remaining;
                        worst.Remember(car, wheels, step);
                    }
                    paint = Mathf.Min(paint, gapPaint);
                    minRoom = Mathf.Min(minRoom, remaining);
                    string error = "";
                    if (Physics.Raycast(t.TransformPoint(home[i]) + t.up*.35f, -t.up, out var hit,
                        radius + .35f + car.springLength*.5f, car.ground, QueryTriggerInteraction.Ignore))
                    {
                        float gap = Vector3.Dot(w.position - hit.point, t.up) - radius;
                        road = Mathf.Max(road, Mathf.Abs(gap));
                        error = (gap*1000).ToString("F2");
                    }
                    trace.WriteLine($"{prefab.name},{mode},{step},{i},{remaining*1000:F2},{gapPaint*1000:F2},{error}");
                }
            }
            string result = $"{prefab.name},{mode},{steps},{peak:F2},{minRoom*1000:F2},{road*1000:F2},{up:F3},{rb.position.y:F3},{paint*1000:F2},{worst.tick},{condition:F2}";
            Debug.Log("G141 " + result);
            summary.WriteLine(result);
            if (mode == "pair") obstacle.SetActive(false); // keep the front cameras clear
            if (pictureRoom == float.MaxValue) throw new InvalidOperationException("Event did not occur: " + mode);
            worst.Save(car, wheels, prefab.name+"_"+mode);
            Physics.gravity = gravity;
            Vehicle.SpeedCheat = 1;
            root.SetActive(false);
            Object.Destroy(root);
            if (obstacle) { obstacle.SetActive(false); Object.Destroy(obstacle); }
            return paint >= .01f && minRoom >= -.0001f && road < .01f && (mode != "stand" || up < .1f)
                && (mode != "accelerate" || peak >= car.topSpeed-.5f);
        }
    }
}
