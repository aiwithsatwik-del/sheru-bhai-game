using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.UIElements;

namespace SheruBhai.EditorTools
{
    /// <summary>
    /// Builds the first map from the models: mansion, gate, walls, beach road and sea.
    /// Mansion front faces +Z. Gate at z = 60, road at z = 80, beach after z = 92. Run it again after new models arrive.
    /// </summary>
    public static partial class SceneBuilder
    {
        public const string ScenePath = "Assets/Scenes/Estate.unity";
        const string Made = "Assets/Settings/Generated/";
        const float GateZ = 60, RoadZ = 80, ShoreZ = 104, HalfWidth = 52, BackZ = -49;

        static readonly Dictionary<string, Material> materials = new Dictionary<string, Material>();
        static Transform map;

        public static void Build()
        {
            materials.Clear();
            Directory.CreateDirectory(Made);
            Directory.CreateDirectory(CalledCars);
            Directory.CreateDirectory("Assets/Scenes");
            AssetDatabase.Refresh();
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            map = new GameObject("Map").transform;

            parts = MapPart.FindAll();
            flat = parts.SelectMany(p => p.FlatLand()).ToArray();
            wider = null;
            foreach (var r in parts.Select(p => p.World).Where(r => r != null))
                wider = wider == null ? r : Rect.MinMaxRect(Mathf.Min(wider.Value.xMin, r.Value.xMin), Mathf.Min(wider.Value.yMin, r.Value.yMin), Mathf.Max(wider.Value.xMax, r.Value.xMax), Mathf.Max(wider.Value.yMax, r.Value.yMax));
            var road = RoadLine();
            Land(road);
            Estate();
            Buildings();
            Swimmable();
            foreach (var p in parts)
            {
                var own = new GameObject(p.GetType().Name).transform;
                own.SetParent(map, false);
                p.Build(own);
                if (p.Joined) continue;
                KeepMoving(own);
                own.gameObject.AddComponent<StandsStill>();
            }
            Palms(road);
            NewModels(road);
            var world = Sky();
            var lamps = Lamps();
            world.lamps = lamps;

            var bike = BikePrefab("bike_sport");
            var superBike = Load("bike_super") != null ? BikePrefab("bike_super") : null;
            var whiteCar = CarPrefab("car_white_gold");
            bool special = Load(MainCar) != null;
            var car = special ? CarPrefab(MainCar) : whiteCar;
            var blueCar = Load("car_black_blue") != null ? CarPrefab("car_black_blue") : null;
            Place(bike, new Vector3(9, .02f, 22), 0);
            if (superBike != null) Place(superBike, new Vector3(-9, .02f, 22), 0);
            var moreBikes = BringBikes();
            for (int i = 0; i < moreBikes.Length; i++) Place(moreBikes[i].prefab, new Vector3(-10.5f - 1.5f * i, .02f, 22), 0);
            Place(car, new Vector3(13, .02f, 16.5f), 60);       // the two car places in mansion.json
            Place(special ? whiteCar : car, new Vector3(-13, .02f, 16.5f), -60);
            if (blueCar != null || special) Place(blueCar != null ? blueCar : car, new Vector3(21, .02f, 21), 60);

            var player = Sheru(new Vector3(0, .1f, 26));
            var camera = CameraRig();
            var crowd = new[] { Guard(new Vector3(-7.6f, 0, 63), 0), Guard(new Vector3(7.6f, 0, 63), 0), Guard(new Vector3(-3.6f, 0, 9.4f), 0), Guard(new Vector3(3.6f, 0, 9.4f), 0) };

            Sherini(new Vector3(2.9f, .45f, 4.8f), 0);         // beside the front door, out of the way in

            var game = new GameObject("Game").AddComponent<Game>();
            game.player = player;
            game.world = world;
            game.follow = camera;
            game.crowd = crowd.Where(c => c != null).ToArray();
            game.bikePrefab = bike;
            game.superBikePrefab = superBike;
            if (superBike != null) game.superBikeCredit = Credit("bike_super");
            game.moreBikes = moreBikes;
            game.moreCars = BringCars();
            game.carPrefab = car;
            game.carName = special ? MainCarName : "Vajra";
            game.carPicture = special ? MainCar : "car_white_gold";
            game.whiteCarPrefab = whiteCar;
            game.blueCarPrefab = blueCar;
            game.fighterPrefab = FighterPrefab();
            game.goldMaterial = Mat("gold");
            game.sheruRenderers = player.GetComponentsInChildren<Renderer>(true);
            game.headBone = player.GetComponentsInChildren<Transform>(true).FirstOrDefault(t => t.name == "Head");
            game.voice = camera.gameObject.AddComponent<AudioSource>();
            game.roarClip = AssetDatabase.LoadAssetAtPath<AudioClip>("Assets/Art/Audio/roar.wav");
            game.cheatList = CopyText("../Docs/cheat-codes.md", "cheats.txt");
            game.clipTable = CopyText("../Art/Animations/clips.csv", "clips.txt");
            player.follow = camera;
            Picture.Colours(camera.GetComponent<Camera>());

            foreach (var p in parts) p.Connect(game);

            Texture2D drawn = null;
            var shown = MapArea;
            foreach (var p in parts)
            {
                var own = p.DrawnMap(out var area);
                if (own != null) (drawn, shown) = (own, area);
            }
            Screens(drawn != null ? drawn : MapPicture(), shown);
            Reflections();
            foreach (var t in map.GetComponentsInChildren<Transform>(true))
                GameObjectUtility.SetStaticEditorFlags(t.gameObject, StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic);
            foreach (var t in moving)
                foreach (var c in t.GetComponentsInChildren<Transform>(true)) GameObjectUtility.SetStaticEditorFlags(c.gameObject, 0);
            moving.Clear();

            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            Count();
        }

        /// <summary>
        /// The car in the first car place: plaza, garage, quests and cheat 002. When Assets/Art/car_roadster exists it is used,
        /// otherwise the white and gold supercar. TEST VERSION ONLY: its licence forbids earning money with it, so take the folder
        /// out for a store release, unless the maker's written permission is on file. See Art/Kits/car_roadster/README.md.
        /// </summary>
        const string MainCar = "car_roadster", MainCarName = "Toofan";

        static readonly List<Transform> moving = new List<Transform>();
        static MapPart[] parts = new MapPart[0];
        static Rect[] flat = new Rect[0];
        /// <summary>The world is the big island (IslandPart), with its own land and sea around the city.</summary>
        internal static bool Island => wider != null && wider.Value.width > 3000;
        static Rect? wider;                          // set when a part of the map makes the world bigger

        /// <summary>For things that move in the game. Everything else in the map is joined together and cannot move.</summary>
        internal static void KeepMoving(Transform t) => moving.Add(t);

        // ---------------------------------------------------------------- land

        /// <summary>A closed loop with round corners. The front side runs along the beach.</summary>
        static List<Vector3> RoadLine()
        {
            const float left = -250, right = 250, back = -190, r = 70;
            var line = new List<Vector3>();
            void Corner(float cx, float cz, float from)
            {
                for (int i = 0; i <= 12; i++)
                {
                    float a = (from + i * 7.5f) * Mathf.Deg2Rad;
                    line.Add(new Vector3(cx + Mathf.Sin(a) * r, 0, cz + Mathf.Cos(a) * r));
                }
            }
            void Straight(Vector3 to)
            {
                var from = line[line.Count - 1];
                int n = Mathf.Max(1, Mathf.RoundToInt(Vector3.Distance(from, to) / 9));
                for (int i = 1; i < n; i++) line.Add(Vector3.Lerp(from, to, i / (float)n));
            }
            Corner(right - r, RoadZ - r, 0);
            Straight(new Vector3(right, 0, back + r));
            Corner(right - r, back + r, 90);
            Straight(new Vector3(left + r, 0, back));
            Corner(left + r, back + r, 180);
            Straight(new Vector3(left, 0, RoadZ - r));
            Corner(left + r, RoadZ - r, 270);
            Straight(line[0]);
            return line;
        }

        internal static float Height(float x, float z)
        {
            if (z > 116) return Mathf.Lerp(-2.6f, -7.5f, Mathf.InverseLerp(116, 175, z));     // deep enough to dive
            if (z > 92) return Mathf.Lerp(-.06f, -2.6f, Mathf.InverseLerp(94, 116, z));      // the beach goes down into the sea
            float outside = Mathf.Max(Mathf.Abs(x) - 268, -208 - z);
            float hills = outside <= 0 || wider != null ? 0 : Mathf.SmoothStep(0, 34, outside / 70) * (.7f + .3f * Mathf.PerlinNoise(x * .021f + 50, z * .021f + 50));
            hills *= Mathf.SmoothStep(0, 1, Mathf.InverseLerp(90, 30, z));                  // they run down to the beach, or the sea side shows a cut
            float inside = Mathf.Clamp01(Mathf.Min(Mathf.Min(232 - Mathf.Abs(x), z + 172), 62 - z) / 26);
            bool estate = Mathf.Abs(x) < 76 && z > -62;
            float bumps = estate ? 0 : inside * Mathf.Clamp01((Mathf.Max(Mathf.Abs(x) - 76, -62 - z)) / 25) * 6 * Mathf.PerlinNoise(x * .018f + 9, z * .018f + 3);
            float height = -.06f + hills + bumps;
            foreach (var land in Town.Select(t => t.land).Concat(flat))                             // every building stands on flat land with a soft edge
            {
                float away = Mathf.Max(Mathf.Max(land.xMin - x, x - land.xMax), Mathf.Max(land.yMin - z, z - land.yMax));
                if (away < 14) height = Mathf.Lerp(-.06f, height, Mathf.SmoothStep(0, 1, Mathf.InverseLerp(6, 14, away)));
            }
            return height;
        }

        static void Land(List<Vector3> road)
        {
            var holes = Pools().Select(p => Rect.MinMaxRect(p.water.min.x - .33f, p.water.min.z - .33f, p.water.max.x + .33f, p.water.max.z + .33f)).ToArray();       // the rim covers the cut
            Solid("Grass", (wider == null ? new Shapes().Grid(new Rect(-380, -330, 760, 422), 76, 42, Height, 3) : new Shapes().Grid(new Rect(-268, -208, 536, 300), 54, 30, Height, 3)).Cut(holes).Make("grass"), "grass");
            Solid("Beach", new Shapes().Grid(new Rect(-380, 92, 760, 10), 38, 2, Height, 1.8f).Make("beach"), "sand");
            Solid("Sea bed", new Shapes().Grid(new Rect(-380, 102, 760, 160), 19, 16, Height, 1.8f).Make("sea_bed"), "sea bed");
            Solid("Road", new Shapes().Strip(road, 12, 0, 2).Make("road"), "road");
            Show("Road lines", new Shapes().Strip(road, .22f, .025f, 1, 9, 9).Make("road_lines"), "paint");
            Show("Pavement", new Shapes().Strip(road, 14.4f, -.03f, 2).Make("pavement"), "paving");
            var plaza = new Shapes();
            plaza.Quad(new Vector3(-34, 0, 0), new Vector3(-34, 0, 46), new Vector3(34, 0, 46), new Vector3(34, 0, 0), 2);
            plaza.Quad(new Vector3(-5, 0, 46), new Vector3(-5, 0, RoadZ - 6), new Vector3(5, 0, RoadZ - 6), new Vector3(5, 0, 46), 2);
            Solid("Plaza", plaza.Cut(holes).Make("plaza"), "paving");

            // Jumps on the beach road, because bikes need something to jump
            var ramps = new Shapes();
            foreach (var x in new[] { -120f, 130f })
            {
                float d = Mathf.Sign(x);
                var a = new Vector3(x - 4 * d, -.02f, RoadZ + 1);
                var b = new Vector3(x + 4 * d, 1.5f, RoadZ + 1);
                var w = Vector3.forward * 4;
                if (d > 0) ramps.Quad(a, a + w, b + w, b);
                else ramps.Quad(b, b + w, a + w, a);
                var c = new Vector3(b.x, 0, b.z);
                ramps.Quad(c, c + w, b + w, b).Quad(b, b + w, c + w, c).Quad(a, b, c, c).Quad(a, c, b, b).Quad(a + w, c + w, b + w, b + w).Quad(a + w, b + w, c + w, c + w);
            }
            Solid("Ramps", ramps.Make("ramps"), "gold_paint");

            if (!Island)                              // the island has its own sea
            {
            var sea = Show("Sea", new Shapes().Grid(new Rect(-700, 94, 1400, 700), 14, 7, (x, z) => World.SeaLevel, 10).Make("sea"), "water");
            sea.GetComponent<Renderer>().shadowCastingMode = ShadowCastingMode.Off;
            }

            var edge = wider ?? Rect.MinMaxRect(-372, -322, 372, 130);
            foreach (var (centre, size) in Island ? new[]
            {
                (new Vector3(edge.xMin, 200, edge.center.y), new Vector3(20, 800, edge.height)), (new Vector3(edge.xMax, 200, edge.center.y), new Vector3(20, 800, edge.height)),
                (new Vector3(edge.center.x, 200, edge.yMin), new Vector3(edge.width, 800, 20)), (new Vector3(edge.center.x, 200, edge.yMax), new Vector3(edge.width, 800, 20))
            } : new[]
            {
                (new Vector3(edge.xMin, 30, (edge.yMin + 130) / 2), new Vector3(2, 90, 150 - edge.yMin)), (new Vector3(edge.xMax, 30, (edge.yMin + 130) / 2), new Vector3(2, 90, 150 - edge.yMin)),
                (new Vector3(edge.center.x, 30, edge.yMin), new Vector3(edge.width + 16, 90, 2))
            })
            {
                var wall = new GameObject("Edge of the map");
                wall.transform.SetParent(map);
                var box = wall.AddComponent<BoxCollider>();
                box.center = centre;
                box.size = size;
            }
        }

        /// <summary>The pools of the mansion that are deep enough, from "pools" in its two data files.</summary>
        static List<Waters.Pool> Pools()
        {
            var all = new List<Waters.Pool>();
            foreach (var kit in new[] { "mansion", "mansion_wing" })
            {
                if (Load(kit) == null || !File.Exists(Kit(kit))) continue;
                foreach (var p in JsonUtility.FromJson<HouseData>(File.ReadAllText(Kit(kit))).pools ?? new Area[0])
                    if (p.max[1] - p.min[1] > 1.45f) all.Add(new Waters.Pool { name = p.name, water = p.Bounds });
            }
            return all;
        }

        /// <summary>Tells the game where he can swim, and gives the pools their surface.</summary>
        static void Swimmable()
        {
            var waters = new GameObject("Waters").AddComponent<Waters>();
            waters.transform.SetParent(map, false);
            waters.pools = Pools().ToArray();
            waters.drops = Mat("splash drops");
            waters.rings = Mat("splash rings");
            foreach (var p in waters.pools)
            {
                var b = p.water;
                // A pool of a room lies inside the walls of the house, so it gets the light of the room
                bool room = b.center.z < 0;
                var quad = new Shapes().Quad(new Vector3(b.min.x, b.max.y, b.min.z), new Vector3(b.min.x, b.max.y, b.max.z), new Vector3(b.max.x, b.max.y, b.max.z), new Vector3(b.max.x, b.max.y, b.min.z));
                Show("Water of " + p.name, quad.Make("water_" + p.name), room ? "pool inside" : "pool deep");
            }
        }

        internal static GameObject Show(string name, Mesh mesh, string material)
        {
            var o = new GameObject(name);
            o.transform.SetParent(map);
            o.AddComponent<MeshFilter>().sharedMesh = Save(mesh);
            var r = o.AddComponent<MeshRenderer>();
            r.sharedMaterial = Mat(material);
            r.shadowCastingMode = ShadowCastingMode.Off;
            return o;
        }

        internal static GameObject Solid(string name, Mesh mesh, string material)
        {
            var o = Show(name, mesh, material);
            o.AddComponent<MeshCollider>().sharedMesh = o.GetComponent<MeshFilter>().sharedMesh;
            return o;
        }

        internal static Mesh Save(Mesh m)
        {
            var path = Made + m.name + ".asset";
            var old = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (old == null)
            {
                AssetDatabase.CreateAsset(m, path);
                return m;
            }
            EditorUtility.CopySerialized(m, old);
            return old;
        }

        // ---------------------------------------------------------------- buildings

