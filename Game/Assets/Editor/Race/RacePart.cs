using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    /// <summary>
    /// The places for races: the arch over the ring road, the drift yard inside it, and the two spots on the beach road where Tiger
    /// Bhai and Kaal Bhai wait with their cars. Until their models are there, the gorilla in another colour stands in for them.
    /// To swap one in, put the model in Assets/Art/tiger_bhai or kaal_bhai (like other characters, also in ArtImport and
    /// SceneBuilder.Dress) and build the map again. Nothing changes here.
    /// </summary>
    public class RacePart : MapPart
    {
        const string Made = "Assets/Settings/Generated/";
        static readonly Rect Arena = new Rect(138, -68, 92, 80);
        const float GateLow = -34, GateHigh = -22;                      // the way in, on the side of the road

        static readonly Vector3 TigerSpot = new Vector3(72, 0, 66), KaalSpot = new Vector3(-72, 0, 66);

        static Rect Yard(Vector3 spot) => Rect.MinMaxRect(spot.x - 7, 61, spot.x + 7, 72.8f);

        public override IEnumerable<Rect> FlatLand()
        {
            yield return Rect.MinMaxRect(Arena.xMin - 6, Arena.yMin - 6, Arena.xMax + 4, Arena.yMax + 6);
            yield return Rect.MinMaxRect(Arena.xMax, GateLow - 3, 243, GateHigh + 3);
            yield return Yard(TigerSpot);
            yield return Yard(KaalSpot);
            yield return Rect.MinMaxRect(238, -8, 262, 0);                // the arch
        }

        static void Floor(Shapes s, float x0, float z0, float x1, float z1, float y, float tile) =>
            s.Quad(new Vector3(x0, y, z0), new Vector3(x0, y, z1), new Vector3(x1, y, z1), new Vector3(x1, y, z0), tile);

        public override void Build(Transform map)
        {
            void Own(GameObject o) => o.transform.SetParent(map, true);

            var ground = new Shapes();
            Floor(ground, Arena.xMin, Arena.yMin, Arena.xMax, Arena.yMax, 0, 2);
            Floor(ground, Arena.xMax, GateLow, 244, GateHigh, 0, 2);
            Own(SceneBuilder.Solid("Drift yard", ground.Make("race_yard"), "road"));

            var yards = new Shapes();
            foreach (var y in new[] { Yard(TigerSpot), Yard(KaalSpot) }) Floor(yards, y.xMin, y.yMin, y.xMax, y.yMax, 0, 2);
            Own(SceneBuilder.Solid("Race spots", yards.Make("race_spots"), "paving"));

            // Two circles to drift around, with a stack of tyres in the middle of each
            var paint = new Shapes();
            var tyres = new Shapes();
            var stacks = new GameObject("Tyre stacks");
            Own(stacks);
            foreach (var z in new[] { 20f, -20f })
            {
                var middle = new Vector3(Arena.center.x, 0, Arena.center.y + z);
                foreach (var radius in new[] { 7f, 15f })
                {
                    var circle = new List<Vector3>();
                    for (int i = 0; i < 48; i++) circle.Add(middle + Quaternion.Euler(0, i * 7.5f, 0) * Vector3.forward * radius);
                    paint.Strip(circle, .22f, .025f, 1);
                }
                for (int i = 0; i < 4; i++) tyres.Tube(middle + Vector3.up * (i * .26f), middle + Vector3.up * (i * .26f + .24f), 1.1f, 1.1f, 16);
                SceneBuilder.Block(stacks, middle + Vector3.up * .55f, new Vector3(1.7f, 1.1f, 1.7f));
            }

            // Low walls in gold and black
            var gold = new Shapes();
            var black = new Shapes();
            var walls = new GameObject("Yard walls");
            Own(walls);
            void Wall(float x0, float z0, float x1, float z1)
            {
                Vector3 a = new Vector3(x0, 0, z0), b = new Vector3(x1, 0, z1);
                bool along = Mathf.Abs(x1 - x0) > Mathf.Abs(z1 - z0);
                float length = Vector3.Distance(a, b);
                int n = Mathf.Max(1, Mathf.RoundToInt(length / 4));
                for (int i = 0; i < n; i++)
                    (i % 2 == 0 ? gold : black).Box(Vector3.Lerp(a, b, (i + .5f) / n) + Vector3.up * .4f, along ? new Vector3(length / n, .8f, .5f) : new Vector3(.5f, .8f, length / n));
                SceneBuilder.Block(walls, (a + b) / 2 + Vector3.up * .8f, along ? new Vector3(length, 1.6f, .5f) : new Vector3(.5f, 1.6f, length));
            }
            Wall(Arena.xMin, Arena.yMin, Arena.xMax, Arena.yMin);
            Wall(Arena.xMin, Arena.yMax, Arena.xMax, Arena.yMax);
            Wall(Arena.xMin, Arena.yMin, Arena.xMin, Arena.yMax);
            Wall(Arena.xMax, Arena.yMin, Arena.xMax, GateLow);
            Wall(Arena.xMax, GateHigh, Arena.xMax, Arena.yMax);

            // The arch, with a chequered beam above and a chequered line on the road
            float line = RaceRoad.At(RaceRoad.Line, 0, out _).z;
            var arch = new GameObject("Race arch");
            Own(arch);
            foreach (var x in new[] { 242.6f, 257.4f })
            {
                black.Box(new Vector3(x, 3.2f, line), new Vector3(.5f, 6.4f, .5f));
                SceneBuilder.Block(arch, new Vector3(x, 3.2f, line), new Vector3(.5f, 6.4f, .5f));
            }
            for (int row = 0; row < 2; row++)
            {
                for (int i = 0; i < 15; i++)
                    ((i + row) % 2 == 0 ? paint : black).Box(new Vector3(243 + i, 5.5f + row, line), new Vector3(1, 1, .5f));
                for (int i = 0; i < 12; i++)
                    Floor((i + row) % 2 == 0 ? paint : black, 244 + i, line - 1 + row, 245 + i, line + row, .03f, 1);
            }
            Own(SceneBuilder.Show("Race paint", paint.Make("race_paint"), "paint"));
            Own(SceneBuilder.Show("Race tyres", tyres.Make("race_tyres"), "tyre"));
            Own(SceneBuilder.Show("Race gold", gold.Make("race_gold"), "gold_paint"));
            Own(SceneBuilder.Show("Race black", black.Make("race_black"), "black"));
        }

        public override void Connect(Game game)
        {
            var races = new GameObject("Races").AddComponent<Races>();
            races.arena = Arena;
            races.arenaStart = new Vector3(206, 0, 4);
            races.arenaSeat = new Vector3(Arena.xMax + 2.5f, 0, -12);

            // White turns orange. On the other car blue turns red. Never the Lamborghini: its licence does not allow it.
            var tigerCar = Painted(game.whiteCarPrefab, "car_tiger", c =>
            {
                Color.RGBToHSV(c, out _, out float s, out float v);
                return s < .25f && v > .35f ? new Color(v, v * .3f, v * .03f, c.a) : c;
            });
            var kaalCar = Painted(game.blueCarPrefab != null ? game.blueCarPrefab : game.whiteCarPrefab, "car_kaal", c =>
            {
                Color.RGBToHSV(c, out _, out float s, out float v);
                return s < .25f && v > .35f ? new Color(v * .12f, v * .1f, v * .12f, c.a) : new Color(c.b, c.g * .3f, c.r * .5f, c.a);
            });
            races.racers = new[]
            {
                new Racer
                {
                    id = "tiger", title = "Tiger Bhai", car = tigerCar, carName = "Puli", parkAt = TigerSpot, laps = 1,
                    topSpeed = 46, power = 13, cornerSpeed = 26, driftScore = 3000, purse = 50_000_000
                },
                new Racer
                {
                    id = "kaal", title = "Kaal Bhai", car = kaalCar, carName = "Cheekati", parkAt = KaalSpot, laps = 2,
                    topSpeed = 53, power = 14.5f, cornerSpeed = 30, driftScore = 5500, purse = 100_000_000
                }
            };
            foreach (var r in races.racers) Person(r, r.id == "tiger" ? new Color(1, .62f, .32f) : new Color(.42f, .36f, .42f));
            Photo(tigerCar);
            Photo(kaalCar);
        }

        static void Person(Racer r, Color standIn)
        {
            string model = r.id + "_bhai";
            if (SceneBuilder.Load(model) == null)
            {
                model = "gorilla_bodyguard";
                r.tint = standIn;
                Debug.Log($"SHERU: {r.title} has no model yet, so the gorilla stands in for him.");
            }
            var made = SceneBuilder.Character(model, null);
            made.name = "racer_" + r.id;
            if (made.GetComponent<DriverFit>() == null) made.AddComponent<DriverFit>();
            r.body = PrefabUtility.SaveAsPrefabAsset(made, Made + made.name + ".prefab");
            Object.DestroyImmediate(made);

            var o = new GameObject(r.title);
            o.transform.SetPositionAndRotation(Races.Beside(r), Quaternion.Euler(0, r.parkTurn, 0));
            var c = o.AddComponent<CapsuleCollider>();
            c.height = 1.8f;
            c.radius = .4f;
            c.center = Vector3.up * .9f;
            var body = (GameObject)PrefabUtility.InstantiatePrefab(r.body, o.transform);
            var talker = r.person = o.AddComponent<Talker>();
            talker.who = "race_" + r.id;
            talker.title = r.title;
            talker.face = body.GetComponent<Face>();
            talker.clips = body.GetComponent<ClipPlayer>();
        }

        /// <summary>The same car in other colours. Its paint is in the mesh, so it gets its own meshes. Gold, glass and seats stay.</summary>
        static GameObject Painted(GameObject car, string name, System.Func<Color, Color> colour)
        {
            if (car == null) return null;
            var o = (GameObject)PrefabUtility.InstantiatePrefab(car);
            PrefabUtility.UnpackPrefabInstance(o, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            o.name = name;
            var gloss = SceneBuilder.Mat("car gloss");
            int n = 0;
            foreach (var f in o.GetComponentsInChildren<MeshFilter>(true))
            {
                var r = f.GetComponent<Renderer>();
                var old = f.sharedMesh;
                if (r == null || old == null || System.Array.IndexOf(r.sharedMaterials, gloss) < 0 || old.colors.Length != old.vertexCount) continue;
                var mesh = Object.Instantiate(old);
                mesh.name = $"{name}_{n++}";
                var colours = mesh.colors;
                var painted = new HashSet<int>();
                for (int i = 0; i < Mathf.Min(mesh.subMeshCount, r.sharedMaterials.Length); i++)
                    if (r.sharedMaterials[i] == gloss) painted.UnionWith(mesh.GetIndices(i));
                foreach (int i in painted) colours[i] = colour(colours[i]);
                mesh.colors = colours;
                f.sharedMesh = SceneBuilder.Save(mesh);
            }
            if (n == 0) Debug.LogWarning($"SHERU: {name} kept its old colours, because no paint was found on {car.name}.");
            var prefab = PrefabUtility.SaveAsPrefabAsset(o, Made + name + ".prefab");
            Object.DestroyImmediate(o);
            return prefab;
        }

        /// <summary>A picture of the car for the garage in the phone.</summary>
        static void Photo(GameObject car)
        {
            if (car == null) return;
            var o = Object.Instantiate(car, new Vector3(206, 0, -28), Quaternion.Euler(0, 215, 0));
            var eye = new GameObject("Photo").AddComponent<Camera>();
            eye.transform.position = new Vector3(206, 1.7f, -34.5f);
            eye.transform.LookAt(new Vector3(206, .55f, -28));
            eye.fieldOfView = 42;
            var picture = SceneBuilder.Shoot(eye, 960, 540);
            Object.DestroyImmediate(eye.gameObject);
            Object.DestroyImmediate(o);
            Directory.CreateDirectory("Assets/Resources/Garage");
            string path = $"Assets/Resources/Garage/{car.name}.png";
            File.WriteAllBytes(path, picture.EncodeToPNG());
            AssetDatabase.ImportAsset(path);
        }
    }
}
