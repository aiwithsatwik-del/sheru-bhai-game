using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.LowLevel;
using TestKey = UnityEngine.InputSystem.Key;
using Object = UnityEngine.Object;

namespace SheruBhai.EditorTools
{
    // Unity -batchmode -projectPath Game -executeMethod SheruBhai.EditorTools.SceneBuilder.StraightDriving
    // Run in a separate copy with the owner's vehicles installed. Do not pass -quit.
    public static partial class SceneBuilder
    {
        const string DrivingKey = "Sheru.StraightDriving";
        static string[] DrivingFleet => new[] { "car_white_gold", MainCar, "car_black_blue" }
            .Concat(Extras.Select(e => e.name)).Append("bike_sport").Concat(OwnersBikes).ToArray();

        public static void StraightDriving()
        {
            if (!Application.isBatchMode) throw new InvalidOperationException("Use a batch editor.");
            Directory.CreateDirectory(Made);
            Directory.CreateDirectory(CalledCars);
            AssetDatabase.Refresh();
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            foreach (string id in DrivingFleet)
            {
                if (!Load(id)) throw new FileNotFoundException("Missing vehicle. Export it before testing: " + id);
                if (id.StartsWith("bike_")) BikePrefab(id);
                else CarPrefab(id);
            }
            AssetDatabase.SaveAssets();
            SessionState.SetBool(DrivingKey, true);
            EditorApplication.EnterPlaymode();
        }

        [InitializeOnLoadMethod]
        static void RegisterDrivingTest()
        {
            EditorApplication.playModeStateChanged += state =>
            {
                if (state != PlayModeStateChange.EnteredPlayMode || !SessionState.GetBool(DrivingKey, false)) return;
                SessionState.SetBool(DrivingKey, false);
                EditorApplication.update += TestDriving;
            };
        }

        static void TestDriving()
        {
            if (Time.time < .4f) return; // initial collision cooldown
            EditorApplication.update -= TestDriving;
            int failures = 0;
            try
            {
                CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
                Physics.simulationMode = SimulationMode.Script;
                var road = new GameObject("Flat road").AddComponent<BoxCollider>();
                road.size = new Vector3(2000, 1, 2000);
                road.center = Vector3.down * .5f;
                var wall = new GameObject("Impact").AddComponent<BoxCollider>();
                wall.enabled = false;
                wall.size = new Vector3(1, 4, 10);
                var dummy = new GameObject("Test driver");
                dummy.SetActive(false);
                var player = dummy.AddComponent<Player>();
                var keyboard = InputSystem.AddDevice<Keyboard>();
                InputSystem.AddDevice<Gamepad>(); // neutral, even with an attached controller
                GameInput.Clear();
                GameInput.Writing = false;
                Directory.CreateDirectory("../Docs/Art/G320");
                using var report = new StreamWriter("../Docs/Art/G320/driving.csv");
                report.WriteLine("vehicle,impact,condition,peak_degrees,peak_side_m,forward_m,final_mps,left_deg,right_deg,reference_m,reference_mps,pass");
                foreach (string id in DrivingFleet)
                {
                    var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath(id));
                    var fresh = DriveTest(prefab, player, keyboard, wall, 0, 1, 0);
                    var pilot = DriveTest(prefab, null, keyboard, wall, 1, 0, 0);
                    if (pilot.yaw >= .5f || pilot.drift >= .3f || pilot.distance <= 30)
                    {
                        Debug.LogError($"G320 pilot FAIL {id} yaw {pilot.yaw}, drift {pilot.drift}");
                        failures++;
                    }
                    foreach (int side in new[] { -1, 1 })
                    foreach (float condition in new[] { 1f, .45f, .2f, 0f, -1f })
                    {
                        var a = DriveTest(prefab, player, keyboard, wall, side, condition, -1);
                        var b = DriveTest(prefab, player, keyboard, wall, side, condition, 1);
                        float yaw = Mathf.Max(a.yaw, b.yaw), drift = Mathf.Max(a.drift, b.drift);
                        bool pass = yaw < .5f && drift < .3f && a.distance > 30 && b.distance > 30 &&
                            a.turn < -1 && b.turn > 1 && Mathf.Abs(a.turn + b.turn) < .5f &&
                            (condition >= 0 || (Mathf.Abs(a.distance - fresh.distance) < .1f && Mathf.Abs(a.speed - fresh.speed) < .05f));
                        string label = condition < 0 ? "repair" : condition.ToString();
                        string row = $"{id},{(side < 0 ? "left" : "right")},{label},{yaw:F6},{drift:F6},{a.distance:F3},{a.speed:F3},{a.turn:F4},{b.turn:F4},{fresh.distance:F3},{fresh.speed:F3},{pass}";
                        report.WriteLine(row);
                        if (!pass) { failures++; Debug.LogWarning("G320 FAIL " + row); }
                    }
                    report.Flush();
                    Debug.Log($"G320 {id} completed, failures so far {failures}");
                }
                Debug.Log($"G320 done, vehicles {DrivingFleet.Length}, failures {failures}, dt {Time.fixedDeltaTime}");
            }
            catch (Exception e) { Debug.LogException(e); failures++; }
            EditorApplication.Exit(failures == 0 ? 0 : 1);
        }