        static void Estate()
        {
            var mansion = Model("mansion", new Vector3(0, 0, 0), 0);
            if (mansion != null)
            {
                // Simple boxes are much cheaper to walk against than the real mesh
                bool rooms = Load("mansion_inside") != null && File.Exists(Kit("mansion_inside"));
                if (!rooms) Block(mansion, new Vector3(0, 5, -17.5f), new Vector3(57, 10, 38.6f));
                Boxes(mansion, JsonUtility.FromJson<HouseData>(File.ReadAllText(Kit("mansion"))));
                Doors(mansion);
                if (rooms) Inside(mansion, "mansion_inside", "mansion_wing");
            }
            var gate = Model("gate_lion", new Vector3(0, 0, GateZ), 0);
            if (gate != null)
            {
                foreach (var x in new[] { -4.95f, 4.95f }) Block(gate, new Vector3(x, 2.1f, 0), new Vector3(1.9f, 4.2f, 1.9f));
                // Both halves stand open, so Sheru can drive straight out
                foreach (var leaf in gate.GetComponentsInChildren<Transform>().Where(t => t.name.Contains("gate_leaf")).ToArray()) OpenLeaf(leaf, gate.transform);
            }
            if (Model("fountain", new Vector3(0, 0, 34), 0) is GameObject real)
            {
                foreach (float turn in new[] { 0, 45 })                                    // eight sides
                    Block(real, new Vector3(0, .37f, 0), new Vector3(4.1f, .74f, 4.1f)).transform.rotation = Quaternion.Euler(0, turn, 0);
                Block(real, new Vector3(0, 1.1f, 0), new Vector3(2.4f, .7f, 2.4f));         // the bowls, so the camera stays out of them too
                Block(real, new Vector3(0, 2.4f, 0), new Vector3(1.5f, 1.9f, 1.5f));
                Show("Fountain water", new Shapes().Tube(Vector3.up * .3f, Vector3.up * .42f, 1.9f, 1.9f, 20).Make("fountain_water"), "pool").transform.position = real.transform.position;
            }
            else
            {
                var f = new Shapes().Tube(Vector3.zero, Vector3.up * .7f, 3.4f, 3.3f, 20).Tube(Vector3.up * .5f, Vector3.up * 2.3f, .45f, .35f, 10)
                    .Tube(Vector3.up * 1.4f, Vector3.up * 1.7f, .7f, 1.7f, 16).Tube(Vector3.up * 2.2f, Vector3.up * 2.5f, .4f, 1f, 14).Make("fountain_standin");
                var o = Solid("Fountain", f, "stone");
                o.transform.position = new Vector3(0, 0, 34);
            }
        }

        /// <summary>The data file of a kit. A town building and its rooms (NAME and NAME_inside) share one.</summary>
        static string Kit(string name)
        {
            string file = $"../Art/Kits/{name}/{name}.json", house = name.Replace("_inside", "");
            return File.Exists(file) ? file : $"../Art/Kits/{house}/{house}.json";
        }

#pragma warning disable 0649
        [System.Serializable]
        class HouseData
        {
            public Area[] rooms, doorways, pools;
            public Opening[] windows;
            public Box[] boxes;
            public Ramp[] ramps;
            public Lamp[] lamps;
            public Spot[] places;
        }

        [System.Serializable]
        class Spot
        {
            public string name, kind;
            public float[] at;
            public float yaw;
        }

        [System.Serializable]
        class Area
        {
            public string name;
            public string[] rooms;
            public string doors;                 // the shutter that closes this doorway
            public float[] min, max;
            public Bounds Bounds
            {
                get
                {
                    var b = new Bounds();
                    b.SetMinMax(V(min), V(max));
                    return b;
                }
            }
        }

        /// <summary>A window. From and to are Blender places along the wall, and outside is on the left of that way.</summary>
        [System.Serializable]
        class Opening
        {
            public string room;
            public float[] min, max, from, to;
            public Vector3 Outward => new Vector3(to[1] - from[1], 0, from[0] - to[0]).normalized;
        }

        [System.Serializable]
        class Box
        {
            public float[] centre, size;
            public float yaw;
        }

        [System.Serializable]
        class Ramp
        {
            public float[] from, to;
            public float width;
        }

        [System.Serializable]
        class Lamp
        {
            public float[] at;
            public float power;
        }
#pragma warning restore 0649

        static Vector3 V(float[] a) => new Vector3(a[0], a[1], a[2]);

        /// <summary>The rooms, with the wall boxes, stairs and doorways from the mansion's own data file.</summary>
        static void Boxes(GameObject house, HouseData data, float turn = 0)
        {
            var stand = Quaternion.Euler(0, turn, 0);
            foreach (var b in data.boxes) Block(house, stand * V(b.centre), V(b.size)).transform.rotation = Quaternion.Euler(0, turn + b.yaw, 0);
            foreach (var s in data.ramps ?? new Ramp[0])
            {
                // A sloped box whose top runs from the first step to the last one
                Vector3 from = stand * V(s.from), to = stand * V(s.to), way = to - from;
                var slope = Quaternion.LookRotation(way);
                Block(house, (from + to) / 2 - slope * Vector3.up * .1f, new Vector3(s.width, .2f, way.magnitude)).transform.rotation = slope;
            }
        }

        /// <summary>
        /// The rooms of a house, from one or more kits. A kit is Art/Kits/NAME/NAME.json plus the model Assets/Art/NAME, with its
        /// baked light in light_ROOM.png. A doorway may name a room of another kit of the same house, or "outside".
        /// The house may stand anywhere. Call Doors(house) first. A house with windows from the "windows" list must not be turned.
        /// </summary>
        static Rooms Inside(GameObject house, params string[] kits) => Inside(house, 0, null, kits);

        /// <summary>The same for a building that is turned by 0, 90, 180 or -90 degrees and may have doors that roll up.</summary>
        static Rooms Inside(GameObject house, float turn, RollDoor[] shutters, params string[] kits)
        {
            var at = house.transform.position;
            var stand = Quaternion.Euler(0, turn, 0);
            var ready = kits.Where(k => Load(k) != null && File.Exists(Kit(k))).ToArray();
            var datas = ready.Select(k => JsonUtility.FromJson<HouseData>(File.ReadAllText(Kit(k)))).ToArray();
            var names = datas.SelectMany(d => d.rooms).Select(a => a.name).ToList();
            var owner = new GameObject("Rooms of " + house.name);
            owner.transform.SetParent(map, false);
            var rooms = owner.AddComponent<Rooms>();
            var all = new List<Rooms.Room>();
            Bounds Turned(Bounds b)
            {
                var size = stand * b.size;
                return new Bounds(stand * b.center, new Vector3(Mathf.Abs(size.x), Mathf.Abs(size.y), Mathf.Abs(size.z)));
            }
            Bounds There(Bounds b) => new Bounds(Turned(b).center + at, Turned(b).size);

            for (int k = 0; k < ready.Length; k++)
            {
                var data = datas[k];
                Boxes(house, data, turn);
                var inside = Model(ready[k], at, turn);
                var parts = inside.GetComponentsInChildren<Renderer>(true);
                foreach (var r in parts) r.shadowCastingMode = ShadowCastingMode.Off;        // the sun does not come in here
                foreach (var area in data.rooms)
                {
                    var bounds = There(area.Bounds);
                    var room = new Rooms.Room
                    {
                        name = area.name,
                        bounds = bounds,
                        renderers = parts.Where(r => !r.name.StartsWith("room_") && !r.name.StartsWith("far_room_") && bounds.Contains(r.bounds.center)).ToArray(),
                        full = parts.Where(r => Key(r.name) == "room_" + area.name).ToArray(),
                        distant = parts.Where(r => Key(r.name) == "far_room_" + area.name).ToArray(),
                        lamps = Lamps(owner.transform, area.Bounds, data.lamps, at, stand)
                    };
                    all.Add(room);
                    var light = AssetDatabase.LoadAssetAtPath<Texture2D>($"Assets/Art/{ready[k]}/light_{area.name}.png");
                    if (light == null) continue;
                    foreach (var r in room.full.Concat(room.distant)) r.sharedMaterials = r.sharedMaterials.Select(m => Lit(m, area.name, light)).ToArray();
                    foreach (var l in room.lamps) l.intensity *= .3f;       // now only for Sheru and for shine on gold and marble
                }
            }
            rooms.rooms = all.ToArray();

            // A door belongs to the doorway its hinge stands in
            var doors = moving.Where(t => t != null && t.name.StartsWith("door_")).ToArray();
            Material glass = Mat("glass"), clear = Indoors("clear");
            rooms.doorways = datas.SelectMany(d => d.doorways).Where(d => d.rooms.All(r => r == "outside" || names.Contains(r))).Select(d =>
            {
                var near = There(d.Bounds);
                near.Expand(.5f);
                bool outside = d.rooms.Contains("outside");
                var mine = outside ? doors.Where(t => near.Contains(t.position)).ToArray() : new Transform[0];
                var rolling = (shutters ?? new RollDoor[0]).Where(t => t.name == d.doors).ToArray();
                bool window = shutters != null && outside && mine.Length == 0 && rolling.Length == 0;
                return new Rooms.Doorway
                {
                    a = names.IndexOf(d.rooms[0]),
                    b = names.IndexOf(d.rooms[1]),
                    bounds = There(d.Bounds),
                    doors = mine,
                    shutters = rolling,
                    window = window,
                    glass = window || mine.Length > 0 && mine.All(t => t.GetComponentsInChildren<Renderer>(true).Any(r => r.sharedMaterials.Contains(glass) || r.sharedMaterials.Contains(clear)))
                };
            }).ToArray();
            rooms.windows = datas.SelectMany(d => d.windows ?? new Opening[0]).Where(w => names.Contains(w.room)).Select(w =>
            {
                var b = new Bounds();
                b.SetMinMax(V(w.min), V(w.max));
                var beside = There(b).center + w.Outward * .6f;
                return new Rooms.Window { room = names.IndexOf(w.room), bounds = There(b), outward = w.Outward, courtyard = all.Any(r => r.bounds.Contains(beside)) };
            }).ToArray();

            // The window glass is a mirror from far away and see-through from close by
            var shell = house.GetComponentsInChildren<Renderer>(true).Concat(rooms.doorways.SelectMany(d => d.doors).SelectMany(t => t.GetComponentsInChildren<Renderer>(true)));
            rooms.panes = shell.SelectMany(r => r.sharedMaterials.Select((m, slot) => (m, slot)).Where(x => x.m == glass).Select(x => new Rooms.Pane { renderer = r, slot = x.slot })).ToArray();
            rooms.mirrorGlass = glass;
            rooms.clearGlass = SeeThrough("clear glass", new Color(.1f, .14f, .17f, .2f), .95f);
            var around = rooms.rooms[0].bounds;
            foreach (var r in rooms.rooms) around.Encapsulate(r.bounds);
            rooms.house = around;
            rooms.solid = Solids(rooms.rooms.Select(r => r.bounds).ToArray());
            return rooms;
        }

        /// <summary>
        /// The largest boxes that rooms fill together. Each room grows as long as only rooms and the walls between them are inside.
        /// They end 0.4 m inside the outer walls.
        /// </summary>
        static Bounds[] Solids(Bounds[] rooms)
        {
            const float wall = .35f, step = .5f;
            bool Filled(Vector3 p) => rooms.Any(r => r.SqrDistance(p) <= wall * wall);
            bool Full(Bounds b)
            {
                int nx = Mathf.CeilToInt(b.size.x / step), ny = Mathf.CeilToInt(b.size.y / step), nz = Mathf.CeilToInt(b.size.z / step);
                for (int x = 0; x <= nx; x++) for (int y = 0; y <= ny; y++) for (int z = 0; z <= nz; z++)
                    if (!Filled(b.min + new Vector3(b.size.x * x / nx, b.size.y * y / ny, b.size.z * z / nz))) return false;
                return true;
            }
            var all = new List<Bounds>();
            foreach (var room in rooms)
            {
                var box = room;
                for (bool grew = true; grew;)
                {
                    grew = false;
                    for (int side = 0; side < 6; side++)
                    {
                        Vector3 lo = box.min, hi = box.max, more = Vector3.zero;
                        more[side / 2] = step;
                        var slice = new Bounds();
                        if (side % 2 == 0) slice.SetMinMax(lo - more, hi - Vector3.Scale(hi - lo, more / step));
                        else slice.SetMinMax(lo + Vector3.Scale(hi - lo, more / step), hi + more);
                        if (!Full(slice)) continue;
                        box.Encapsulate(slice);
                        grew = true;
                    }
                }
                box.Expand(-.8f);
                if (!all.Any(b => b.Contains(box.min) && b.Contains(box.max))) all.Add(box);
            }
            // Two boxes that are nearly the same are of no use
            var best = new List<Bounds>();
            foreach (var b in all.OrderByDescending(b => b.size.x * b.size.y * b.size.z))
            {
                bool same = false;
                foreach (var o in best)
                {
                    var both = new Bounds();
                    both.SetMinMax(Vector3.Max(b.min, o.min), Vector3.Min(b.max, o.max));
                    var s = both.size;
                    same |= s.x > 0 && s.y > 0 && s.z > 0 && s.x * s.y * s.z > .8f * b.size.x * b.size.y * b.size.z;
                }
                if (!same && best.Count < 4) best.Add(b);
            }
            return best.ToArray();
        }

        // ---------------------------------------------------------------- the town

        /// <summary>
        /// Buildings with an inside, made by Tools/build_NAME.py. land is the flat place it stands on, with its yard, seen from
        /// above (x, z). Palms, the owner's own models and hills stay away from it.
        /// </summary>
        static readonly (string name, Vector3 at, float turn, Rect land)[] Town =
        {
            ("garage", new Vector3(100, 0, 66), 0, Rect.MinMaxRect(87, 50, 114, 79)),
            ("cafe", new Vector3(-120, 0, 66), 0, Rect.MinMaxRect(-142, 46, -98, 79)),
            ("house", new Vector3(-235, 0, -20), -90, Rect.MinMaxRect(-243, -31, -222, -9)),
            ("auction", new Vector3(-76, 0, 70), 0, Rect.MinMaxRect(-93, 40, -59, 78)),
        };

        internal static bool Taken(float x, float z, float gap = 0) => Town.Select(t => t.land).Concat(flat).Any(r => x > r.xMin - gap && x < r.xMax + gap && z > r.yMin - gap && z < r.yMax + gap);

