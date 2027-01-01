using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace SheruBhai.EditorTools
{
    /// <summary>
    /// The friend's 36 buildings, from the airport to the lighthouse. Where each one stands is in Assets/Art/places/places.json, so moving
    /// one is a change of numbers there and "Sheru" 1 again. A building that is not in the list is left out.
    /// </summary>
    public class PlacesPart : MapPart
    {
        public const string Folder = "Assets/Art/places/", List = Folder + "places.json";

        [System.Serializable] class Spot { public string name; public float x, z, turn; public string height; }
        [System.Serializable] class Spots { public Spot[] places; }

        public override int Order => 50;
        public override bool Joined => false;                   // 36 joined buildings would fill the memory of a phone

        static IEnumerable<Spot> All()
        {
            if (!File.Exists(List)) return new Spot[0];
            return (JsonUtility.FromJson<Spots>(File.ReadAllText(List)).places ?? new Spot[0]).Where(s => SceneBuilder.HasPlace(s.name));
        }

        public override IEnumerable<Rect> FlatLand() => All().Where(s => string.IsNullOrEmpty(s.height)).Select(s => SceneBuilder.PlaceLand(s.name, s.x, s.z, s.turn));

        public override void Build(Transform map)
        {
            foreach (var s in All())
            {
                float y = string.IsNullOrEmpty(s.height) ? SceneBuilder.Height(s.x, s.z) : float.Parse(s.height, System.Globalization.CultureInfo.InvariantCulture);
                SceneBuilder.Place36(s.name, map, new Vector3(s.x, y, s.z), s.turn);
            }
        }
    }

    public static partial class SceneBuilder
    {
        static string PlaceFile(string name, string end) => $"{PlacesPart.Folder}{name}/{name}{end}";

        internal static bool HasPlace(string name)
        {
            if (AssetDatabase.LoadAssetAtPath<GameObject>(PlaceFile(name, ".fbx")) != null) return true;
            Debug.LogWarning("SHERU: there is no building called " + name);
            return false;
        }

        /// <summary>The ground a building covers, seen from above (x, z).</summary>
        internal static Rect PlaceLand(string name, float x, float z, float turn)
        {
            var spin = Quaternion.Euler(0, turn, 0);
            var land = new Rect(x, z, 0, 0);
            foreach (var f in AssetDatabase.LoadAssetAtPath<GameObject>(PlaceFile(name, ".fbx")).GetComponentsInChildren<MeshFilter>())
            {
                if (!f.name.EndsWith("_LOD2")) continue;
                var b = f.sharedMesh.bounds;
                for (int i = 0; i < 4; i++)
                {
                    var p = spin * f.transform.localToWorldMatrix.MultiplyPoint3x4(b.center + new Vector3((i & 1) == 0 ? -b.extents.x : b.extents.x, 0, (i & 2) == 0 ? -b.extents.z : b.extents.z));
                    land = Rect.MinMaxRect(Mathf.Min(land.xMin, x + p.x), Mathf.Min(land.yMin, z + p.z), Mathf.Max(land.xMax, x + p.x), Mathf.Max(land.yMax, z + p.z));
                }
            }
            return land;
        }

        /// <summary>
        /// Puts one building into the map: three versions for near and far, walls to bump into, doors that open. Its front looks to +z before
        /// it is turned. Everything that can move is a child called part_..., with its origin on the hinge or in the middle of the wheel.
        /// </summary>
        internal static GameObject Place36(string name, Transform under, Vector3 at, float turn)
        {
            var asset = AssetDatabase.LoadAssetAtPath<GameObject>(PlaceFile(name, ".fbx"));
            if (asset == null) return null;
            var o = (GameObject)PrefabUtility.InstantiatePrefab(asset, under);
            PrefabUtility.UnpackPrefabInstance(o, PrefabUnpackMode.Completely, InteractionMode.AutomatedAction);
            o.name = name;
            // Unconnected hinges pin to world positions. Build them at the final site, not at the map origin.
            o.transform.SetPositionAndRotation(at, Quaternion.Euler(0, turn, 0) * asset.transform.rotation);
            var near = new List<Renderer>();
            Renderer medium = null, far = null;
            foreach (var r in o.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (r.name == "solid")
                {
                    r.gameObject.AddComponent<MeshCollider>().sharedMesh = r.GetComponent<MeshFilter>().sharedMesh;
                    Object.DestroyImmediate(r);
                }
                else if (r.name.EndsWith("_LOD1")) (medium = r).sharedMaterial = PlaceShell(name, "medium");
                else if (r.name.EndsWith("_LOD2")) (far = r).sharedMaterial = PlaceShell(name, "far");
                else
                {
                    bool inside = r.name == "inside";
                    if (inside || r.name.EndsWith("_LOD0")) RejoinFaces(r, name);
                    r.sharedMaterials = r.sharedMaterials.Select(m => m != null && m.name.Contains("glass") ? PlaceTiles("glass", null) : PlaceTiles(name + (inside ? " inside" : ""), PlaceFile(name, inside ? "_inside_bake.png" : "_bake.png"), !inside)).ToArray();
                    if (inside) r.shadowCastingMode = ShadowCastingMode.Off;            // it stands in the shadow of its own walls
                    near.Add(r);
                }
            }
            foreach (var part in near.Where(r => r.name.StartsWith("part_")).ToArray())
            {
                bool door = part.name.Contains("Door") || part.name.Contains("Exit") || part.name.Contains("Hall") || part.name.Contains("Wicket");
                // Measure in the exported mesh axes. A handle on just one side can move the box
                // centre by 3 cm and tilt the collider across the frame. Keep genuinely diagonal leaves.
                var scale = part.transform.lossyScale;
                var centre = Vector3.Scale(part.localBounds.center, scale);
                if (Mathf.Abs(centre.x) < .04f) centre.x = 0;
                if (Mathf.Abs(centre.z) < .04f) centre.z = 0;
                var arm = part.transform.rotation * centre;
                arm.y = 0;
                // The mill's 2.52 m sliding panels have pivots 35 cm off centre, not on an edge.
                var partSize = Vector3.Scale(part.localBounds.size, scale);
                float span = Mathf.Max(Mathf.Abs(partSize.x), Mathf.Abs(partSize.z));
                if (door && arm.magnitude > .25f && arm.magnitude < 1 && arm.magnitude >= span * .4f) PlaceDoor(name, part, arm);
                else if (!SlideDoor.Fit(name, part) && (!door || span > 2)) part.gameObject.AddComponent<BoxCollider>();
            }
            if (far != null) far.shadowCastingMode = ShadowCastingMode.Off;

            // The switches are set in metres, because a stadium and a tea shop fill the picture very differently
            // Unity can already have created this from the three _LOD suffixes on import.
            var group = o.GetComponent<LODGroup>() ?? o.AddComponent<LODGroup>();
            Renderer[] Shell(Renderer r, int level) =>
                new[] { r }.Concat(RecoverShell(near, medium, far, name, level)).ToArray();
            var levels = new[] { near.ToArray(), Shell(medium, 1), Shell(far, 2) };
            group.SetLODs(levels.Select((l, i) => new LOD(.9f - .3f * i, l.Where(r => r != null).ToArray())).ToArray());
            group.RecalculateBounds();
            float size = group.size, half = size / 2;
            float Share(float metres) => size / (metres * 2 * Mathf.Tan(30 * Mathf.Deg2Rad));
            float first = 25 + half * 1.15f, second = Mathf.Max(first * 2.6f, 170), last = Mathf.Clamp(size * 30, 1500, 6000);
            float a = Mathf.Min(Share(first), .95f), b = Mathf.Min(Share(second), a * .6f), c = Mathf.Min(Share(last), b * .5f);
            var lods = group.GetLODs();
            (lods[0].screenRelativeTransitionHeight, lods[1].screenRelativeTransitionHeight, lods[2].screenRelativeTransitionHeight) = (a, b, c);
            group.SetLODs(lods);
            // Low normally skips the first LOD. Rooms and functional doors only
            // exist there, so keep them available when entering the building.
            var proximity = o.AddComponent<PlaceProximity>();
            proximity.group = group;
            var shell = near.FirstOrDefault(r => r.name.EndsWith("_LOD0"));
            if (shell != null)
            {
                proximity.frame = shell.transform;
                proximity.bounds = shell.localBounds;
                if (name == "mark_lighthouse") LighthouseShell(shell.transform);
            }
            return o;
        }

        // The simplified solid stops at a 30 cm post. Extract the copper dome
        // above the lantern, without blocking doors with facade trim or hardware.
        internal static void LighthouseShell(Transform frame)
        {
            var original = frame.GetComponent<MeshFilter>().sharedMesh;
            var vertices = original.vertices;
            var src = original.GetTriangles(0);
            var points = new List<Vector3>();
            var faces = new List<int>();
            var index = new Dictionary<Vector3,int>();
            float eave = frame.parent.position.y + 29.25f;
            for (int i = 0; i < src.Length; i += 3)
            {
                bool above = true;
                for (int j = 0; j < 3; j++)
                    if (frame.TransformPoint(vertices[src[i+j]]).y < eave) above = false;
                if (!above) continue;
                for (int j = 0; j < 3; j++)
                {
                    var p = vertices[src[i+j]];
                    if (!index.TryGetValue(p, out var id))
                    {
                        index[p] = id = points.Count;
                        points.Add(p);
                    }
                    faces.Add(id);
                }
            }
            if (faces.Count == 0) throw new System.InvalidOperationException("Missing lighthouse dome");
            var dome = new Mesh { name = "mark_lighthouse_dome_solid" };
            dome.SetVertices(points);
            dome.SetTriangles(faces, 0);
            if (!frame.TryGetComponent<MeshCollider>(out var roof))
                roof = frame.gameObject.AddComponent<MeshCollider>();
            roof.sharedMesh = Save(dome);
        }

        /// <summary>A real hinge, the same as on the doors of the villa: Sheru pushes it open or takes the handle.</summary>
        static void PlaceDoor(string building, Renderer leaf, Vector3 arm)
        {
            var b = leaf.bounds;                                // yaw leaves the bottom and height unchanged
            float wide = arm.magnitude * 2;
            var o = new GameObject(leaf.name + " hinge");
            o.transform.SetPositionAndRotation(new Vector3(leaf.transform.position.x, b.min.y, leaf.transform.position.z), Quaternion.Euler(0, Mathf.Atan2(-arm.z, arm.x) * Mathf.Rad2Deg, 0));
            o.transform.SetParent(leaf.transform.parent, true); // collider dimensions are in world metres
            leaf.transform.SetParent(o.transform, true);
            var c = o.AddComponent<BoxCollider>();
            // Keep the mesh and pivot intact. The pump threshold reaches 25 cm above its pivot
            // and the cinema exit steps rise 15 cm into the sweep of the doors.
            bool pump = building == "rice_pump" && leaf.name == "part_Door_Main";
            float sill = pump ? .24f : building == "marina_cinema" && leaf.name.StartsWith("part_Exit_") ? .15f : 0;
            // These deep jambs extend up to 20 cm along the open leaf. Leave room for
            // the corner of the swinging box without changing the visible door.
            bool deepJamb = pump || (building == "palm_family_home" &&
                (leaf.name.StartsWith("part_Door_Balcony_") || leaf.name == "part_Door_Front" || leaf.name == "part_Door_Stair"));
            // The tower has four diagonal pairs. Their asymmetric handle meshes
            // shift the AABB towards the opposite leaf. Allow clearance for both
            // the central meeting stiles and the projecting mullions.
            bool tower = building == "mark_crown_tower";
            float pin = deepJamb ? .235f : tower ? .10f : .015f;
            float latch = deepJamb ? .12f : tower ? .10f : .015f;
            c.center = new Vector3((wide + pin - latch) / 2, (b.size.y + sill) / 2, 0);
            c.size = new Vector3(wide - pin - latch, b.size.y - .04f - sill, .08f);
            var rb = o.AddComponent<Rigidbody>();
            rb.mass = 45;
            rb.useGravity = false;
            rb.angularDamping = 1.6f;
            rb.interpolation = RigidbodyInterpolation.Interpolate;
            var j = o.AddComponent<HingeJoint>();
            j.anchor = Vector3.zero;
            j.axis = Vector3.up;
            j.limits = new JointLimits { min = -100, max = 100, bounciness = .1f };
            j.useLimits = true;
            j.spring = new JointSpring { spring = 34, damper = 26, targetPosition = 0 };
            j.useSpring = true;
            o.AddComponent<SwingDoor>().width = wide;
        }

        /// <summary>The medium or far version: one small set of pictures of its own.</summary>
        static Material PlaceShell(string name, string level)
        {
            string own = "place " + name + " " + level;
            if (materials.TryGetValue(own, out var found)) return found;
            var m = New(own, "Sheru/Finish");
            foreach (var (slot, kind) in new[] { ("_DetailMap", "basecolor"), ("_BumpMap", "normal"), ("_MaskMap", "mask") })
                m.SetTexture(slot, AssetDatabase.LoadAssetAtPath<Texture2D>(PlaceFile(name, $"_{level}_{kind}.png")));
            m.SetFloat("_UseDetail", 1);
            m.SetFloat("_UseBake", 1);
            m.SetFloat("_Baked", 0);
            m.EnableKeyword("_DETAIL");
            m.EnableKeyword("_BUILDING");
            m.SetTexture("_WearMap", WearPicture());
            m.SetFloat("_Outdoor", 1);
            return materials[own] = m;
        }

        /// <summary>The near version: the shared tiles, and this building's own shadows, edges and dirt.</summary>
        static Material PlaceTiles(string name, string bake, bool outdoor = false)
        {
            string own = "place " + name;
            if (materials.TryGetValue(own, out var found)) return found;
            var m = New(own, "Sheru/Places");
            foreach (var (slot, kind) in new[] { ("_Colours", "basecolor"), ("_Normals", "normal"), ("_Masks", "mask") })
                m.SetTexture(slot, AssetDatabase.LoadAssetAtPath<Texture2DArray>($"{PlacesPart.Folder}places_{kind}.png"));
            m.SetTexture("_WearMap", WearPicture());
            m.SetFloat("_Outdoor", outdoor ? 1 : 0);
            var shadow = bake == null ? null : AssetDatabase.LoadAssetAtPath<Texture2D>(bake);
            m.SetTexture("_BaseMap", shadow);
            m.SetFloat("_Baked", shadow != null ? 1 : 0);
            if (name == "glass")
            {
                m.SetFloat("_Src", (float)BlendMode.SrcAlpha);
                m.SetFloat("_Dst", (float)BlendMode.OneMinusSrcAlpha);
                m.SetFloat("_ZWrite", 0);
                m.SetFloat("_Cull", (float)CullMode.Off);
                m.renderQueue = (int)RenderQueue.Transparent;
            }
            return materials[own] = m;
        }

        /// <summary>All 36 side by side in an empty scene, to look at them without the map.</summary>
        [MenuItem("Sheru/Show the 36 places")]
        public static void ShowPlaces()
        {
            materials.Clear();
            Directory.CreateDirectory(Made);
            var scene = UnityEditor.SceneManagement.EditorSceneManager.NewScene(UnityEditor.SceneManagement.NewSceneSetup.DefaultGameObjects);
            float x = 0, z = 0, deep = 0;
            foreach (var folder in Directory.GetDirectories(PlacesPart.Folder).OrderBy(f => f))
            {
                string name = Path.GetFileName(folder);
                if (!HasPlace(name)) continue;
                var land = PlaceLand(name, 0, 0, 0);
                if (x > 0 && x + land.width > 600) (x, z, deep) = (0, z + deep + 20, 0);
                Place36(name, null, new Vector3(x - land.xMin, 0, z - land.yMin), 0);
                x += land.width + 20;
                deep = Mathf.Max(deep, land.height);
            }
        }
    }
}