        static (float yaw, float drift, float distance, float speed, float turn) DriveTest(
            GameObject prefab, Player player, Keyboard keyboard, BoxCollider wall, int impact, float condition, int direction)
        {
            var root = Object.Instantiate(prefab, Vector3.zero, Quaternion.identity);
            var vehicle = root.GetComponent<Vehicle>();
            var body = root.GetComponent<Rigidbody>();
            body.interpolation = RigidbodyInterpolation.None;
            float dt = Time.fixedDeltaTime;
            if (impact != 0)
            {
                wall.transform.position = new Vector3(impact * 2.5f, 1, 0);
                wall.enabled = true;
                vehicle.PutAt(Vector3.up * .4f, Quaternion.identity);
                Physics.SyncTransforms();
                body.linearVelocity = Vector3.right * (impact * 30);
                for (int i = 0; i < 12 && vehicle.Condition == 1; i++) Physics.Simulate(dt);
                if (vehicle.Condition >= 1) throw new Exception("No side impact: " + prefab.name);
                wall.enabled = false;
                // Keep the actual dent and colliders. Isolate sustained steering from the initial impulse and engine pause.
                typeof(Vehicle).GetProperty(nameof(Vehicle.Condition)).SetValue(vehicle, Mathf.Max(0, condition));
                typeof(Vehicle).GetField("stalledUntil", BindingFlags.Instance | BindingFlags.NonPublic).SetValue(vehicle, 0f);
                if (condition < 0) vehicle.Repair();
            }
            vehicle.PutAt(Vector3.up * .03f, Quaternion.identity);
            Physics.SyncTransforms();
            if (player == null) vehicle.pilot = new Vehicle.Pilot { gas = 1 };
            else typeof(Vehicle).GetField("driver", BindingFlags.Instance | BindingFlags.NonPublic).SetValue(vehicle, player);
            InputSystem.QueueStateEvent(keyboard, new KeyboardState(TestKey.W));
            InputSystem.Update();
            if (GameInput.Gas != 1 || GameInput.Steer != 0 || GameInput.Brake != 0 || GameInput.Handbrake)
                throw new Exception("Wrong W input");
            void Step()
            {
                vehicle.SendMessage("FixedUpdate");
                Physics.Simulate(dt);
                Physics.SyncTransforms();
            }
            float yaw = 0, drift = 0;
            for (int n = 0; n < Mathf.RoundToInt(10 / dt); n++)
            {
                Step();
                yaw = Mathf.Max(yaw, Mathf.Abs(Mathf.DeltaAngle(0, body.rotation.eulerAngles.y)));
                drift = Mathf.Max(drift, Mathf.Abs(body.position.x));
            }
            float distance = body.position.z, speed = vehicle.Speed, heading = body.rotation.eulerAngles.y;
            if (direction != 0)
            {
                InputSystem.QueueStateEvent(keyboard, new KeyboardState(TestKey.W, direction < 0 ? TestKey.A : TestKey.D));
                InputSystem.Update();
                for (int i = 0; i < Mathf.RoundToInt(1 / dt); i++) Step();
            }
            float turn = Mathf.DeltaAngle(heading, body.rotation.eulerAngles.y);
            root.SetActive(false);
            Object.Destroy(root);
            return (yaw, drift, distance, speed, turn);
        }
    }
}