        static void Buildings()
        {
            foreach (var (name, at, turn, _) in Town)
            {
                string file = Kit(name);
                if (!File.Exists(file) || Load(name) == null || Load(name + "_inside") == null)
                {
                    Debug.LogWarning("SHERU: " + name + " is not ready");
                    continue;
                }
                var house = Model(name, at, turn);
                PrefabUtility.UnpackPrefabInstance(house, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
                // Doors, shutters and dark glass have one version, which stays as long as the building is drawn
                var group = house.GetComponent<LODGroup>();
                var parts = house.GetComponentsInChildren<Renderer>(true).Where(r => Moves(r.name)).ToArray();
                if (group != null)
                    group.SetLODs(group.GetLODs().Select(l => new LOD(l.screenRelativeTransitionHeight, l.renderers.Where(r => !Moves(r.name)).Concat(parts).ToArray())).ToArray());
                var stand = Quaternion.Euler(0, turn, 0);
                var data = JsonUtility.FromJson<HouseData>(File.ReadAllText(file));
                var shutters = Shutters(house, at, stand);
                Doors(house, turn);
                var rooms = Inside(house, turn, shutters, name + "_inside");
                rooms.shades = parts.Where(r => r.name.StartsWith("shade_")).ToArray();
                foreach (var spot in data.places ?? new Spot[0])
                {
                    var place = at + stand * V(spot.at);
                    if (spot.kind == "car" && Load("car_white_gold") != null)
                    {
                        // Only to look at: a car on the lift
                        var car = Model("car_white_gold", place, turn + spot.yaw);
                        car.transform.SetParent(rooms.transform, true);
                        var workshop = rooms.rooms.First(r => r.bounds.Contains(place));
                        workshop.renderers = workshop.renderers.Concat(car.GetComponentsInChildren<Renderer>()).ToArray();
                    }
                    if (spot.kind != "park") continue;
                    var bay = new GameObject("Repair bay").AddComponent<RepairBay>();
                    bay.transform.SetParent(rooms.transform.parent, false);
                    bay.transform.SetPositionAndRotation(place, stand);
                }
            }
        }

        /// <summary>Every spot from the data files of the villa and the town, in the world: seats (sit), beds (sleep), the throne and more.</summary>
        internal static List<(string building, string name, string kind, Vector3 at, float yaw)> Places()
        {
            var all = new List<(string, string, string, Vector3, float)>();
            var kits = new[] { ("mansion", Vector3.zero, 0f), ("mansion_inside", Vector3.zero, 0f), ("mansion_wing", Vector3.zero, 0f) }.Concat(Town.Select(t => (t.name, t.at, t.turn)));
            foreach (var (name, at, turn) in kits)
            {
                bool town = Town.Any(t => t.name == name);
                if (!File.Exists(Kit(name)) || Load(name) == null || town && Load(name + "_inside") == null) continue;
                foreach (var s in JsonUtility.FromJson<HouseData>(File.ReadAllText(Kit(name))).places ?? new Spot[0])
                    all.Add((name, s.name, s.kind, at + Quaternion.Euler(0, turn, 0) * V(s.at), turn + s.yaw));
            }
            return all;
        }

        static bool Moves(string part) => part.StartsWith("door_") || part.StartsWith("shutter_") || part.StartsWith("shade_");

        /// <summary>Puts the panels shutter_1_1, shutter_1_2 ... on one rolling door each.</summary>
        static RollDoor[] Shutters(GameObject house, Vector3 at, Quaternion stand)
        {
            var doors = new List<RollDoor>();
            var parts = house.GetComponentsInChildren<Renderer>(true).Where(r => r.name.StartsWith("shutter_")).ToArray();
            foreach (var door in parts.GroupBy(r => string.Join("_", r.name.Split('_').Take(2))))
            {
                var panels = door.OrderBy(r => int.Parse(r.name.Split('_')[2])).ToArray();
                // Measured with the building facing +Z, because the boxes are only exact then
                var boxes = panels.Select(r => { var b = new Bounds(Quaternion.Inverse(stand) * (r.bounds.center - at), Vector3.zero); var s = Quaternion.Inverse(stand) * r.bounds.size; b.size = new Vector3(Mathf.Abs(s.x), Mathf.Abs(s.y), Mathf.Abs(s.z)); return b; }).ToArray();
                float width = boxes[1].size.x, step = boxes[2].center.y - boxes[1].center.y, floor = boxes[1].center.y - step * 1.5f;
                var o = new GameObject(door.Key);
                o.transform.SetParent(house.transform.parent, false);
                o.transform.SetPositionAndRotation(at + stand * new Vector3(boxes[1].center.x, floor, boxes[1].center.z), stand);
                var roll = o.AddComponent<RollDoor>();
                roll.panelHeight = step;
                roll.height = step * panels.Length;
                roll.width = width;
                roll.panels = panels.Select((r, i) =>
                {
                    var p = new GameObject("Panel " + (i + 1)).transform;
                    p.SetParent(o.transform, false);
                    p.localPosition = Vector3.up * step * (i + .5f);
                    r.transform.SetParent(p, true);
                    return p;
                }).ToArray();
                var box = o.AddComponent<BoxCollider>();
                box.center = Vector3.up * roll.height / 2;
                box.size = new Vector3(width, roll.height, .12f);
                moving.Add(o.transform);
                doors.Add(roll);
            }
            return doors.ToArray();
        }

        /// <summary>
        /// Two warm lights without shadows for each room, one for each half, until the baked room light is ready.
        /// They are off while nobody sees the room.
        /// </summary>
        static Light[] Lamps(Transform parent, Bounds room, Lamp[] lamps, Vector3 at, Quaternion stand)
        {
            float power = Mathf.Clamp(lamps.Where(l => room.Contains(V(l.at))).Sum(l => l.power) / 40, 1, 2.2f);
            bool wide = room.size.x > room.size.z;
            return new[] { -.24f, .24f }.Select(side =>
            {
                var l = new GameObject("Room light").AddComponent<Light>();
                l.transform.SetParent(parent, false);
                l.transform.position = at + stand * (room.center + new Vector3(wide ? room.size.x * side : 0, room.size.y * .22f, wide ? 0 : room.size.z * side));
                l.transform.rotation = Quaternion.identity;
                l.type = LightType.Point;
                l.color = new Color(1, .82f, .6f);
                l.range = Mathf.Max(room.size.x, room.size.z) * .85f;
                l.intensity = power * room.size.y;
                l.shadows = LightShadows.None;
                return l;
            }).ToArray();
        }

        /// <summary>
        /// Every part whose name starts with "door_" swings on a hinge at its own origin. All its distances hang on
        /// one moving object with one collision box.
        /// </summary>
        static void Doors(GameObject house, float turn = 0)
        {
            var parts = house.GetComponentsInChildren<MeshFilter>(true).Where(f => f.name.StartsWith("door_")).ToArray();
            if (parts.Length == 0) return;
            if (PrefabUtility.IsPartOfPrefabInstance(house)) PrefabUtility.UnpackPrefabInstance(house, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            foreach (var door in parts.GroupBy(f => Key(f.name)))
            {
                var near = door.OrderBy(f => f.name).First();
                var o = new GameObject(door.Key);
                o.transform.SetParent(house.transform.parent, false);
                o.transform.SetPositionAndRotation(near.transform.position, Quaternion.Euler(0, turn, 0));
                foreach (var f in door) f.transform.SetParent(o.transform, true);
                moving.Add(o.transform);
                var box = near.GetComponent<Renderer>().bounds;
                var c = o.AddComponent<BoxCollider>();
                bool across = Mathf.Abs(Mathf.Sin(turn * Mathf.Deg2Rad)) > .5f;
                float wide = across ? box.size.z : box.size.x, thick = across ? box.size.x : box.size.z;
                c.center = o.transform.InverseTransformPoint(box.center);
                c.size = new Vector3(wide - .03f, box.size.y - .04f, Mathf.Max(.08f, thick * .6f));      // a little air, so it never scrapes
                var rb = o.AddComponent<Rigidbody>();
                rb.mass = 45;
                rb.useGravity = false;
                rb.angularDamping = 1.6f;
                rb.interpolation = RigidbodyInterpolation.Interpolate;
                var hinge = o.AddComponent<HingeJoint>();
                hinge.anchor = Vector3.zero;
                hinge.axis = Vector3.up;
                hinge.limits = new JointLimits { min = -100, max = 100, bounciness = .1f };
                hinge.useLimits = true;
                hinge.spring = new JointSpring { spring = 34, damper = 26, targetPosition = 0 };
                hinge.useSpring = true;
                o.AddComponent<SwingDoor>().width = wide;
            }
        }

        /// <summary>"door_left_LOD1" becomes "door_left".</summary>
        static string Key(string n) => n.Split(new[] { "_LOD" }, System.StringSplitOptions.None)[0];

        static void OpenLeaf(Transform leaf, Transform gate)
        {
            moving.Add(leaf);
            var r = leaf.GetComponent<Renderer>();
            if (r == null) return;
            bool left = r.bounds.center.x < gate.position.x;
            var hinge = new Vector3(gate.position.x + (left ? -4.1f : 4.1f), 0, gate.position.z);
            leaf.RotateAround(hinge, Vector3.up, left ? 96 : -96);
        }


        internal static GameObject Block(GameObject owner, Vector3 centre, Vector3 size)
        {
            var o = new GameObject("Block");
            o.transform.SetParent(owner.transform, false);
            o.transform.position = owner.transform.position + centre;
            o.transform.rotation = Quaternion.identity;
            o.AddComponent<BoxCollider>().size = size;
            return o;
        }

        internal static GameObject Load(string name) => AssetDatabase.LoadAssetAtPath<GameObject>($"Assets/Art/{name}/{name}.fbx");

        internal static GameObject Model(string name, Vector3 at, float turn)
        {
            var asset = Load(name);
            if (asset == null) return null;
            var o = (GameObject)PrefabUtility.InstantiatePrefab(asset, map);
            o.transform.SetPositionAndRotation(at, Quaternion.Euler(0, turn, 0) * asset.transform.rotation);
            Dress(o, name);
            return o;
        }

        /// <summary>Gives a model the game's materials and its close, medium and far versions.</summary>
        static void Dress(GameObject o, string name, System.Func<string, Material> own = null)
        {
            foreach (var r in o.GetComponentsInChildren<Renderer>(true))
                r.sharedMaterials = r.sharedMaterials.Select(m => own != null ? own(m == null ? "m0" : Clean(m.name)) : ArtImport.IsCharacterName(name) ? Skin(name) : name.EndsWith("_inside") || name == "mansion_wing" || name == "auction_props" || Town.Any(t => t.name == name) ? Indoors(m == null ? "plaster" : Clean(m.name)) : Building(name, m == null ? "stone" : Clean(m.name))).ToArray();
            var levels = new List<Renderer>[3];
            foreach (var r in o.GetComponentsInChildren<Renderer>(true))
            {
                int i = r.name.LastIndexOf("_LOD", System.StringComparison.OrdinalIgnoreCase);     // some parts are named Wheel_rear_LOD0_LOD1
                int level = i >= 0 && i + 4 < r.name.Length ? r.name[i + 4] - '0' : -1;
                if (level < 0 || level > 2) level = r.name.EndsWith(".001") ? 1 : r.name.EndsWith(".002") ? 2 : 0;
                (levels[level] ??= new List<Renderer>()).Add(r);
                if (level == 2) r.shadowCastingMode = ShadowCastingMode.Off;
            }
            foreach (var old in o.GetComponentsInChildren<LODGroup>(true)) Object.DestroyImmediate(old);
            if (levels[1] == null) return;
            var group = o.AddComponent<LODGroup>();
            bool big = name == "mansion";
            // The cafe is 41 m wide with its garden, so it would stay at its full detail up to 85 m. This is about 47 m.
            float[] switches = big ? new[] { .55f, .2f, .01f } : name == "cafe" ? new[] { .75f, .25f, .015f } : new[] { .42f, .14f, .015f };
            group.SetLODs(Enumerable.Range(0, 3).Where(i => levels[i] != null).Select(i => new LOD(switches[i], levels[i].ToArray())).ToArray());
            group.RecalculateBounds();
        }

        /// <summary>The same material with one room's baked light. Glass, mirrors, screens and lamps stay as they are.</summary>
        static Material Lit(Material plain, string room, Texture2D light)
        {
            string name = Path.GetFileNameWithoutExtension(AssetDatabase.GetAssetPath(plain)).Replace("mat_", "").Replace("inside ", "");
            if (name == "crystal" || name == "mirror" || name == "screen" || name == "light" || name == "glow" || name == "clear") return plain;
            string own = "room " + room + " " + name;
            if (materials.TryGetValue(own, out var found)) return found;
            bool finish = plain.shader.name == "Sheru/Finish", tinted = plain.IsKeywordEnabled("_BUILDING");
            var m = New(own, "Sheru/Finish");
            Texture mask;
            if (finish)
            {
                m.CopyPropertiesFromMaterial(plain);
                mask = plain.IsKeywordEnabled("_DETAIL") ? plain.GetTexture("_MaskMap") : null;
                m.SetTextureScale("_BaseMap", Vector2.one);
            }
            else
            {
                mask = plain.GetTexture("_MetallicGlossMap");
                m.SetTexture("_DetailMap", plain.GetTexture("_BaseMap"));
                m.SetTexture("_BumpMap", plain.GetTexture("_BumpMap"));
                m.SetTexture("_MaskMap", mask);
                m.SetFloat("_Metallic", plain.GetFloat("_Metallic"));
                m.SetFloat("_Smoothness", plain.GetFloat("_Smoothness"));
                m.SetColor("_Tint", plain.GetColor("_BaseColor"));
            }
            if (mask == null)                       // one smoothness for all of it, so there is no picture to stretch
            {
                m.SetFloat("_Contrast", 1);
                m.SetFloat("_Goal", m.GetFloat("_Middle"));
            }
            m.SetTexture("_BaseMap", light);
            m.SetFloat("_UseMask", mask != null ? 1 : 0);
            m.SetFloat("_MeshPaint", finish && !tinted ? 1 : 0);
            m.SetFloat("_UseDetail", 1);
            m.SetFloat("_UseBake", 0);
            m.SetFloat("_UseRoom", 1);
            m.SetFloat("_Outdoor", 0);
            m.DisableKeyword("_BUILDING");
            m.EnableKeyword("_DETAIL");
            m.EnableKeyword("_ROOM");
            return materials[own] = m;
        }

        /// <summary>Materials of the rooms. Cloth, paint, plaster and lamps take their colours from the mesh.</summary>
        static Material Indoors(string name)
        {
            const string sheet = "Assets/Art/mansion_inside/pictures_";
            if (name == "water") return Mat("pool");
            string own = "inside " + name;
            if (materials.TryGetValue(own, out var found)) return found;
            Texture2D Get(string kind) => AssetDatabase.LoadAssetAtPath<Texture2D>($"Assets/Art/Textures/tex_{name}_{kind}.png");
            Material m;
            switch (name)
            {
                case "cloth":
                case "paint":
                case "plaster":
                case "steel":
                case "rubber":
                    m = Finish(own, name == "steel" ? .95f : 0, name switch { "steel" => .68f, "paint" => .55f, "rubber" => .24f, _ => .2f });
                    if (name == "cloth") m.SetFloat("_Cull", 0);
                    if (Get("basecolor") == null || Get("normal") == null || Get("mask") == null) break;
                    m.SetTexture("_DetailMap", Get("basecolor"));
                    m.SetTextureScale("_DetailMap", Vector2.one * (name == "cloth" ? 2 : name == "plaster" ? .5f : 1));     // the first UVs are in metres
                    m.SetTexture("_BumpMap", Get("normal"));
                    m.SetTexture("_MaskMap", Get("mask"));
                    m.SetFloat("_UseDetail", 1);
                    m.EnableKeyword("_DETAIL");
                    break;
                case "town_pictures":                    // posters, menus, tiles and labels of the town buildings
                    m = New(own, "Universal Render Pipeline/Lit");
                    m.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/town_pictures_basecolor.png"));
                    m.SetColor("_BaseColor", Color.white);
                    m.SetFloat("_Smoothness", .4f);
                    break;
                case "town_decals":                      // rain streaks, scuffs and leaves with soft edges, just in front of walls and floors
                    m = SeeThrough(own, Color.white, .2f);
                    m.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/town_decals_basecolor.png"));
                    m.SetFloat("_BlendModePreserveSpecular", 0);         // no shine where the picture is empty
                    m.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
                    m.DisableKeyword("_ALPHAPREMULTIPLY_ON");
                    m.SetShaderPassEnabled("ShadowCaster", false);
                    break;
                case "clear": m = SeeThrough(own, new Color(.05f, .07f, .08f, .2f), .95f); break;
                case "glow":                             // coloured light strips: the colour is in the mesh, brighter than white so they shine
                    m = New(own, "Universal Render Pipeline/Particles/Unlit");
                    m.SetColor("_BaseColor", new Color(1.9f, 1.9f, 1.9f, 1));
                    break;
                case "pictures":
                case "screen":
                    m = New(own, "Universal Render Pipeline/Lit");
                    var picture = AssetDatabase.LoadAssetAtPath<Texture2D>(sheet + "basecolor.png") ?? AssetDatabase.LoadAssetAtPath<Texture2D>(sheet + "starter.png");
                    m.SetTexture("_BaseMap", picture);
                    m.SetColor("_BaseColor", Color.white);
                    m.SetFloat("_Smoothness", name == "screen" ? .85f : .45f);
                    if (name == "pictures") break;
                    m.SetTexture("_EmissionMap", picture);
                    m.SetColor("_EmissionColor", Color.white * 1.2f);
                    m.EnableKeyword("_EMISSION");
                    break;
                case "crystal":
                case "mirror":
                    m = New(own, "Universal Render Pipeline/Lit");
                    m.SetColor("_BaseColor", name == "mirror" ? new Color(.92f, .93f, .95f) : new Color(.86f, .91f, .97f));
                    m.SetFloat("_Metallic", name == "mirror" ? 1 : .55f);
                    m.SetFloat("_Smoothness", name == "mirror" ? 1 : .93f);
                    break;
                default: return Mat(name);
            }
            return materials[own] = m;
        }

        /// <summary>A building's own material with its baked shadows, worn edges and dirt. Without a bake it gets the shared one.</summary>
        static Material Building(string model, string name)
        {
            if (name == "water") return Mat("pool");                    // "water" is the sea
            if (name == "car inside") return CarInside(model);
            if (CarPictures(model, name) is Material pictures) return pictures;
            var bake = AssetDatabase.LoadAssetAtPath<Texture2D>($"Assets/Art/{model}/{model}_bake.png");
            Texture2D Get(string kind) => AssetDatabase.LoadAssetAtPath<Texture2D>($"Assets/Art/Textures/tex_{(name == "black" ? "black_metal" : name)}_{kind}.png");
            if (bake == null || name == "glass" || name == "light" || name == "leaf" || Get("basecolor") == null || Get("normal") == null || Get("mask") == null) return Mat(name, model);
            string own = model + " " + name;
            if (materials.TryGetValue(own, out var found)) return found;
            var m = Tiled(own, name, $"Assets/Art/Textures/tex_{(name == "black" ? "black_metal" : name)}_");
            m.SetTexture("_BaseMap", bake);
            m.SetFloat("_Baked", 1);
            return materials[own] = m;
        }

        /// <summary>Seats, dashboard and door panels of one car: one set of pictures, and the screens and light strips glow.</summary>
        static Material CarInside(string model)
        {
            string own = model + " inside", start = $"Assets/Art/{model}/{model}_inside_";
            if (materials.TryGetValue(own, out var found)) return found;
            var m = New(own, "Universal Render Pipeline/Lit");
            m.SetColor("_BaseColor", Color.white);
            m.SetFloat("_Smoothness", .4f);
            Pictures(m, start);
            Glow(m, start);
            return materials[own] = m;
        }

        /// <summary>Lamps and screens shine, when the pictures say where.</summary>
        static void Glow(Material m, string start)
        {
            var glow = AssetDatabase.LoadAssetAtPath<Texture2D>(start + "emission.png");
            if (glow == null) return;
            m.EnableKeyword("_EMISSION");
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            m.SetTexture("_EmissionMap", glow);
            m.SetColor("_EmissionColor", Color.white * 1.6f);
        }

        static string Clean(string name)
        {
            name = name.Replace(" (Instance)", "");
            int dot = name.LastIndexOf('.');
            return (dot > 0 && int.TryParse(name.Substring(dot + 1), out _) ? name.Substring(0, dot) : name).ToLowerInvariant();
        }

#pragma warning disable 0649
        [System.Serializable]
        class Catalogue { public Found[] models; }

        [System.Serializable]
        class Found
        {
            public string name, kind, status;
            public float[] size;
            public Surface[] materials;
        }

        [System.Serializable]
        class Surface
        {
            public float metallic, smoothness, alpha;
            public float[] color;
            public bool cutout, pictures, mesh_colors;
        }
#pragma warning restore 0649

        /// <summary>
        /// Models that Tools/bring_in.py prepared. Buildings stand along the inside of the road, cars and bikes park at
        /// the roadside, small things line the beach, and plants grow in the open land. Every model gets a place.
        /// </summary>
        static void NewModels(List<Vector3> road)
        {
            const string folder = "Assets/Art/Props/";
            if (!File.Exists(folder + "catalogue.json")) return;
            var all = JsonUtility.FromJson<Catalogue>(File.ReadAllText(folder + "catalogue.json")).models.Where(m => m.status != "STOP").ToArray();
            Found[] Kind(params string[] kinds) => all.Where(m => kinds.Contains(m.kind)).OrderBy(m => m.name).ToArray();
            var random = new System.Random(11);
            int placed = 0;

            void Put(Found m, Vector3 at, float turn, bool solid = true)
            {
                var asset = AssetDatabase.LoadAssetAtPath<GameObject>(folder + m.name + "/" + m.name + ".fbx");
                if (asset == null) return;
                var o = (GameObject)PrefabUtility.InstantiatePrefab(asset, map);
                o.transform.SetPositionAndRotation(at, Quaternion.Euler(0, turn, 0) * asset.transform.rotation);
                Dress(o, m.name, material => Bought(m, material));
                placed++;
                if (!solid) return;
                var box = new GameObject("Block");
                box.transform.SetParent(map, false);
                box.transform.SetPositionAndRotation(at, Quaternion.Euler(0, turn, 0));
                var c = box.AddComponent<BoxCollider>();
                c.size = new Vector3(m.size[0], m.size[2], m.size[1]);
                c.center = Vector3.up * m.size[2] / 2;
            }

            // Walks along the road and hands out places on its inner side. Each model stands once, then they repeat.
            void Along(Found[] models, float edge, float gap, int most, float start, bool parked)
            {
                if (models.Length == 0) return;
                float free = start, gone = 0;
                int n = 0;
                for (int i = 0; i + 1 < road.Count && n < most; i++)
                {
                    gone += Vector3.Distance(road[i], road[i + 1]);
                    var m = models[n % models.Length];
                    float wide = parked ? Mathf.Max(m.size[0], m.size[1]) : m.size[0], deep = parked ? Mathf.Min(m.size[0], m.size[1]) : m.size[1];
                    if (gone < free + wide / 2) continue;
                    var way = (road[i + 1] - road[i]).normalized;
                    var inner = Vector3.Cross(Vector3.up, way);
                    if (Vector3.Dot(inner, new Vector3(0, 0, -55) - road[i]) < 0) inner = -inner;
                    var p = road[i] + inner * (edge + deep / 2);
                    if (road[i].z > 40 && Mathf.Abs(p.x) < 62 + wide / 2) continue;                    // the estate and its gate stay free
                    if (Taken(p.x, p.z, Mathf.Max(wide, deep) / 2 + 2)) continue;
                    float turn = Quaternion.LookRotation(parked ? way : -inner).eulerAngles.y;
                    if (parked && m.size[0] > m.size[1]) turn += 90;
                    float low = float.MaxValue;                                                         // no corner may hang in the air
                    foreach (var x in new[] { -.5f, .5f }) foreach (var z in new[] { -.5f, .5f })
                    {
                        var corner = p + way * wide * x + inner * deep * z;
                        low = Mathf.Min(low, Height(corner.x, corner.z));
                    }
                    Put(m, new Vector3(p.x, parked ? Mathf.Max(low, 0) : low, p.z), turn);
                    free = gone + wide / 2 + gap;
                    n++;
                }
            }
            var buildings = Kind("buildings");
            var vehicles = Kind("cars", "bikes");
            Along(buildings, 13, 7, Mathf.Clamp(buildings.Length * 2, 0, 60), 10, false);
            Along(vehicles, 5.2f, 16, Mathf.Clamp(vehicles.Length * 2, 0, 50), 24, true);

            var things = Kind("props");
            for (int i = 0; i < Mathf.Min(things.Length * 2, 70); i++)
            {
                float x = (i / 2 * 7 + 13) * (i % 2 == 0 ? 1 : -1);
                if (Mathf.Abs(x) < 240) Put(things[i % things.Length], new Vector3(x, Height(x, 91), 91), 180);
            }
            var plants = Kind("plants");
            for (int i = 0; plants.Length > 0 && i < 140; i++)
            {
                float x = random.Next(-205, 205), z = random.Next(-150, 40);
                if (Mathf.Abs(x) < 80 && z > -70 || Taken(x, z, 4)) continue;
                Put(plants[i % plants.Length], new Vector3(x, Height(x, z), z), random.Next(360), plants[i % plants.Length].size[2] > 2.5f && plants[i % plants.Length].size[0] < 1.5f);
            }
            foreach (var m in Kind("people")) Debug.Log("SHERU: " + m.name + " waits for the skeleton");
            Debug.Log("SHERU: placed " + placed + " of the new models");
        }

        static Material Bought(Found m, string material)
        {
            string own = m.name + " " + material;
            if (materials.TryGetValue(own, out var found)) return found;
            int number = material.Length > 1 && int.TryParse(material.Substring(1), out var n) ? n : 0;
            if (m.materials == null || number >= m.materials.Length) return Mat("stone");
            var info = m.materials[number];
            if (info.mesh_colors) return materials[own] = Finish(own, info.metallic, info.smoothness);
            var color = new Color(info.color[0], info.color[1], info.color[2]).gamma;
            if (info.alpha < 1)
            {
                color.a = info.alpha;
                return materials[own] = SeeThrough(own, color, Mathf.Max(.85f, info.smoothness));
            }
            if (!info.pictures && !info.cutout) return materials[own] = Plain(own, "bought", color, info.metallic, info.smoothness);
            var made = New(own, "Universal Render Pipeline/Lit");
            made.SetFloat("_Metallic", info.metallic);
            made.SetFloat("_Smoothness", info.smoothness);
            made.SetColor("_BaseColor", color);
            if (info.pictures && Pictures(made, $"Assets/Art/Props/{m.name}/{material}_")) made.SetColor("_BaseColor", Color.white);
            if (info.cutout)
            {
                made.SetFloat("_AlphaClip", 1);
                made.SetFloat("_Cutoff", .45f);
                made.SetFloat("_Cull", 0);
                made.EnableKeyword("_ALPHATEST_ON");
                made.renderQueue = (int)RenderQueue.AlphaTest;
            }
            return materials[own] = made;
        }

        static void Palms(List<Vector3> road)
        {
            var places = new List<Vector3>();
            for (int i = 0; i < road.Count; i += 3)
            {
                var side = Shapes.Side(road[(i + road.Count - 1) % road.Count], road[(i + 1) % road.Count]);
                foreach (var s in new[] { -9.5f, 9.5f })
                {
                    var p = road[i] + side * s;
                    if (Mathf.Abs(p.x) < 9 && p.z > 50 || Taken(p.x, p.z, 1)) continue;               // keep the way to the gate and the shops open
                    places.Add(p);
                }
            }
            foreach (var x in new[] { -30f, 30f }) for (float z = 14; z < 56; z += 11) places.Add(new Vector3(x * 1.3f, 0, z));
            var random = new System.Random(7);
            bool ready = Load("palm") != null;
            Mesh leaves = null, trunk = ready ? null : Save(Shapes.Palm(out leaves));
            if (!ready) leaves = Save(leaves);
            foreach (var p in places)
            {
                var at = new Vector3(p.x, Height(p.x, p.z), p.z);
                float turn = random.Next(360), size = .85f + (float)random.NextDouble() * .4f;
                GameObject o;
                if (ready) o = Model("palm", at, turn);
                else
                {
                    o = new GameObject("Palm");
                    o.transform.SetParent(map);
                    o.transform.SetPositionAndRotation(at, Quaternion.Euler(0, turn, 0));
                    foreach (var (mesh, mat) in new[] { (trunk, "bark"), (leaves, "leaf") })
                    {
                        var part = new GameObject(mesh.name);
                        part.transform.SetParent(o.transform, false);
                        part.AddComponent<MeshFilter>().sharedMesh = mesh;
                        part.AddComponent<MeshRenderer>().sharedMaterial = Mat(mat);
                    }
                    var group = o.AddComponent<LODGroup>();
                    group.SetLODs(new[] { new LOD(.02f, o.GetComponentsInChildren<Renderer>()) });
                    group.RecalculateBounds();
                }
                o.transform.localScale *= size;
                var c = o.AddComponent<CapsuleCollider>();
                c.radius = .25f;
                c.height = 5;
                c.center = Vector3.up * 2.5f;
            }
        }

        // ---------------------------------------------------------------- light

        static World Sky()
        {
            var o = new GameObject("World");
            var world = o.AddComponent<World>();
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.transform.SetParent(o.transform);
            sun.transform.rotation = Quaternion.Euler(40, 126, 0);
            sun.type = LightType.Directional;
            sun.intensity = 2;
            sun.color = new Color(1, .95f, .84f);
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = .9f;
            world.sun = sun;
            world.sky = Mat("sky");
            world.sparkMaterial = Mat("spark");
            RenderSettings.sun = sun;
            RenderSettings.skybox = world.sky;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(.55f, .72f, .95f) * .56f;       // the same day light and Fill as World.cs
            RenderSettings.ambientEquatorColor = new Color(.6f, .64f, .656f) * .56f;
            RenderSettings.ambientGroundColor = new Color(.42f, .4f, .34f) * .56f;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogStartDistance = 120;
            RenderSettings.fogEndDistance = 430;
            RenderSettings.fogColor = new Color(.72f, .84f, .93f);

            var rain = new GameObject("Rain").AddComponent<ParticleSystem>();
            rain.transform.SetParent(o.transform);
            var main = rain.main;
            main.startLifetime = .8f;
            main.startSpeed = 0;
            main.startSize = .035f;
            main.maxParticles = 500;
            main.startColor = new Color(.75f, .85f, 1, .55f);
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            var velocity = rain.velocityOverLifetime;
            velocity.enabled = true;
            velocity.space = ParticleSystemSimulationSpace.World;
            velocity.y = -17;
            velocity.x = velocity.z = 0;
            var shape = rain.shape;
            shape.shapeType = ParticleSystemShapeType.Box;
            shape.scale = new Vector3(18, .5f, 18);
            var emission = rain.emission;
            emission.rateOverTime = 0;
            var r = rain.GetComponent<ParticleSystemRenderer>();
            r.renderMode = ParticleSystemRenderMode.Stretch;
            r.lengthScale = 1;
            r.velocityScale = .05f;
            r.sharedMaterial = world.sparkMaterial;
            r.shadowCastingMode = ShadowCastingMode.Off;
            world.rain = rain;
            return world;
        }

        static Light[] Lamps()
        {
            var lamps = new List<Light>();
            foreach (var p in new[] { new Vector3(0, 4.2f, 8), new Vector3(-20, 3.6f, 7), new Vector3(0, 4.5f, GateZ + 4), new Vector3(0, 3, 34) })
            {
                var l = new GameObject("Lamp").AddComponent<Light>();
                l.transform.position = p;
                l.type = LightType.Point;
                l.range = 17;
                l.intensity = 9;
                l.color = new Color(1, .74f, .42f);
                l.enabled = false;
                lamps.Add(l);
            }
            return lamps.ToArray();
        }

        /// <summary>
        /// Pictures of the surroundings that gold, marble, glass, cars and the bike reflect. They are made once here,
        /// so they cost almost nothing while playing. The first one is also used everywhere outside the other areas.
        /// </summary>
        static void Reflections()
        {
            Texture first = null;
            var town = Town.Where(t => Load(t.name + "_inside") != null).Select(t =>
            {
                // Taken in the first room, at the height of his eyes, and used in the whole building
                var areas = JsonUtility.FromJson<HouseData>(File.ReadAllText(Kit(t.name))).rooms;
                var all = areas[0].Bounds;
                foreach (var a in areas) all.Encapsulate(a.Bounds);
                var eye = areas[0].Bounds.center;
                eye.y = areas[0].min[1] + 1.8f;
                var stand = Quaternion.Euler(0, t.turn, 0);
                return ("town " + t.name, t.at + stand * eye, t.at + stand * all.center, (t.turn % 180 == 0 ? all.size : new Vector3(all.size.z, all.size.y, all.size.x)) + Vector3.one * .4f);
            });
            foreach (var (name, at, centre, size) in new[]
            {
                ("plaza", new Vector3(0, 2.6f, 22), new Vector3(0, 9, 22), new Vector3(110, 26, 52)),
                ("house", new Vector3(0, 3, -4.5f), new Vector3(0, 5, -17.5f), new Vector3(57, 9.8f, 38.6f)),
                ("coast", new Vector3(0, 2.6f, RoadZ), new Vector3(0, 12, RoadZ), new Vector3(620, 32, 44))
            }.Concat(town))
            {
                var o = new GameObject("Reflections " + name);
                o.transform.position = at;
                var probe = o.AddComponent<ReflectionProbe>();
                probe.mode = ReflectionProbeMode.Custom;
                probe.renderDynamicObjects = true;
                probe.resolution = 256;
                probe.hdr = true;
                probe.nearClipPlane = .3f;
                probe.farClipPlane = 420;
                probe.center = centre - at;
                probe.size = size;
                probe.boxProjection = name == "plaza";            // windows and gold line up with what is really in front of them
                probe.blendDistance = name == "plaza" || name == "coast" ? 4 : .4f;
                probe.importance = name == "plaza" || name == "coast" ? 1 : 2;
                string path = Made + "reflection_" + name + ".exr";
                if (!Lightmapping.BakeReflectionProbe(probe, path))
                {
                    Debug.LogWarning("SHERU: the reflection picture " + name + " needs a graphics card, so gold will look plain");
                    Object.DestroyImmediate(o);
                    continue;
                }
                AssetDatabase.ImportAsset(path);
                probe.customBakedTexture = AssetDatabase.LoadAssetAtPath<Texture>(path);
                first = first != null ? first : probe.customBakedTexture;
            }
            if (first == null) return;
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Custom;
            RenderSettings.customReflectionTexture = first;
            RenderSettings.reflectionIntensity = 1;
        }

        static Texture2D MapPicture()
        {
            var o = new GameObject("Map camera");
            var c = o.AddComponent<Camera>();
            o.transform.SetPositionAndRotation(new Vector3(MapArea.center.x, 300, MapArea.center.y), Quaternion.Euler(90, 0, 0));
            c.orthographic = true;
            c.orthographicSize = MapArea.height / 2;
            c.aspect = MapArea.width / MapArea.height;
            c.farClipPlane = 500;
            bool fog = RenderSettings.fog;
            RenderSettings.fog = false;
            int side = MapArea.width > 700 ? 2048 : 1024;
            var texture = Shoot(c, side, side);
            RenderSettings.fog = fog;
            Object.DestroyImmediate(o);
            File.WriteAllBytes(Made + "minimap.png", texture.EncodeToPNG());
            AssetDatabase.ImportAsset(Made + "minimap.png");
            return AssetDatabase.LoadAssetAtPath<Texture2D>(Made + "minimap.png");
        }

        /// <summary>The square of the world on the minimap.</summary>
        static Rect MapArea
        {
            get
            {
                if (wider == null) return new Rect(-300, -350, 600, 600);
                float side = Mathf.Max(wider.Value.width, wider.Value.height) + 40;
                return new Rect(wider.Value.center.x - side / 2, wider.Value.center.y - side / 2, side, side);
            }
        }

        public static Texture2D Shoot(Camera c, int width, int height)
        {
            var target = new RenderTexture(width, height, 24);
            c.targetTexture = target;
            c.Render();                                     // the first picture can have the wrong textures, so take it twice
            c.Render();
            var before = RenderTexture.active;
            RenderTexture.active = target;
            var t = new Texture2D(width, height, TextureFormat.RGB24, false);
            t.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            t.Apply();
            RenderTexture.active = before;
            c.targetTexture = null;
            target.Release();
            return t;
        }

        // ---------------------------------------------------------------- characters

        static Player Sheru(Vector3 at)
        {
            var o = new GameObject("Sheru") { tag = "Player", layer = 2 };        // layer 2: the camera ignores him
            o.transform.position = at;
            var body = o.AddComponent<CharacterController>();
            body.height = 1.9f;
            body.radius = .32f;
            body.skinWidth = .03f;
            body.center = Vector3.up * .98f;             // half the height plus the skin, so his shoes touch the ground
            body.stepOffset = .45f;
            body.slopeLimit = 48;
            var player = o.AddComponent<Player>();
            var model = Character("sheru", o.transform);
            player.model = model.transform;
            model.AddComponent<RiderFit>();
            model.AddComponent<DriverFit>();
            model.AddComponent<HandHold>().material = Mat("car gloss");
            player.clips = model.GetComponent<ClipPlayer>();
            return player;
        }

        internal static ClipPlayer Guard(Vector3 at, float turn)
        {
            if (Load("gorilla_bodyguard") == null) return null;
            var o = new GameObject("Bodyguard");
            o.transform.SetPositionAndRotation(at, Quaternion.Euler(0, turn, 0));
            var c = o.AddComponent<CapsuleCollider>();
            c.height = 1.8f;
            c.radius = .4f;
            c.center = Vector3.up * .9f;
            var model = Character("gorilla_bodyguard", o.transform);
            var talker = o.AddComponent<Talker>();
            talker.who = at.z > 40 ? "guard_gate" : "guard_door";
            talker.face = model.GetComponent<Face>();
            return talker.clips = model.GetComponent<ClipPlayer>();
        }

        /// <summary>Sheru's wife, to talk to. She waits for her own clips (G48), because she must never move like Sheru.</summary>
        static void Sherini(Vector3 at, float turn)
        {
            if (Load("sherini") == null || OwnClips("sherini") == ClipFolder)
            {
                Debug.Log("SHERU: Sherini is not placed yet, she has no clips of her own.");
                return;
            }
            var o = new GameObject("Sherini");
            o.transform.SetPositionAndRotation(at, Quaternion.Euler(0, turn, 0));
            var c = o.AddComponent<CapsuleCollider>();
            c.height = 1.8f;
            c.radius = .35f;
            c.center = Vector3.up * .9f;
            var model = Character("sherini", o.transform);
            var talker = o.AddComponent<Talker>();
            talker.who = "sherini";
            talker.title = "Sherini";
            talker.face = model.GetComponent<Face>();
            talker.clips = model.GetComponent<ClipPlayer>();
        }

        /// <summary>The bodyguard as an opponent. Rivals get their own bodies when their models are ready.</summary>
        static GameObject FighterPrefab()
        {
            if (Load("gorilla_bodyguard") == null) return null;
            var o = new GameObject("fighter") { layer = 2 };
            var c = o.AddComponent<CharacterController>();
            c.height = 1.8f;
            c.radius = .38f;
            c.center = Vector3.up * .92f;
            var f = o.AddComponent<Fighter>();
            var model = Character("gorilla_bodyguard", o.transform);
            f.model = model.transform;
            f.clips = model.GetComponent<ClipPlayer>();
            return Prefab(o);
        }

        internal static GameObject Character(string name, Transform parent)
        {
            var asset = Load(name);
            GameObject o;
            if (asset != null) o = (GameObject)PrefabUtility.InstantiatePrefab(asset, parent);
            else
            {
                o = GameObject.CreatePrimitive(PrimitiveType.Capsule);
                Object.DestroyImmediate(o.GetComponent<Collider>());
                o.transform.SetParent(parent, false);
            }
            o.transform.localPosition = asset != null ? Vector3.zero : Vector3.up;
            Dress(o, name);
            if (o.GetComponent<Animator>() == null) o.AddComponent<Animator>();
            var clips = o.AddComponent<ClipPlayer>();
            clips.clips = Clips(name);
            clips.speeds = Speeds(name);
            o.AddComponent<Face>();
            return o;
        }

        const string ClipFolder = "Assets/Art/Animations";

        /// <summary>
        /// Characters who move in their own way have a folder with their own clips, and get only those.
        /// Everyone else moves like Sheru, whose clips are in the top folder.
        /// </summary>
        static string OwnClips(string character)
        {
            var folder = $"{ClipFolder}/{ArtImport.ClipsOf(character)}";
            return AssetDatabase.IsValidFolder(folder) && ClipsIn(folder).Length > 0 ? folder : ClipFolder;
        }

        static AnimationClip[] Clips(string character) => ClipsIn(OwnClips(character));

        static ClipSpeeds Speeds(string character)
        {
            var table = OwnClips(character).Replace("Assets/Art", "../Art") + "/clips.csv";
            var speeds = new ClipSpeeds();
            if (File.Exists(table)) speeds.Read(File.ReadAllText(table));
            else Debug.LogWarning($"SHERU: {table} is missing, so the feet of {character} may slide.");
            return speeds;
        }

        static AnimationClip[] ClipsIn(string folder)
        {
            if (!AssetDatabase.IsValidFolder(folder)) return new AnimationClip[0];
            return AssetDatabase.FindAssets("t:AnimationClip", new[] { folder }).Select(AssetDatabase.GUIDToAssetPath).Distinct()
                .Where(path => path.LastIndexOf('/') == folder.Length)          // not the folders inside it
                .SelectMany(AssetDatabase.LoadAllAssetsAtPath).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__preview")).ToArray();
        }

        static bool HasClip(string name) => Clips("sheru").Any(c => ClipPlayer.ShortName(c.name) == name);

        static FollowCamera CameraRig()
        {
            var o = new GameObject("Main Camera") { tag = "MainCamera" };
            o.AddComponent<Camera>();
            o.AddComponent<AudioListener>();
            var f = o.AddComponent<FollowCamera>();
            f.walls = ~(1 << 2);
            o.transform.position = new Vector3(0, 3, 32);
            return f;
        }

        // ---------------------------------------------------------------- vehicles

        /// <summary>
        /// The bikes the owner brought, made light with Tools/light_bikes. The files of all but bike_zx10r are only on the owner's PC,
        /// for test versions. A bike without its folder in Assets/Art is left out.
        /// </summary>
        static readonly (string name, string title, string cheat, float top, float power)[] MoreBikes =
        {
            ("bike_zx10r", "Panna", "041", 60, 16),
            ("bike_h2", "Raftaar", "042", 68, 18),
            ("bike_cbr", "Kaajal", "043", 54, 14.5f)
        };

        internal static IEnumerable<string> OwnersBikes => MoreBikes.Select(b => b.name).Prepend("bike_super");

        static Game.ExtraBike[] BringBikes()
        {
            var ready = MoreBikes.Where(b => Load(b.name) != null).ToArray();
            for (int i = 0; i < ready.Length; i++) Debug.Log("SHERU: the bike " + ready[i].title + " is there");
            return ready.Select(b => new Game.ExtraBike { prefab = BikePrefab(b.name), name = b.title, picture = b.name, cheat = b.cheat, credit = Credit(b.name) }).ToArray();
        }

        /// <summary>The line the licence asks for, or all of its text if it has no such line.</summary>
        static string Credit(string name)
        {
            string file = "Assets/Art/" + name + "/license.txt", mark = "Credit line for the Credits page:";
            if (!File.Exists(file)) return "";
            var text = File.ReadAllText(file);
            int at = text.IndexOf(mark, System.StringComparison.Ordinal);
            return (at < 0 ? text : text.Substring(at + mark.Length)).Trim();
        }

#pragma warning disable 0649
        /// <summary>bike_NAME.json: metres from the middle of the bike on the ground, x right, y up, z forward.</summary>
        [System.Serializable]
        class BikeData
        {
            public float[] seat, grip, peg, steer_low, steer_high;
        }
#pragma warning restore 0649

        /// <summary>His places on a bike, from the points of the bike itself. The same steps are in Tools/superbike_clips.py.</summary>
        static void Seating(Bike bike, string file)
        {
            var d = JsonUtility.FromJson<BikeData>(File.ReadAllText(file));
            Vector3 Point(float[] a) => new Vector3(Mathf.Abs(a[0]), a[1], a[2]);
            if (d.seat?.Length == 3) bike.rider.hips = new Vector3(0, d.seat[1], d.seat[2]);
            if (d.grip?.Length == 3) bike.rider.wrist = Point(d.grip) + new Vector3(.015f, .062f, -.062f);          // the palm lies on the grip
            if (d.peg?.Length == 3)
            {
                bike.rider.ankle = Point(d.peg) + new Vector3(0, .1f, -.06f);                                       // the ball of the foot stands on it
                bike.rider.ankleDown = new Vector3(bike.rider.ankle.x + .095f, .135f, bike.rider.hips.z + .12f);
            }
            if (d.steer_low?.Length == 3 && d.steer_high?.Length == 3) bike.forkAxis = (V(d.steer_high) - V(d.steer_low)).normalized;
        }

        /// <summary>The bike's own paint. The medium and far versions have their own small pictures, if they are there.</summary>
        static Material BikeMaterial(string bike, string material)
        {
            string low = material.ToLowerInvariant(), start = "Assets/Art/" + bike + "/" + bike + "_";
            string far = low.EndsWith("_medium") ? "medium_" : low.EndsWith("_far") ? "far_" : "";
            if (!File.Exists(start + far + "basecolor.png")) far = "";
            string own = bike + " " + (low.Contains("glass") ? "glass" : far + "paint");
            if (materials.TryGetValue(own, out var found)) return found;
            if (own.EndsWith("glass")) return materials[own] = SeeThrough(own, new Color(.55f, .66f, .74f, .35f), .95f);
            var made = New(own, "Universal Render Pipeline/Lit");
            made.SetColor("_BaseColor", Pictures(made, start + far) ? Color.white : new Color(.05f, .05f, .06f));
            var glow = AssetDatabase.LoadAssetAtPath<Texture2D>(start + far + "emission.png");
            if (glow != null)
            {
                made.SetTexture("_EmissionMap", glow);
                made.SetColor("_EmissionColor", Color.white * 1.6f);
                made.EnableKeyword("_EMISSION");
                made.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            }
            return materials[own] = made;
        }

        static GameObject BikePrefab(string name)
        {
            var more = MoreBikes.FirstOrDefault(b => b.name == name);
            bool owners = name != "bike_sport";
            var o = new GameObject(name) { layer = 2 };
            var bike = o.AddComponent<Bike>();
            bike.ground = ~(1 << 2);
            var visible = new GameObject("Visible").transform;
            visible.SetParent(o.transform, false);
            bike.visible = visible;
            bike.wheelRadius = .32f;
            bike.cameraDistance = 4.6f;
            bike.topSpeed = more.top > 0 ? more.top : owners ? 64 : 50;
            bike.power = more.top > 0 ? more.power : owners ? 17 : 13;
            string places = "Assets/Art/" + name + "/" + name + ".json";
            if (owners && File.Exists(places)) Seating(bike, places);
            bike.rideClips = new[] { "bike_ride" };
            if (HasClip("superbike_ride")) bike.riding = "superbike";       // made by Tools/superbike_clips.py
            var asset = Load(name);
            if (asset != null) Fit((GameObject)PrefabUtility.InstantiatePrefab(asset, visible), name, bike, owners ? m => BikeMaterial(name, m) : null);
            else
            {
                Part(visible, "body", new Shapes().Box(new Vector3(0, .62f, .1f), new Vector3(.3f, .4f, 1.05f)).Box(new Vector3(0, .86f, -.45f), new Vector3(.24f, .1f, .7f))
                    .Box(new Vector3(0, .9f, .62f), new Vector3(.34f, .34f, .3f)), "silver");
                Part(visible, "bars", new Shapes().Box(new Vector3(0, 1.02f, .52f), new Vector3(.7f, .04f, .05f)).Box(new Vector3(0, .6f, .68f), new Vector3(.18f, .7f, .06f)), "black");
                bike.frontWheels = new[] { Wheel(visible, new Vector3(0, .32f, .72f), .32f, .13f) };
                bike.rearWheels = new[] { Wheel(visible, new Vector3(0, .32f, -.68f), .32f, .19f) };
            }
            bike.seat = Seat(visible, HasClip("bike_ride") ? new Vector3(0, .02f, -.19f) : new Vector3(0, -.12f, -.28f));   // puts his hands on the bars
            var c = o.AddComponent<CapsuleCollider>();
            c.direction = 2;
            c.radius = .3f;
            c.height = 1.9f;
            c.center = Vector3.up * .32f;                 // its lowest point is where the tyres touch the road
            c.sharedMaterial = Slippery();
            return Prefab(o);
        }

        internal static GameObject CarPrefab(string name)
        {
            var o = new GameObject(name) { layer = 2 };
            var car = o.AddComponent<Car>();
            car.ground = ~(1 << 2);
            car.hidesDriver = true;                       // dark windows, so his body can stay switched off
            car.wheelRadius = .35f;
            car.cameraDistance = 6.4f;
            car.cameraHeight = 1.5f;
            car.exitDistance = 1.7f;
            car.topSpeed = 58;
            car.power = 14;
            car.rideClips = new[] { "car_drive" };
            var extra = Extras.FirstOrDefault(e => e.name == name);
            if (extra != null) Setup(car, extra);
            var asset = Load(name);
            if (asset != null) Fit((GameObject)PrefabUtility.InstantiatePrefab(asset, o.transform), name, car);
            else
            {
                Part(o.transform, "body", new Shapes().Box(new Vector3(0, .55f, 0), new Vector3(1.86f, .42f, 4.3f)).Box(new Vector3(0, .78f, -1.98f), new Vector3(1.7f, .06f, .34f)), "gold");
                Part(o.transform, "roof", new Shapes().Box(new Vector3(0, .93f, -.25f), new Vector3(1.42f, .38f, 1.8f)), "glass");
                car.frontWheels = new[] { Wheel(o.transform, new Vector3(-.82f, .35f, 1.35f), .35f, .24f), Wheel(o.transform, new Vector3(.82f, .35f, 1.35f), .35f, .24f) };
                car.rearWheels = new[] { Wheel(o.transform, new Vector3(-.82f, .35f, -1.35f), .35f, .27f), Wheel(o.transform, new Vector3(.82f, .35f, -1.35f), .35f, .27f) };
            }
            car.seat = Seat(o.transform, HasClip("car_drive") ? new Vector3(.41f, 0, -.06f) : new Vector3(.36f, -.25f, -.1f));    // right side, as in India
            if (extra != null) Furnish(o, car, extra);
            else if (name == "car_roadster")
            {
                // See-through windows and a low roof, so he is smaller here. Tools/driver_fit.py shows these numbers in a picture.
                car.hidesDriver = false;
                car.seat.localPosition = new Vector3(.375f, -.05f, .05f);
                car.seat.localScale = Vector3.one * .8f;
                car.cabin.hips = new Vector3(.375f, .265f, .19f);
                car.cabin.ankle = new Vector3(.13f, .235f, .77f);
                car.cabin.wheelAxis = new Vector3(0, .265f, -.964f);
                car.cabin.wheelRadius = .16f;
                car.cabin.recline = 14;
                CarDoor(car, new Vector3(1, -.12f, 0), new Vector3(.002f, 0, -1.065f));
                Bumper(o, new Vector3(0, .55f, .1f), new Vector3(1.98f, .46f, 4.6f));        // body
                Bumper(o, new Vector3(0, .94f, -.2f), new Vector3(1.3f, .32f, 1.7f));        // roof
            }
            else if (name == "car_black_blue")
            {
                // The lowest roof and the highest floor of the three
                car.hidesDriver = false;
                car.seat.localPosition = new Vector3(.345f, .04f, .07f);
                car.seat.localScale = Vector3.one * .74f;
                car.cabin.hips = new Vector3(.345f, .37f, .17f);
                car.cabin.ankle = new Vector3(.12f, .33f, .64f);
                car.cabin.wheelAxis = new Vector3(0, .246f, -.969f);
                car.cabin.wheelRadius = .15f;
                car.cabin.recline = 12;
                CarDoor(car, new Vector3(.9f, -.4f, 0), new Vector3(-.11f, .02f, -1.048f));
                Bumper(o, new Vector3(0, .57f, .13f), new Vector3(1.9f, .46f, 4.6f));        // body
                Bumper(o, new Vector3(0, .97f, -.12f), new Vector3(1.3f, .34f, 1.7f));       // roof
            }
            else if (name == "car_white_gold")
            {
                // See-through windows, so he is visible. A little smaller and lower, or his mane goes through the roof.
                car.hidesDriver = false;
                car.seat.localPosition = new Vector3(.36f, -.08f, .17f);
                car.seat.localScale = Vector3.one * .85f;
                CarDoor(car, new Vector3(.83f, -.55f, 0), new Vector3(-.006f, -.027f, -.975f));
                Bumper(o, new Vector3(0, .57f, .14f), new Vector3(1.84f, .44f, 4.4f));       // body
                Bumper(o, new Vector3(0, .95f, -.12f), new Vector3(1.3f, .36f, 1.7f));       // roof
            }
            else Bumper(o, new Vector3(0, .72f, 0), new Vector3(1.8f, .74f, 4.2f));
            return Prefab(o);
        }

        /// <summary>The driver's door swings around its front end, outwards or also up. The handle is counted from the hinge.</summary>
        static void CarDoor(Car car, Vector3 axis, Vector3 handle, float angle = 0)
        {
            if (car.door == null) return;
            car.doorAxis = axis.normalized;
            car.doorRises = Mathf.Abs(car.doorAxis.y) < .7f;
            car.doorAngle = angle > 0 ? angle : car.doorRises ? 70 : 60;       // one that goes up needs more, or he hits it with his head
            car.doorHandle = handle;
        }

        static void Bumper(GameObject o, Vector3 centre, Vector3 size)
        {
            var c = o.AddComponent<BoxCollider>();
            c.center = centre;
            c.size = size;
            c.sharedMaterial = Slippery();
        }

        /// <summary>Finds the wheels, handlebar and size of a finished model by name and place.</summary>
        static void Fit(GameObject model, string name, Vehicle v, System.Func<string, Material> own = null)
        {
            PrefabUtility.UnpackPrefabInstance(model, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            Dress(model, name, own);
            var wheels = model.GetComponentsInChildren<MeshFilter>().Where(f => f.name.ToLowerInvariant().Contains("wheel") && !f.name.ToLowerInvariant().Contains("steer"))
                .Where(f => !f.name.Contains("_LOD1") && !f.name.Contains("_LOD2")).ToArray();
            var pivots = new List<Transform>();
            var home = v is Bike b ? b.visible : v.transform;
            foreach (var w in wheels)
            {
                pivots.Add(Pivot(model, w, w.GetComponent<Renderer>().bounds.center, home));
                v.wheelRadius = w.GetComponent<Renderer>().bounds.extents.y;
            }
            v.frontWheels = pivots.Where(p => p.localPosition.z > 0).OrderBy(p => p.localPosition.x).ToArray();
            v.rearWheels = pivots.Where(p => p.localPosition.z <= 0).OrderBy(p => p.localPosition.x).ToArray();
            if (v is Bike bike)
            {
                if (bike.frontWheels.Length > 0 && bike.rearWheels.Length > 0) bike.wheelBase = bike.frontWheels[0].localPosition.z - bike.rearWheels[0].localPosition.z;
                var fork = model.GetComponentsInChildren<MeshFilter>().FirstOrDefault(f => f.name.ToLowerInvariant().Contains("fork") && !f.name.Contains("_LOD1") && !f.name.Contains("_LOD2"));
                if (fork == null) return;
                bike.fork = Pivot(model, fork, fork.transform.position, home);
                foreach (var w in bike.frontWheels) w.SetParent(bike.fork, true);
            }
            if (!(v is Car car)) return;
            var steering = model.GetComponentsInChildren<MeshFilter>().FirstOrDefault(f => f.name.ToLowerInvariant().Contains("steer") && !f.name.Contains("_LOD1") && !f.name.Contains("_LOD2"));
            if (steering != null)
            {
                car.steeringWheel = Pivot(model, steering, steering.transform.position, home);
                car.cabin.wheel = car.steeringWheel.localPosition;
            }
            // The driver sits on the right. The part's origin is on the hinge, and its handle is near the back edge.
            var door = model.GetComponentsInChildren<MeshFilter>().FirstOrDefault(f => f.name.ToLowerInvariant().StartsWith("door_right") && !f.name.Contains("_LOD1") && !f.name.Contains("_LOD2"));
            if (door != null)
            {
                car.door = Pivot(model, door, door.transform.position, home);
                var size = door.GetComponent<Renderer>().bounds;
                car.doorHandle = car.door.InverseTransformPoint(new Vector3(size.max.x, Mathf.Lerp(size.min.y, size.max.y, .55f), size.min.z + .16f));
                DoorWay(car);
            }
            if (car.frontWheels.Length == 2 && car.rearWheels.Length == 2)
            {
                float frontRadius = car.frontWheels.Max(w => WheelRadius(w));
                float rearRadius = car.rearWheels.Max(w => WheelRadius(w));
                car.frontRadius = frontRadius;
                car.rearRadius = rearRadius;
                car.wheelRadius = Mathf.Min(frontRadius, rearRadius);
                if (name == "car_white_gold") car.steeringLimit = 24;
                // The front wheels are seen to turn only this far, so a narrow arch keeps its shape.
                float shown = Mathf.Min(car.steeringShown, car.steeringLimit);
                // Most kits have closed liners, so the arches are opened where they are too tight.
                if (WheelRoom(car, car.frontWheels, frontRadius, shown) < .01f)
                    OpenArches(car, name, car.frontWheels, frontRadius, shown);
                if (WheelRoom(car, car.rearWheels, rearRadius, 0f) < .01f)
                    OpenArches(car, name, car.rearWheels, rearRadius, 0f);
                car.roomFront = WheelRoom(car, car.frontWheels, frontRadius, shown);
                car.roomRear = WheelRoom(car, car.rearWheels, rearRadius, 0f);
                Debug.Log($"G141 {name} radii {frontRadius:F3}/{rearRadius:F3}, room {car.roomFront:F3}/{car.roomRear:F3}");
                if (car.roomFront < .01f || car.roomRear < .01f)
                    throw new System.InvalidOperationException($"{name}: insufficient measured tyre clearance (front {car.roomFront:F3}m, rear {car.roomRear:F3}m)");
            }
        }

        static float WheelRadius(Transform pivot)
        {
            var renderer = pivot.GetComponentInChildren<Renderer>();
            if (renderer == null) throw new System.InvalidOperationException($"Wheel {pivot.name} has no renderer");
            return Mathf.Max(renderer.bounds.extents.x, renderer.bounds.extents.y, renderer.bounds.extents.z);
        }

        // Clip in steered wheel space. The two side planes restrict the test
        // to the tread width. Only the part above the axle limits compression.
        internal static int Clip(Vector3[] input, int count, Vector3[] output, int axis, float sign, float limit)
        {
            int n = 0;
            for (int k = 0; k < count; k++)
            {
                Vector3 a = input[(k + count - 1) % count], b = input[k];
                float da = sign * a[axis] - limit, db = sign * b[axis] - limit;
                if ((da <= 0) != (db <= 0)) output[n++] = Vector3.Lerp(a, b, da / (da - db));
                if (db <= 0) output[n++] = b;
            }
            return n;
        }

        // The raised disc sweeps a vertical capsule. Clip each triangle to
        // the tyre slab first, then test projected edges against its top arc.
        internal static float Distance(Vector3[] poly, int n, float rise, out Vector3 closest)
        {
            float best = float.PositiveInfinity;
            closest = default;
            bool positive = false, negative = false;
            for (int k = 0; k < n; k++)
            {
                var a = poly[k];
                var b = poly[(k + 1) % n];
                a.y -= rise;
                b.y -= rise;
                float cross = a.y*b.z - a.z*b.y;
                positive |= cross > 0;
                negative |= cross < 0;
                var d = b - a;
                float t = Mathf.Clamp01(-(a.y*d.y + a.z*d.z) / Mathf.Max(1e-12f, d.y*d.y + d.z*d.z));
                var p = a + d*t;
                float sq = p.y*p.y + p.z*p.z;
                if (sq < best) { best = sq; closest = p; }
            }
            if (n >= 3 && positive != negative) return 0; // centre inside the projected polygon
            return Mathf.Sqrt(best);
        }

        // Cut only the intersecting portion of the lining from generated
        // meshes. Long triangles in the distant LODs can bridge the arch even
        // when every corner is outside it. Preserve positions and interpolate
        // attributes at the new cut edges instead of pulling entire panels.
        static void OpenArches(Car car, string name, Transform[] wheels, float radius, float steer)
        {
            foreach (var wheel in wheels)
            {
                var centre = wheel.localPosition;
                float width = wheel.GetComponentsInChildren<Renderer>(true).Max(r => r.bounds.extents.x);
                var planes = new List<Plane>();
                // Leave the bottom of the well open for spring droop. Allow
                // 22 mm for compression and 15 mm around the tyre for air,
                // 1-degree steering samples and the 5 mm measurement grid.
                // Outer tangent planes of the swept upright cylinder. Use
                // support in the plane normal for every permitted yaw.
                void Tangent(Vector3 n)
                {
                    float limit = 0;
                    for (float yaw = -steer; yaw <= steer; yaw++)
                    {
                        float x = Mathf.Abs(Vector3.Dot(n, Quaternion.Euler(0, yaw, 0)*Vector3.right));
                        limit = Mathf.Max(limit, (width+.015f)*x + (radius+.015f)*Mathf.Sqrt(Mathf.Max(0, 1-x*x)));
                    }
                    planes.Add(new Plane(n, -limit - .022f*n.y));
                }
                for (int i = 0; i <= 18; i++)
                {
                    float angle = i * Mathf.PI / 18;
                    Tangent(new Vector3(0, Mathf.Sin(angle), Mathf.Cos(angle)));
                    if (i % 2 == 0)
                    {
                        Tangent(new Vector3(Mathf.Cos(angle), Mathf.Sin(angle), 0));
                        if (i != 0 && i != 18)
                            foreach (int side in new[] { -1, 1 })
                                Tangent(new Vector3(Mathf.Cos(angle), 0, side*Mathf.Sin(angle)));
                    }
                }
                foreach (var filter in Panels(car))
                {
                    var mesh = filter.sharedMesh;
                    var matrix = car.transform.worldToLocalMatrix * filter.transform.localToWorldMatrix;
                    var vertices = mesh.vertices.ToList();
                    var offsets = vertices.Select(v => matrix.MultiplyPoint3x4(v) - centre).ToList();
                    var colours = mesh.colors.ToList();
                    var normals = mesh.normals.ToList();
                    var uv = mesh.uv.ToList();
                    var tangents = mesh.tangents.ToList();
                    var indices = new List<int>[mesh.subMeshCount];
                    bool changed = false;
                    int Split(int i, int j, float t)
                    {
                        int id = vertices.Count;
                        vertices.Add(Vector3.Lerp(vertices[i], vertices[j], t));
                        offsets.Add(Vector3.Lerp(offsets[i], offsets[j], t));
                        if (normals.Count > 0) normals.Add(Vector3.Lerp(normals[i], normals[j], t).normalized);
                        if (colours.Count > 0) colours.Add(Color.Lerp(colours[i], colours[j], t));
                        if (uv.Count > 0) uv.Add(Vector2.Lerp(uv[i], uv[j], t));
                        if (tangents.Count > 0) tangents.Add(Vector4.Lerp(tangents[i], tangents[j], t));
                        return id;
                    }
                    var inside = new List<int>();
                    var keep = new List<int>();
                    var next = new List<int>();
                    var left = new List<Plane>();
                    for (int sub = 0; sub < indices.Length; sub++)
                    {
                        var src = mesh.GetTriangles(sub);
                        var dst = indices[sub] = new List<int>();
                        for (int j = 0; j < src.Length; j += 3)
                        {
                            int u = src[j], v = src[j+1], w = src[j+2];
                            bool outside = false;
                            foreach (var plane in planes)
                                if (plane.GetSide(offsets[u]) && plane.GetSide(offsets[v]) && plane.GetSide(offsets[w]))
                                { outside = true; break; }
                            if (outside) { dst.Add(u); dst.Add(v); dst.Add(w); continue; }
                            inside.Clear();
                            inside.Add(u); inside.Add(v); inside.Add(w);
                            changed = true;
                            left.Clear();
                            left.AddRange(planes);
                            while (inside.Count >= 3)
                            {
                                // The cut that keeps the largest piece comes first. That leaves far fewer small triangles.
                                int best = -1;
                                float most = 0;
                                for (int k = 0; k < left.Count; k++)
                                {
                                    float kept = Outside(inside, offsets, left[k]);
                                    if (kept > most) (best, most) = (k, kept);
                                }
                                if (best < 0) break;
                                var plane = left[best];
                                left.RemoveAt(best);
                                next.Clear();
                                keep.Clear();
                                int prev = inside[inside.Count-1];
                                float a = plane.GetDistanceToPoint(offsets[prev]);
                                foreach (int k in inside)
                                {
                                    float b = plane.GetDistanceToPoint(offsets[k]);
                                    if ((a > 0) != (b > 0))
                                    {
                                        int edge = Split(prev, k, a/(a-b));
                                        next.Add(edge);
                                        keep.Add(edge);
                                    }
                                    (b > 0 ? keep : next).Add(k);
                                    prev = k;
                                    a = b;
                                }
                                for (int k = 2; most > 1e-5f && k < keep.Count; k++)          // crumbs under 3 x 3 mm are dropped
                                {
                                    dst.Add(keep[0]); dst.Add(keep[k-1]); dst.Add(keep[k]);
                                }
                                (inside, next) = (next, inside);
                            }
                        }
                    }
                    if (!changed) continue;
                    var adjusted = new Mesh { name = name + "_arch_" + filter.name };
                    if (vertices.Count > 65535) adjusted.indexFormat = IndexFormat.UInt32;
                    adjusted.SetVertices(vertices);
                    if (normals.Count > 0) adjusted.SetNormals(normals);
                    if (colours.Count > 0) adjusted.SetColors(colours);
                    if (uv.Count > 0) adjusted.SetUVs(0, uv);
                    if (tangents.Count > 0) adjusted.SetTangents(tangents);
                    adjusted.subMeshCount = indices.Length;
                    for (int j = 0; j < indices.Length; j++) adjusted.SetTriangles(indices[j], j);
                    filter.sharedMesh = Save(adjusted);
                }
            }
        }

        /// <summary>How much of a flat polygon lies outside a plane, in square metres.</summary>
        static float Outside(List<int> polygon, List<Vector3> points, Plane plane)
        {
            Vector3 sum = default, first = default, last = default;
            int n = 0;
            void Add(Vector3 p)
            {
                if (n == 0) first = p;
                else if (n > 1) sum += Vector3.Cross(last - first, p - first);
                last = p;
                n++;
            }
            var from = points[polygon[polygon.Count - 1]];
            float a = plane.GetDistanceToPoint(from);
            foreach (int k in polygon)
            {
                var to = points[k];
                float b = plane.GetDistanceToPoint(to);
                if ((a > 0) != (b > 0)) Add(Vector3.Lerp(from, to, a / (a - b)));
                if (b > 0) Add(to);
                from = to;
                a = b;
            }
            return sum.magnitude * .5f;
        }

        internal static IEnumerable<MeshFilter> Panels(Car car) =>
            car.GetComponentsInChildren<MeshFilter>(true).Where(f => f.sharedMesh != null &&
                !f.name.ToLowerInvariant().Contains("wheel") && !f.name.ToLowerInvariant().Contains("steer"));

        static float WheelRoom(Car car, Transform[] wheels, float radius, float steerDegrees)
        {
            // Work in car metres even when the FBX has a rotated or scaled root.
            var a = new Vector3[8];
            var b = new Vector3[8];
            int clearSteps = 70;
            bool found = false;
            foreach (var wheel in wheels)
            {
                var centre = wheel.localPosition;
                // 10 mm air plus 4 mm between sampled steering angles.
                float half = wheel.GetComponentsInChildren<Renderer>(true).Max(r => r.bounds.extents.x);
                foreach (var filter in Panels(car))
                {
                    var mesh = filter.sharedMesh;
                    var matrix = car.transform.worldToLocalMatrix * filter.transform.localToWorldMatrix;
                    var points = mesh.vertices.Select(v => matrix.MultiplyPoint3x4(v) - centre).ToArray();
                    var indices = mesh.triangles;
                    float span = radius + half + .03f;
                    for (int j = 0; j < indices.Length; j += 3)
                    {
                        var p = points[indices[j]];
                        var q = points[indices[j+1]];
                        var r = points[indices[j+2]];
                        var lo = Vector3.Min(p, Vector3.Min(q, r));
                        var hi = Vector3.Max(p, Vector3.Max(q, r));
                        if (hi.y < 0 || lo.y > radius + .36f || lo.x > span || hi.x < -span ||
                            lo.z > span || hi.z < -span) continue;
                        for (float angle = -steerDegrees; angle <= steerDegrees; angle += 1)
                        {
                            var turn = Quaternion.Euler(0, -angle, 0);
                            a[0] = turn*p; a[1] = turn*q; a[2] = turn*r;
                            int n = Clip(a, 3, b, 0, 1, half + .014f);
                            n = Clip(b, n, a, 0, -1, half + .014f);
                            n = Clip(a, n, b, 1, -1, 0);
                            if (n == 0) continue;
                            found = true;
                            // Check every 5 mm up to the first hit, including
                            // contacts in the interior of long triangle edges.
                            for (int step = 0; step <= clearSteps; step++)
                            {
                                if (Distance(b, n, step*.005f, out _) > radius + .014f) continue;
                                if (step == 0) return 0;
                                clearSteps = step-1;
                                break;
                            }
                        }
                    }
                }
            }
            if (!found) throw new System.InvalidOperationException("No body mesh found above tyre");
            return clearSteps * .005f;
        }

        /// <summary>Gives a moving part one turning point that also carries its medium and far versions.</summary>
        static Transform Pivot(GameObject model, MeshFilter part, Vector3 at, Transform home)
        {
            var pivot = new GameObject(Key(part.name) + "_pivot").transform;
            pivot.SetParent(home, false);
            pivot.position = at;
            foreach (var f in model.GetComponentsInChildren<MeshFilter>().Where(f => Key(f.name) == Key(part.name)).ToArray()) f.transform.SetParent(pivot, true);
            return pivot;
        }

        static Transform Seat(Transform parent, Vector3 at)
        {
            var s = new GameObject("Seat").transform;
            s.SetParent(parent, false);
            s.localPosition = at;
            return s;
        }

        static GameObject Part(Transform parent, string name, Shapes shape, string material)
        {
            var o = new GameObject(name) { layer = 2 };
            o.transform.SetParent(parent, false);
            o.AddComponent<MeshFilter>().sharedMesh = Save(shape.Make(parent.root.name + "_" + name));
            o.AddComponent<MeshRenderer>().sharedMaterial = Mat(material);
            return o;
        }

        static Transform Wheel(Transform parent, Vector3 at, float radius, float width)
        {
            var side = Vector3.right * width / 2;
            string size = Mathf.RoundToInt(radius * 100) + "_" + Mathf.RoundToInt(width * 100);
            var o = Part(parent, "wheel_" + size, new Shapes().Tube(-side, side, radius, radius, 18), "tyre");
            Part(o.transform, "rim_" + size, new Shapes().Tube(-side * 1.04f, side * 1.04f, radius * .62f, radius * .62f, 5), "silver");
            o.transform.localPosition = at;
            return o.transform;
        }

        static GameObject Prefab(GameObject o)
        {
            var prefab = PrefabUtility.SaveAsPrefabAsset(o, PrefabPath(o.name));
            Object.DestroyImmediate(o);
            return prefab;
        }

        static void Place(GameObject prefab, Vector3 at, float turn)
        {
            var o = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
            o.transform.SetPositionAndRotation(at, Quaternion.Euler(0, turn, 0));
        }

        // ---------------------------------------------------------------- materials

        static Material Skin(string name)
        {
            if (materials.TryGetValue(name, out var m)) return m;
            m = Tiled(name, "skin", $"Assets/Art/{name}/{name}_");
            if (m == null)
            {
                m = New(name, "Universal Render Pipeline/Lit");
                Pictures(m, $"Assets/Art/{name}/{name}_");
            }
            if (name == "sheru") SheruIvory(m);
            return materials[name] = m;
        }

        internal static void SheruIvory(Material m)
        {
            if (!m || !m.HasProperty("_Ivory")) return;
            m.SetFloat("_Ivory", 1f);
            m.SetFloat("_Fuzz", .22f);
        }

        /// <summary>
        /// How each surface should feel. The pictures are measured when the map is built and stretched to these numbers, never
        /// more than three times, so a picture that is nearly the same everywhere still gets rough and smooth places. Better
        /// pictures need less stretching, and nothing has to be changed here for them.
        /// shine: average smoothness. spread: how far it varies. bump: average slope. The rest is explained in Finish.shader.
        /// </summary>
        struct Feel
        {
            public float shine, spread, bump, size, wear, grime, grain, fuzz, coat, outdoor;
            public Feel(float shine, float spread, float bump, float size, float wear, float grime, float grain, float fuzz = 0, float coat = 0, float outdoor = 0)
            {
                this.shine = shine; this.spread = spread; this.bump = bump; this.size = size; this.wear = wear;
                this.grime = grime; this.grain = grain; this.fuzz = fuzz; this.coat = coat; this.outdoor = outdoor;
            }
        }

        static Feel FeelOf(string name)
        {
            if (name.StartsWith("gold_lion")) name = "gold";
            switch (name)
            {
                case "stone": return new Feel(.34f, .12f, .1f, 2.2f, .24f, .24f, .06f, outdoor: 1);
                case "trim": case "cream limestone": return new Feel(.4f, .12f, .1f, 1.6f, .22f, .2f, .06f, outdoor: 1);
                case "paving": return new Feel(.56f, .12f, .07f, 1.8f, .36f, .24f, .03f, outdoor: 1);
                case "road": return new Feel(.22f, .07f, .16f, 3, .16f, .24f, .07f, outdoor: 1);
                case "sand": return new Feel(.12f, .05f, .1f, 3, .08f, .14f, .08f, outdoor: 1);
                case "grass": return new Feel(.12f, .05f, .16f, 4, .06f, .3f, .08f);
                case "hedge": return new Feel(.16f, .06f, .16f, 1.6f, .1f, .3f, .1f);
                case "leaf": case "palm fronds": return new Feel(.42f, .08f, .06f, 1.1f, .14f, .2f, .04f);
                case "bark": case "ringed bark": return new Feel(.15f, .06f, .1f, .8f, .08f, .25f, .1f);
                case "marble": case "floor": return new Feel(.9f, .03f, 0, 1.4f, .12f, 0, .008f);
                case "parquet": case "wood": return new Feel(.58f, .07f, .04f, 1.1f, .18f, .12f, .015f);
                case "gold": case "gilt bronze": return new Feel(.8f, .06f, .012f, .7f, .18f, .05f, .01f);
                case "silver": case "steel": return new Feel(.7f, .06f, .02f, .7f, .2f, .05f, .012f);
                case "black": return new Feel(.6f, .08f, .02f, .8f, .22f, .12f, .02f, outdoor: 1);
                case "gold_paint": return new Feel(.5f, 0, 0, 1, .25f, .15f, .02f, outdoor: 1);
                case "cloth": return new Feel(.2f, .05f, .1f, .5f, .08f, .08f, .06f, .7f);
                case "paint": case "plaster": return new Feel(.28f, .06f, .04f, 1.6f, .12f, .05f, .025f);
                case "skin": return new Feel(0, 0, 0, .3f, .07f, .05f, .015f, .5f);         // ChatGPT painted these for him: only a touch
                case "car gold": return new Feel(.68f, 0, 0, .22f, .08f, .04f, .012f, coat: 1);
                case "car gloss": return new Feel(.8f, 0, 0, .9f, .06f, .02f, 0, coat: 1);
                case "car rubber": case "rubber": case "tyre": case "rubber and leather": case "rubber and graphite": return new Feel(.3f, .1f, 0, .35f, .14f, .12f, .05f);
                case "brushed alloy": case "gold paint and alloy": return new Feel(.84f, .1f, 0, .45f, .14f, .05f, .012f);
                default: return new Feel(.3f, .06f, .04f, 1.2f, .14f, .1f, .03f);
            }
        }

        /// <summary>A material with repeating pictures, or a character's own. Null when the pictures are not there yet.</summary>
        static Material Tiled(string own, string name, string start)
        {
            Texture2D Get(string kind) => AssetDatabase.LoadAssetAtPath<Texture2D>(start + kind + ".png");
            if (Get("basecolor") == null || Get("normal") == null || Get("mask") == null) return null;
            var m = New(own, "Sheru/Finish");
            m.SetTexture("_DetailMap", Get("basecolor"));
            m.SetTexture("_BumpMap", Get("normal"));
            m.SetTexture("_MaskMap", Get("mask"));
            m.SetFloat("_UseDetail", 1);
            m.SetFloat("_UseBake", 1);
            m.SetFloat("_Baked", 0);
            m.EnableKeyword("_DETAIL");
            m.EnableKeyword("_BUILDING");
            var feel = FeelOf(name);
            Wear(m, feel);
            if (name == "skin") return m;
            Stretch(m, feel, start);
            return m;
        }

        /// <summary>One colour from the table below, with wear but without pictures.</summary>
        static Material Plain(string own, string name, Color color, float metal, float smooth)
        {
            var m = New(own, "Sheru/Finish");
            m.SetColor("_Tint", color);
            m.SetFloat("_Metallic", metal);
            m.SetFloat("_Smoothness", smooth);
            m.SetFloat("_UseBake", 1);
            m.SetFloat("_Baked", 0);
            m.EnableKeyword("_BUILDING");
            Wear(m, FeelOf(name));
            return m;
        }

        static void Wear(Material m, Feel feel)
        {
            m.SetTexture("_WearMap", WearPicture());
            m.SetFloat("_WearSize", feel.size);
            m.SetFloat("_Wear", feel.wear);
            m.SetFloat("_Grime", feel.grime);
            m.SetFloat("_Grain", feel.grain);
            m.SetFloat("_Fuzz", feel.fuzz);
            m.SetFloat("_Coat", feel.coat);
            m.SetFloat("_Outdoor", feel.outdoor);
        }

        static void Stretch(Material m, Feel feel, string start)
        {
            var (middle, spread) = Measure(start + "mask.png", false);
            var (_, slope) = Measure(start + "normal.png", true);
            m.SetFloat("_Middle", middle);
            bool strong = spread >= feel.spread * .8f;                       // a good picture keeps its own shine, and needs less wear on top
            m.SetFloat("_Goal", strong ? middle : feel.shine);
            if (strong) m.SetFloat("_Wear", feel.wear * .5f);
            m.SetFloat("_Contrast", Mathf.Clamp(feel.spread / Mathf.Max(spread, .001f), 1, 3));
            m.SetFloat("_BumpPower", Mathf.Clamp(feel.bump / Mathf.Max(slope, .001f), .4f, 3));
        }

        /// <summary>Average and spread of a smoothness picture, or the average slope of a normal picture. Reads the file, because Unity's copy is packed.</summary>
        static (float, float) Measure(string path, bool normal)
        {
            var t = new Texture2D(2, 2, TextureFormat.RGBA32, false, true);
            t.LoadImage(File.ReadAllBytes(path));
            var all = t.GetPixels32();
            Object.DestroyImmediate(t);
            double sum = 0, squares = 0;
            int count = 0;
            for (int i = 0; i < all.Length; i += 7)
            {
                float x = all[i].r / 127.5f - 1, y = all[i].g / 127.5f - 1;
                float v = normal ? Mathf.Sqrt(x * x + y * y) : all[i].a / 255f;
                sum += v;
                squares += v * v;
                count++;
            }
            double average = sum / count;
            return normal ? (0, (float)average) : ((float)average, (float)System.Math.Sqrt(System.Math.Max(0, squares / count - average * average)));
        }

        /// <summary>
        /// The wear picture for Finish.shader, worked out here: 256 x 256, repeats without a seam. Red is large soft spots,
        /// green is fine smudges, blue and alpha are the slope of a fine grain.
        /// </summary>
        static Texture2D WearPicture()
        {
            const string path = Made + "wear.asset";
            if (wear != null) return wear;
            const int n = 256;
            float Dot(int x, int y, int seed)
            {
                unchecked
                {
                    uint h = (uint)(x * 374761393 + y * 668265263 + seed * 1274126177);
                    h = (h ^ (h >> 13)) * 1274126177;
                    return ((h ^ (h >> 16)) & 0xffff) / 65535f;
                }
            }
            float Noise(float u, float v, int cells, int seed)              // u and v from 0 to 1, repeats
            {
                float x = u * cells, y = v * cells;
                int i = Mathf.FloorToInt(x), j = Mathf.FloorToInt(y);
                float a = x - i, b = y - j;
                a = a * a * (3 - 2 * a);
                b = b * b * (3 - 2 * b);
                int W(int k) => (k % cells + cells) % cells;
                return Mathf.Lerp(Mathf.Lerp(Dot(W(i), W(j), seed), Dot(W(i + 1), W(j), seed), a), Mathf.Lerp(Dot(W(i), W(j + 1), seed), Dot(W(i + 1), W(j + 1), seed), a), b);
            }
            float Many(float u, float v, int cells, int octaves, int seed)
            {
                float sum = 0, part = .5f, total = 0;
                for (int o = 0; o < octaves; o++, cells *= 2, part *= .55f)
                {
                    sum += Noise(u, v, cells, seed + o) * part;
                    total += part;
                }
                return sum / total;
            }
            var fine = new float[n * n];
            var pixels = new Color[n * n];
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float u = x / (float)n, v = y / (float)n;
                    fine[y * n + x] = Many(u, v, 32, 3, 40);
                    float bend = (Many(u, v, 4, 2, 70) - .5f) * .3f;
                    float wiped = Many(u + bend, v, 6, 5, 20);                     // bent, so it looks wiped by a hand
                    pixels[y * n + x].r = Mathf.Clamp01((Many(u, v, 4, 5, 1) - .5f) * 2 + .5f);
                    pixels[y * n + x].g = Mathf.Clamp01((wiped - .5f) * 2.2f + .5f);
                }
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float At(int a, int b) => fine[(b + n) % n * n + (a + n) % n];
                    pixels[y * n + x].b = Mathf.Clamp01((At(x - 1, y) - At(x + 1, y)) * 2 + .5f);
                    pixels[y * n + x].a = Mathf.Clamp01((At(x, y - 1) - At(x, y + 1)) * 2 + .5f);
                }
            var made = new Texture2D(n, n, TextureFormat.RGBA32, true, true) { name = "wear", wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Bilinear };
            made.SetPixels(pixels);
            made.Apply(true);
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(made, path);
            return wear = made;
        }

        static Texture2D wear;

        /// <summary>Uses ChatGPT's pictures when they exist, and a plain colour until then.</summary>
        static bool Pictures(Material m, string start)
        {
            var color = AssetDatabase.LoadAssetAtPath<Texture2D>(start + "basecolor.png");
            if (color == null) return false;
            m.SetTexture("_BaseMap", color);
            var normal = AssetDatabase.LoadAssetAtPath<Texture2D>(start + "normal.png");
            if (normal != null)
            {
                m.SetTexture("_BumpMap", normal);
                m.EnableKeyword("_NORMALMAP");
            }
            var mask = AssetDatabase.LoadAssetAtPath<Texture2D>(start + "mask.png");
            if (mask != null)
            {
                m.SetTexture("_MetallicGlossMap", mask);
                m.EnableKeyword("_METALLICSPECGLOSSMAP");
                m.SetTexture("_OcclusionMap", mask);
                m.EnableKeyword("_OCCLUSIONMAP");
                m.SetFloat("_Smoothness", 1);
            }
            return true;
        }

        internal static Material Mat(string name, string model = null)
        {
            if (materials.TryGetValue(name, out var found)) return found;
            Material m;
            switch (name)
            {
                case "sky": m = New(name, "Sheru/Sky"); break;
                case "water":
                    m = New(name, "Sheru/Water");
                    m.SetFloat("_ShoreZ", 98);
                    m.SetFloat("_Sea", 1);
                    m.SetFloat("_Clear", .5f);
                    m.SetFloat("_Floor", 5);
                    m.SetFloat("_Bright", .22f);
                    break;
                case "pool":                // fountains and other water that is too shallow to swim in
                case "pool deep":
                case "pool inside":
                    m = New(name, "Sheru/Water");
                    m.SetColor("_Shallow", new Color(.1f, .56f, .62f));
                    m.SetFloat("_Clear", name == "pool" ? .72f : .3f);
                    m.SetFloat("_FarFrom", name == "pool" ? 60 : 110);
                    m.SetFloat("_Ripple", .07f);
                    m.SetFloat("_Size", 2.6f);
                    m.SetFloat("_Floor", name == "pool" ? .3f : 1.9f);
                    m.SetFloat("_Bright", name == "pool" ? .12f : .4f);
                    m.SetFloat("_Indoor", name == "pool inside" ? 1 : 0);
                    break;
                case "splash drops": m = New(name, "Sheru/Splash"); break;
                case "splash rings":
                    m = New(name, "Sheru/Splash");
                    m.SetFloat("_Ring", 1);
                    break;
                case "sea bed":
                    // Sand that sinks into blue: the water above it only needs one thin layer
                    m = New(name, "Sheru/SeaBed");
                    m.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/tex_sand_basecolor.png"));
                    m.SetFloat("_Level", World.SeaLevel);
                    break;
                // Colours are in the mesh for these. Numbers are from ChatGPT's files.
                case "brushed alloy": m = Finish(name, .85f, .84f); break;
                case "rubber and graphite": m = Finish(name, .01f, .36f); break;
                case "gold paint and alloy": m = Finish(name, .92f, .88f); break;
                case "rubber and leather": m = Finish(name, .03f, .39f); break;
                case "car gloss": m = Finish(name, 0, .8f); break;
                case "car gold": m = Finish(name, 1, .68f); break;
                case "car rubber": m = Finish(name, 0, .3f); break;
                case "car glass": m = SeeThrough(name, new Color(.30f, .40f, .46f, .16f), .95f); break;     // clear, a little blue-grey: the inside must be easy to see
                case "car glow":            // light strips
                    m = New(name, "Universal Render Pipeline/Lit");
                    m.SetColor("_BaseColor", new Color(.02f, .12f, .6f));
                    m.SetFloat("_Smoothness", .6f);
                    m.EnableKeyword("_EMISSION");
                    m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
                    m.SetColor("_EmissionColor", new Color(.01f, .16f, 1) * 2.2f);
                    break;
                case "cream limestone": m = Finish(name, .02f, .49f, "fountain/lotus_inlay"); break;
                case "gilt bronze": m = Finish(name, .86f, .77f); break;
                case "ringed bark": m = Finish(name, 0, .2f, "palm/bark_rings"); break;
                case "palm fronds": m = Finish(name, 0, .28f, "palm/feather_leaf", true); break;
                case "spark": m = New(name, "Sheru/Spark"); break;
                default:
                    // colour, metallic, smoothness
                    var (color, metal, smooth) = name switch
                    {
                        "stone" => ("#E6D9C3", 0f, .25f),
                        "trim" => ("#E9DCC6", 0f, .35f),
                        "light" => ("#FFE3B0", 0f, .3f),
                        "marble" => ("#15141A", 0f, .88f),
                        "gold" => ("#EBC06A", 1f, .74f),
                        "gold_paint" => ("#D9A02B", .2f, .5f),
                        "silver" => ("#B9BEC6", .9f, .7f),
                        "wood" => ("#6A3C1E", 0f, .5f),
                        "black" => ("#17171C", .3f, .55f),
                        "glass" => ("#23384A", .2f, .94f),
                        "shade" => ("#12171C", .6f, .93f),
                        "hedge" => ("#3F6A28", 0f, .1f),
                        "leaf" => ("#4F8A35", 0f, .3f),
                        "bark" => ("#8D745A", 0f, .1f),
                        "grass" => ("#6E9A45", 0f, .05f),
                        "sand" => ("#E8D3A4", 0f, .08f),
                        "road" => ("#47484D", 0f, .2f),
                        "paving" => ("#B7B1AA", 0f, .3f),
                        "floor" => ("#E4DACA", 0f, .86f),
                        "parquet" => ("#7B4F2F", 0f, .55f),
                        "paint" => ("#F2EBD8", 0f, .2f),
                        "tyre" => ("#1B1B1D", 0f, .25f),
                        _ when name.StartsWith("gold_lion") => ("#EBC06A", 1f, .74f),
                        _ => ("#B0A99F", 0f, .3f)
                    };
                    ColorUtility.TryParseHtmlString(color, out var c);
                    bool slabs = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/tex_paving_basecolor.png") != null;
                    bool lion = name.StartsWith("gold_lion");
                    if (name == "light" || name == "glass")
                    {
                        // Glass mirrors the sky and the garden. The game finds the window panes by this material.
                        m = New(name, "Universal Render Pipeline/Lit");
                        m.SetColor("_BaseColor", name == "glass" ? new Color(.58f, .68f, .76f) : c);
                        m.SetFloat("_Metallic", name == "glass" ? .75f : metal);
                        m.SetFloat("_Smoothness", name == "glass" ? .95f : smooth);
                    }
                    else
                    {
                        string set = lion ? "gold" : name == "black" ? "black_metal" : name == "paving" && !slabs ? "stone" : name;
                        m = Tiled(name, name, $"Assets/Art/Textures/tex_{set}_") ?? (model == null ? null : Tiled(name, name, $"Assets/Art/{model}/{model}_")) ?? Plain(name, name, c, metal, smooth);
                    }
                    if (name == "paving") m.SetTextureScale("_DetailMap", new Vector2(2 / 3.6f, 2 / 4.8f));       // slabs of 1.2 x 0.8 m
                    if (name == "paving" && slabs) m.SetColor("_Tint", new Color(.86f, .85f, .84f));               // the plaza is large and in full sun
                    if (name == "paving" && !slabs) m.SetColor("_Tint", new Color(.66f, .67f, .71f));               // until ChatGPT's floor is here: the wall stone, darker
                    if (name == "leaf") m.SetFloat("_Cull", 0);          // thin leaves are seen from both sides
                    if (name == "light")
                    {
                        m.EnableKeyword("_EMISSION");
                        m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeIndirectEmission;
                        m.SetColor("_EmissionColor", new Color(1, .72f, .38f) * 1.6f);
                    }
                    if (lion)
                    {
                        var bump = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/mansion/" + name.Substring(5) + "_normal.png");
                        if (bump != null)
                        {
                            m.SetTexture("_BumpMap", bump);
                            m.SetFloat("_BumpPower", 1);
                        }
                    }
                    break;
            }
            return materials[name] = m;
        }

        /// <summary>Tinted glass. It only darkens what is behind it, which is the cheapest kind for a phone.</summary>
        static Material SeeThrough(string name, Color tint, float smoothness)
        {
            var m = New(name, "Universal Render Pipeline/Lit");
            m.SetColor("_BaseColor", tint);
            m.SetFloat("_Metallic", 0);
            m.SetFloat("_Smoothness", smoothness);
            m.SetFloat("_Surface", 1);
            m.SetFloat("_Blend", 0);
            m.SetFloat("_BlendModePreserveSpecular", 1);          // reflections stay bright on clear glass
            m.SetFloat("_SrcBlend", (float)BlendMode.One);
            m.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            m.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
            m.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
            m.SetFloat("_ZWrite", 0);
            m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            m.EnableKeyword("_ALPHAPREMULTIPLY_ON");
            m.SetOverrideTag("RenderType", "Transparent");
            m.SetShaderPassEnabled("DepthOnly", false);
            m.renderQueue = (int)RenderQueue.Transparent;
            return m;
        }

        static Material Finish(string name, float metallic, float smoothness, string picture = null, bool leaves = false)
        {
            var m = New(name, "Sheru/Finish");
            m.SetFloat("_Metallic", metallic);
            m.SetFloat("_Smoothness", smoothness);
            m.SetFloat("_Middle", .5f);
            m.SetFloat("_Goal", .5f);
            Wear(m, FeelOf(name.Replace("inside ", "")));
            if (picture != null) m.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>($"Assets/Art/{picture}_basecolor.png"));
            foreach (var model in new[] { "bike_sport", "car_gold_sport", "fountain" })
            {
                // ChatGPT's detail pictures, once they exist
                bool mine = model == "bike_sport" ? name == "brushed alloy" || name == "rubber and graphite" : model == "car_gold_sport" ? name == "gold paint and alloy" || name == "rubber and leather" : name == "cream limestone" || name == "gilt bronze";
                Texture2D Get(string kind) => AssetDatabase.LoadAssetAtPath<Texture2D>($"Assets/Art/{model}/{model}_{kind}.png");
                if (!mine || Get("basecolor") == null || Get("normal") == null || Get("mask") == null) continue;
                m.SetTexture("_DetailMap", Get("basecolor"));
                m.SetTexture("_BumpMap", Get("normal"));
                m.SetTexture("_MaskMap", Get("mask"));
                m.SetFloat("_UseDetail", 1);
                m.EnableKeyword("_DETAIL");
            }
            if (!leaves) return m;
            m.SetFloat("_Cutoff", .4f);
            m.SetFloat("_Cull", 0);
            m.renderQueue = (int)RenderQueue.AlphaTest;
            return m;
        }

