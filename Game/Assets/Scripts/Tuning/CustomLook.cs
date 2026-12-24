using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai.Tuning
{
    /// <summary>
    /// Paint, wheels and neon on any car or bike. Nothing is written for one model: the paint is the colour with the largest area on the
    /// body, the trim is the next one, and wheels are parts with "wheel" in their name. A new car only needs what all have: colours in
    /// the mesh, and materials whose names say rubber, glass, glow or inside when they are not paint.
    /// </summary>
    public class CustomLook : MonoBehaviour
    {
        class Part
        {
            public Renderer show;
            public MeshFilter filter;
            public Mesh mesh;                    // its own copy, so other cars stay as they are
            public Material[] stock;
            public Color[] colors;               // null when the model has a picture instead
            public int[][] triangles;
            public bool wheel;
            public int level;
        }

        struct Patch
        {
            public string material;
            public Color color;
            public float area;
        }

        public TuneSet Look { get; private set; } = new TuneSet();

        List<Part> parts;
        Patch? body, second;
        readonly List<Object> mine = new List<Object>();         // made for the look of now, thrown away with it
        readonly List<Object> copies = new List<Object>();
        LODGroup group;
        LOD[] levels;

        static readonly string[] NotPaint = { "rubber", "glass", "glow", "inside", "tyre", "leather", "light", "lamp", "screen", "mirror" };

        /// <summary>Gives this car or bike a look. It may be one he can drive or one that only stands there. Stock takes everything off again.</summary>
        public static CustomLook Put(GameObject vehicle, TuneSet look)
        {
            if (!vehicle.TryGetComponent<CustomLook>(out var c))
            {
                if (look.Stock) return null;
                c = vehicle.AddComponent<CustomLook>();
            }
            c.Wear(look);
            return c;
        }

        /// <summary>The colours it came with, for the menu. Null when it has no second colour.</summary>
        public static (Color? paint, Color? trim) Colours(GameObject vehicle)
        {
            if (!vehicle.TryGetComponent<CustomLook>(out var c)) c = vehicle.AddComponent<CustomLook>();
            c.Learn();
            return (c.body?.color, c.second?.color);
        }

        void Wear(TuneSet look)
        {
            Learn();
            Look = look.Copy();
            foreach (var o in mine) if (o != null) Destroy(o);
            mine.Clear();
            if (group != null) group.SetLODs(levels);
            var paints = new Dictionary<(Material, int), Material>();
            foreach (var p in parts) Dress(p, paints);
            if (look.wheel > 0) Rims();
            if (Read(look.neon, out var neon)) Neon(neon);
        }

        // ------------------------------------------------ what is what on this model

        void Learn()
        {
            if (parts != null) return;
            parts = new List<Part>();
            foreach (var g in GetComponentsInChildren<LODGroup>(true)) if (group == null && !Passenger(g)) group = g;
            levels = group != null ? group.GetLODs() : null;
            foreach (var f in GetComponentsInChildren<MeshFilter>(true))
            {
                if (f.sharedMesh == null || !f.sharedMesh.isReadable || !f.TryGetComponent<MeshRenderer>(out var r) || Passenger(f)) continue;
                string name = f.name.ToLowerInvariant();
                int lod = name.IndexOf("_lod");
                var mesh = f.mesh;               // with the dents it has now
                copies.Add(mesh);
                var p = new Part
                {
                    show = r, filter = f, mesh = mesh, stock = r.sharedMaterials,
                    wheel = name.Contains("wheel") && !name.Contains("steer"),
                    level = lod >= 0 && lod + 4 < name.Length ? Mathf.Clamp(name[lod + 4] - '0', 0, 2) : 0,
                    triangles = new int[mesh.subMeshCount][],
                    colors = mesh.colors
                };
                if (p.colors.Length != mesh.vertexCount) p.colors = null;
                for (int i = 0; i < p.triangles.Length; i++) p.triangles[i] = mesh.GetTriangles(i);
                parts.Add(p);
            }
            var found = new List<Patch>();
            foreach (var p in parts) if (!p.wheel && p.level == 0) Measure(p, found);
            found.Sort((a, b) => b.area.CompareTo(a.area));
            if (found.Count > 0) body = found[0];
            if (found.Count > 1 && found[1].area > found[0].area * .06f) second = found[1];
        }

        /// <summary>Sheru and what he holds hang on the vehicle while he drives.</summary>
        static bool Passenger(Component c) => c.GetComponentInParent<Player>(true) != null || c.GetComponentInParent<ClipPlayer>(true) != null;

        static bool IsPaint(Material m)
        {
            if (m == null) return false;
            string name = m.name.ToLowerInvariant();
            foreach (var word in NotPaint) if (name.Contains(word)) return false;
            return true;
        }

        static void Measure(Part p, List<Patch> found)
        {
            var v = p.mesh.vertices;
            var size = p.filter.transform.localToWorldMatrix;
            for (int s = 0; s < p.triangles.Length && s < p.stock.Length; s++)
            {
                if (!IsPaint(p.stock[s])) continue;
                var t = p.triangles[s];
                for (int i = 0; i < t.Length; i += 3)
                {
                    float area = Vector3.Cross(size.MultiplyVector(v[t[i + 1]] - v[t[i]]), size.MultiplyVector(v[t[i + 2]] - v[t[i]])).magnitude / 2;
                    var color = p.colors != null ? p.colors[t[i]].gamma : Color.white;
                    int k = found.FindIndex(x => x.material == p.stock[s].name && Same(x.color, color));
                    if (k < 0) found.Add(new Patch { material = p.stock[s].name, color = color, area = area });
                    else
                    {
                        var x = found[k];
                        x.area += area;
                        found[k] = x;
                    }
                }
            }
        }

        // The colours in the mesh are linear. They are compared as the eye sees them.
        static bool Same(Color a, Color b) => Mathf.Abs(a.r - b.r) < .025f && Mathf.Abs(a.g - b.g) < .025f && Mathf.Abs(a.b - b.b) < .025f;

        static bool Read(string words, out Color c)
        {
            c = Color.white;
            return !string.IsNullOrEmpty(words) && ColorUtility.TryParseHtmlString(words, out c);
        }

        // ------------------------------------------------ paint

        void Dress(Part p, Dictionary<(Material, int), Material> paints)
        {
            bool painted = Read(Look.paint, out var paint), trimmed = Read(Look.trim, out var trim), rimmed = Read(Look.rims, out var rims), lit = Read(Look.neon, out var neon);
            var colors = p.colors != null ? (Color[])p.colors.Clone() : null;
            var triangles = new List<int[]>();
            var materials = new List<Material>();
            for (int s = 0; s < p.triangles.Length; s++)
            {
                var m = s < p.stock.Length ? p.stock[s] : null;
                var t = p.triangles[s];
                if (m != null && lit && m.name.ToLowerInvariant().Contains("glow"))
                {
                    m = Own(m, 3, paints, neon);
                }
                else if (IsPaint(m) && p.wheel)
                {
                    if (Look.wheel > 0 && p.level < 2)
                    {
                        // The new rim takes this one's place. Brake discs and bolts go with it.
                        t = new int[0];
                    }
                    else if (rimmed) m = Rim(m, t, colors, rims, paints);
                }
                else if (IsPaint(m) && (painted || trimmed || Look.finish > 0))
                {
                    List<int> main = null, other = null, rest = new List<int>();
                    for (int i = 0; i < t.Length; i += 3)
                    {
                        List<int> to = rest;
                        if (Is(body, m, p, t[i]) && (painted || Look.finish > 0)) to = main ??= new List<int>();
                        else if (trimmed && Is(second, m, p, t[i])) to = other ??= new List<int>();
                        to.Add(t[i]);
                        to.Add(t[i + 1]);
                        to.Add(t[i + 2]);
                    }
                    if (main != null)
                    {
                        if (painted && colors != null) foreach (int i in main) colors[i] = paint.linear;
                        triangles.Add(main.ToArray());
                        materials.Add(Own(m, 0, paints, painted ? paint : (Color?)null));
                    }
                    if (other != null)
                    {
                        if (colors != null) foreach (int i in other) colors[i] = trim.linear;
                        triangles.Add(other.ToArray());
                        materials.Add(colors != null ? m : Own(m, 1, paints, trim));
                    }
                    t = rest.ToArray();
                }
                if (t.Length == 0) continue;
                triangles.Add(t);
                materials.Add(m);
            }
            var box = p.mesh.bounds;
            p.mesh.subMeshCount = triangles.Count;
            for (int i = 0; i < triangles.Count; i++) p.mesh.SetTriangles(triangles[i], i, false);
            p.mesh.bounds = box;
            if (colors != null) p.mesh.colors = colors;
            p.show.sharedMaterials = materials.ToArray();
        }

        static bool Is(Patch? patch, Material m, Part p, int corner) =>
            patch != null && patch.Value.material == m.name && (p.colors == null || Same(patch.Value.color, p.colors[corner].gamma));

        /// <summary>Keeps the light and dark places of the old rim.</summary>
        Material Rim(Material m, int[] t, Color[] colors, Color rims, Dictionary<(Material, int), Material> paints)
        {
            if (colors == null) return Own(m, 2, paints, rims);
            float brightest = .001f;
            foreach (int i in t) brightest = Mathf.Max(brightest, colors[i].gamma.maxColorComponent);
            var done = new HashSet<int>();
            foreach (int i in t)
                if (done.Add(i)) colors[i] = (rims * (colors[i].gamma.maxColorComponent / brightest)).linear;
            return m;
        }

        /// <summary>What each finish does: metal, smoothness, clear lacquer, and how wavy the metal flakes are.</summary>
        static readonly (float metal, float smooth, float coat, float grain)[] Feel =
            { default, (0, .86f, 1, 0), (.62f, .66f, 1, .02f), (.3f, .78f, 1, .008f), (0, .3f, 0, 0), (1, .95f, 0, 0) };

        /// <summary>A copy of a material for this vehicle only. kind: 0 paint, 1 trim, 2 rims, 3 neon.</summary>
        Material Own(Material stock, int kind, Dictionary<(Material, int), Material> made, Color? color)
        {
            if (made.TryGetValue((stock, kind), out var m)) return m;
            m = made[(stock, kind)] = Keep(new Material(stock));
            bool finish = m.shader.name == "Sheru/Finish";
            if (kind == 3)
            {
                m.SetColor("_BaseColor", color.Value * .5f);
                m.SetColor("_EmissionColor", color.Value.linear * 2.4f);
                return m;
            }
            if (color != null && !finish) m.SetColor("_BaseColor", color.Value);         // models with a picture are tinted
            if (kind != 0) return m;
            // Gold paint with a new colour would look like steel, so a new colour is lacquer unless he chose something else
            int style = Look.finish > 0 ? Look.finish : color != null ? 1 : 0;
            if (style == 0) return m;
            var feel = Feel[Mathf.Clamp(style, 1, Feel.Length - 1)];
            m.SetFloat("_Metallic", feel.metal);
            m.SetFloat("_Smoothness", feel.smooth);
            if (!finish) return m;
            m.SetFloat("_Coat", feel.coat);
            m.SetFloat("_Grain", feel.grain);
            if (!m.IsKeywordEnabled("_DETAIL")) return m;
            // Here a picture says what is metal. A picture of one colour takes its place, and panel lines stay.
            var flat = Keep(new Texture2D(1, 1, TextureFormat.RGBA32, false, true));
            flat.SetPixel(0, 0, new Color(feel.metal, 1, 0, feel.smooth));
            flat.Apply(false, true);
            m.SetTexture("_MaskMap", flat);
            m.SetFloat("_Contrast", 1);
            m.SetFloat("_Middle", .5f);
            m.SetFloat("_Goal", .5f);
            return m;
        }

        T Keep<T>(T thing) where T : Object
        {
            mine.Add(thing);
            return thing;
        }

        // ------------------------------------------------ wheels

        void Rims()
        {
            Material metal = null;
            var added = new List<Renderer>();
            foreach (var p in parts)
            {
                if (!p.wheel || p.level != 0) continue;
                // Measured next to the wheel, not on it, because the wheel turns
                var home = p.filter.transform.parent;
                var way = home.worldToLocalMatrix * p.filter.transform.localToWorldMatrix;
                var v = p.mesh.vertices;
                var all = new Bounds();
                bool any = false;
                foreach (var t in p.triangles)
                    foreach (int i in t)
                    {
                        var at = way.MultiplyPoint3x4(v[i]);
                        if (any) all.Encapsulate(at);
                        else all = new Bounds(at, Vector3.zero);
                        any = true;
                    }
                float radius = 0, inner = float.MaxValue, outer = float.MinValue;
                for (int s = 0; s < p.triangles.Length && s < p.stock.Length; s++)
                {
                    if (!IsPaint(p.stock[s])) continue;
                    metal ??= p.stock[s];
                    foreach (int i in p.triangles[s])
                    {
                        var at = way.MultiplyPoint3x4(v[i]) - all.center;
                        radius = Mathf.Max(radius, new Vector2(at.y, at.z).magnitude);
                        inner = Mathf.Min(inner, at.x);
                        outer = Mathf.Max(outer, at.x);
                    }
                }
                if (metal == null || radius < .05f) continue;
                radius = Mathf.Min(radius, all.extents.y * .86f);
                float side = transform.InverseTransformPoint(home.TransformPoint(all.center)).x;
                var paint = RimMaterial(metal);
                if (Mathf.Abs(side) < .15f)                      // a bike shows both sides
                {
                    float half = Mathf.Min(all.extents.x, .09f);
                    added.Add(Rim(home, all.center, 1, half, radius, paint, p.show.gameObject.layer));
                    added.Add(Rim(home, all.center, -1, half, radius, paint, p.show.gameObject.layer));
                }
                else
                {
                    // Its front is where the old rim's front was
                    float front = side > 0 ? outer : -inner;
                    front = Mathf.Clamp(front, all.extents.x * .6f, all.extents.x);
                    added.Add(Rim(home, all.center, side > 0 ? 1 : -1, front, radius, paint, p.show.gameObject.layer));
                }
            }
            if (levels == null || added.Count == 0) return;
            var with = (LOD[])levels.Clone();
            for (int i = 0; i < with.Length && i < 2; i++)
            {
                var all = new List<Renderer>(with[i].renderers);
                all.AddRange(added);
                with[i].renderers = all.ToArray();
            }
            group.SetLODs(with);
        }

        Material rimMaterial;

        Material RimMaterial(Material old)
        {
            if (rimMaterial != null && mine.Contains(rimMaterial)) return rimMaterial;
            var m = rimMaterial = Keep(new Material(old));
            bool chosen = Read(Look.rims, out var c);
            if (!chosen) c = new Color(.78f, .79f, .81f);
            // The rims share one white mesh, so their colour comes from the material
            if (m.shader.name == "Sheru/Finish")
            {
                m.DisableKeyword("_DETAIL");
                m.SetFloat("_UseDetail", 0);
                var dot = Keep(new Texture2D(1, 1, TextureFormat.RGBA32, false));
                dot.SetPixel(0, 0, c);
                dot.Apply(false, true);
                m.SetTexture("_BaseMap", dot);
                m.SetFloat("_Coat", .6f);
            }
            else m.SetColor("_BaseColor", c);
            bool bright = c.maxColorComponent > .35f;
            m.SetFloat("_Metallic", bright ? .9f : .3f);         // black metal would only mirror the sky
            m.SetFloat("_Smoothness", .74f);
            return m;
        }

        Renderer Rim(Transform home, Vector3 at, int side, float front, float radius, Material material, int layer)
        {
            var o = Keep(new GameObject("Tuned rim") { layer = layer });
            o.transform.SetParent(home, false);
            o.transform.localPosition = at;
            o.transform.localRotation = side > 0 ? Quaternion.identity : Quaternion.Euler(0, 180, 0);
            o.transform.localScale = new Vector3(front, radius, radius);
            o.AddComponent<MeshFilter>().sharedMesh = WheelShapes.Get(Look.wheel);
            var r = o.AddComponent<MeshRenderer>();
            r.sharedMaterial = material;
            return r;
        }

        // ------------------------------------------------ neon

        void Neon(Color color)
        {
            var spark = Game.Instance != null ? Game.Instance.world.sparkMaterial : null;
            if (spark == null) return;
            var size = Size();
            var glow = Keep(new Material(spark));
            glow.SetColor("_Color", new Color(color.r, color.g, color.b, size.extents.x < .6f ? .55f : .85f));
            // One soft patch of light on the road, larger than the car
            var road = Keep(new Mesh { name = "Neon on the road" });
            float x = size.extents.x * 1.95f, z = size.extents.z * 1.42f, y = .06f;
            road.vertices = new[] { new Vector3(-x, y, -z), new Vector3(-x, y, z), new Vector3(x, y, z), new Vector3(x, y, -z) };
            road.uv = new[] { Vector2.zero, Vector2.up, Vector2.one, Vector2.right };
            road.colors = new[] { Color.white, Color.white, Color.white, Color.white };
            road.triangles = new[] { 0, 1, 2, 0, 2, 3 };
            Light("Neon on the road", road, glow, size.center);
            if (size.extents.x < .6f) return;                    // a bike has no sills
            var tubes = Keep(new Mesh { name = "Neon tubes" });
            var v = new List<Vector3>();
            var t = new List<int>();
            void Tube(Vector3 a, Vector3 b, Vector3 across)
            {
                foreach (var w in new[] { across, Vector3.up * .014f })
                {
                    int s = v.Count;
                    v.AddRange(new[] { a - w, a + w, b + w, b - w });
                    t.AddRange(new[] { s, s + 1, s + 2, s, s + 2, s + 3 });
                }
            }
            float sill = size.extents.x * .9f, length = size.extents.z * .42f, low = .17f, end = size.extents.z * .93f;
            Tube(new Vector3(sill, low, -length), new Vector3(sill, low, length), Vector3.right * .014f);
            Tube(new Vector3(-sill, low, -length), new Vector3(-sill, low, length), Vector3.right * .014f);
            Tube(new Vector3(-sill * .7f, low, -end), new Vector3(sill * .7f, low, -end), Vector3.forward * .014f);
            tubes.SetVertices(v);
            tubes.SetTriangles(t, 0);
            var uv = new Vector2[v.Count];
            var white = new Color[v.Count];
            for (int i = 0; i < uv.Length; i++)
            {
                uv[i] = Vector2.one / 2;                         // the middle of the glow: bright everywhere
                white[i] = Color.white;
            }
            tubes.uv = uv;
            tubes.colors = white;
            Light("Neon tubes", tubes, glow, size.center);
        }

        void Light(string name, Mesh mesh, Material material, Vector3 middle)
        {
            var o = Keep(new GameObject(name) { layer = gameObject.layer });
            o.transform.SetParent(transform, false);
            o.transform.localPosition = new Vector3(middle.x, 0, middle.z);
            mesh.RecalculateBounds();
            mesh.UploadMeshData(true);                           // crashes bend every mesh they can read, and this one must stay flat
            o.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = o.AddComponent<MeshRenderer>();
            r.sharedMaterial = material;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
        }

        /// <summary>How big it is, seen by itself, so it does not matter which way it stands.</summary>
        Bounds Size()
        {
            var all = new Bounds();
            bool any = false;
            foreach (var p in parts)
            {
                if (p.level != 0) continue;
                var way = transform.worldToLocalMatrix * p.filter.transform.localToWorldMatrix;
                var b = p.mesh.bounds;
                for (int i = 0; i < 8; i++)
                {
                    var at = way.MultiplyPoint3x4(b.center + Vector3.Scale(b.extents, new Vector3((i & 1) * 2 - 1, (i & 2) - 1, (i & 4) / 2 - 1)));
                    if (any) all.Encapsulate(at);
                    else all = new Bounds(at, Vector3.zero);
                    any = true;
                }
            }
            return all;
        }

        void OnDestroy()
        {
            foreach (var o in mine) if (o != null) Destroy(o);
            foreach (var o in copies) if (o != null) Destroy(o);
        }
    }
}