        static Material New(string name, string shader)
        {
            var path = Made + "mat_" + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            var s = Shader.Find(shader);
            if (m == null)
            {
                m = new Material(s);
                AssetDatabase.CreateAsset(m, path);
            }
            m.shader = s;
            m.CopyPropertiesFromMaterial(new Material(s));           // nothing left over from the last time the map was built
            m.enableInstancing = shader != "Sheru/Finish";
            EditorUtility.SetDirty(m);
            return m;
        }

        static PhysicsMaterial Slippery()
        {
            const string path = Made + "slippery.asset";
            var m = AssetDatabase.LoadAssetAtPath<PhysicsMaterial>(path);
            if (m != null) return m;
            m = new PhysicsMaterial("slippery") { dynamicFriction = .05f, staticFriction = .05f, bounciness = .1f, frictionCombine = PhysicsMaterialCombine.Minimum };
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        // ---------------------------------------------------------------- screens and checks

        static void Screens(Texture2D picture, Rect area)
        {
            const string path = "Assets/Settings/Screens.asset";
            var panel = AssetDatabase.LoadAssetAtPath<PanelSettings>(path);
            if (panel == null)
            {
                panel = ScriptableObject.CreateInstance<PanelSettings>();
                AssetDatabase.CreateAsset(panel, path);
            }
            panel.themeStyleSheet = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>("Assets/UI/Sheru.tss");
            panel.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            panel.referenceResolution = new Vector2Int(1920, 1080);
            panel.screenMatchMode = PanelScreenMatchMode.MatchWidthOrHeight;
            panel.match = 1;
            EditorUtility.SetDirty(panel);
            var o = new GameObject("Screens");
            var document = o.AddComponent<UIDocument>();
            document.panelSettings = panel;
            var hud = o.AddComponent<Hud>();
            hud.mapPicture = picture;
            hud.mapArea = area;
            hud.font = AssetDatabase.LoadAssetAtPath<Font>("Assets/UI/Fonts/BarlowCondensed-SemiBold.ttf");
        }

        static TextAsset CopyText(string from, string name)
        {
            if (!File.Exists(from)) return null;
            File.Copy(from, Made + name, true);
            AssetDatabase.ImportAsset(Made + name);
            return AssetDatabase.LoadAssetAtPath<TextAsset>(Made + name);
        }

        /// <summary>Counts triangles from places a player will stand, and saves a picture of each.</summary>
        [MenuItem("Sheru/4  Count triangles and take pictures", priority = 4)]
        public static void Count()
        {
            var camera = Camera.main;
            if (camera == null) return;
            Directory.CreateDirectory("Builds/Pictures");
            foreach (var (name, at, look) in new[]
            {
                ("plaza", new Vector3(3, 2.4f, 33), new Vector3(0, 3, 0)), ("gate", new Vector3(3, 2.6f, 76), new Vector3(0, 2.5f, 40)),
                ("road", new Vector3(-60, 2.4f, 82), new Vector3(60, 2, 82)), ("balcony", new Vector3(0, 8, 8), new Vector3(0, 2, 90)),
                ("garage", new Vector3(105, 2.4f, 86), new Vector3(99, 3, 60)), ("cafe", new Vector3(-114, 2.4f, 86), new Vector3(-121, 3, 60)), ("house", new Vector3(-252, 2.4f, -13), new Vector3(-232, 3.4f, -21))
            })
            {
                camera.transform.position = at;
                camera.transform.LookAt(look);
                var planes = GeometryUtility.CalculateFrustumPlanes(camera);
                long total = 0;
                var inGroups = new HashSet<Renderer>();
                foreach (var g in Object.FindObjectsByType<LODGroup>())
                {
                    var levels = g.GetLODs();
                    foreach (var l in levels) foreach (var r in l.renderers) inGroups.Add(r);
                    float size = g.size * g.transform.lossyScale.y;
                    float height = size / (2 * Vector3.Distance(at, g.transform.TransformPoint(g.localReferencePoint)) * Mathf.Tan(camera.fieldOfView * .5f * Mathf.Deg2Rad));
                    foreach (var l in levels)
                    {
                        if (height < l.screenRelativeTransitionHeight) continue;
                        foreach (var r in l.renderers) if (r != null && GeometryUtility.TestPlanesAABB(planes, r.bounds)) total += Triangles(r);
                        break;
                    }
                }
                // Of every room only one version counts, the same one as on High
                foreach (var room in Object.FindObjectsByType<Rooms>().SelectMany(h => h.rooms))
                    inGroups.UnionWith(room.distant.Length > 0 && room.bounds.SqrDistance(at) > 15 * 15 ? room.full : room.distant);
                foreach (var r in Object.FindObjectsByType<Renderer>())
                    if (!inGroups.Contains(r) && GeometryUtility.TestPlanesAABB(planes, r.bounds)) total += Triangles(r);
                Debug.Log($"SHERU: {name} view has about {total:N0} triangles before shadows. The limit is 600,000 on strong phones and about 300,000 on budget phones.");
                File.WriteAllBytes($"Builds/Pictures/{name}.png", Shoot(camera, 1600, 720).EncodeToPNG());
            }
        }

        static long Triangles(Renderer r)
        {
            var mesh = r is SkinnedMeshRenderer s ? s.sharedMesh : r.TryGetComponent<MeshFilter>(out var f) ? f.sharedMesh : null;
            long n = 0;
            for (int i = 0; mesh != null && i < mesh.subMeshCount; i++) n += mesh.GetIndexCount(i) / 3;
            return n;
        }
    }
}
