using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>All buildings of the towns as data, from Resources/City/island_lots.bytes. Safe to ask from other threads after Load.</summary>
    public static class IslandLots
    {
        public const int House = 0, Shops = 1, Flats = 2, Tower = 3, Warehouse = 4, Hut = 5, Office = 6;
        public const float Bin = 64;

        public struct Lot
        {
            public float x, z, w, d, h, floor, foot;       // floor: the ground floor. foot: how deep the walls go
            public Vector2 right, front;
            public float yaw;
            public int style, colour, own;                  // own: a fixed random number of this building
            public float Reach => Mathf.Sqrt(w * w + d * d) * .5f;
        }

        public static Lot[] All { get; private set; } = new Lot[0];
        static readonly Dictionary<long, List<int>> bins = new Dictionary<long, List<int>>();
        static readonly Dictionary<long, List<int>> siteBins = new Dictionary<long, List<int>>();
        // Read by plant workers. The extra depth is only on the +Z (entrance) side.
        struct Forecourt
        {
            public float x, z, sin, cos, halfWidth, halfDepth;
        }
        static Forecourt[] forecourts;
        static bool loaded;

        static long Key(int x, int z) => ((long)x << 32) ^ (uint)z;
        static int Cell(float v) => Mathf.FloorToInt(v / Bin);

        // Distances from the front edge to the pavement, rounded up. Most
        // roadside sites have a 5 m setback. A waterside place keeps its landing.
        // Tools/island/check_places.py checks the same aprons against ordinary lots.
        static float Approach(string name)
        {
            switch (name)
            {
                case "capital_stadium": return 14;
                case "crown_station":
                case "mark_crown_tower":
                case "airport_terminal": return 9;
                case "airport_private_hangar": return 20; // apron begins at z=222
                case "mark_airport_tower": return 53;
                case "airport_cargo":
                case "airport_fire_station":
                case "airport_flight_school":
                case "airport_vip_lounge": return 64;
                case "port_gantry": return 81;
                default: return 6;
            }
        }

        /// <summary>On the main thread, once. IslandData comes first.</summary>
        public static void Load()
        {
            if (loaded) return;
            loaded = true;
            IslandData.Load();
            var sites = IslandData.Sites;
            forecourts = new Forecourt[sites.Length];
            for (int i = 0; i < sites.Length; i++)
            {
                var site = sites[i];
                float angle = site.turn * Mathf.Deg2Rad, sin = Mathf.Sin(angle), cos = Mathf.Cos(angle);
                float shift = Approach(site.name) * .5f;
                var court = new Forecourt
                {
                    x = site.x + shift * sin, z = site.z + shift * cos, sin = sin, cos = cos,
                    halfWidth = site.wide * .5f, halfDepth = site.deep * .5f + shift
                };
                forecourts[i] = court;
                // Include diagonal corners and overhanging leaves across bin boundaries.
                float reach = Mathf.Sqrt(court.halfWidth * court.halfWidth + court.halfDepth * court.halfDepth);
                Fill(siteBins, i, court.x, court.z, reach + 8);
            }
            var file = Resources.Load<TextAsset>("City/island_lots");
            if (file == null) { Debug.LogError("ISLAND: Resources/City/island_lots.bytes is missing"); return; }
            var bytes = file.bytes;
            int count = System.BitConverter.ToInt32(bytes, 0);
            var list = new List<Lot>(count);
            for (int i = 0, at = 4; i < count && at + 32 <= bytes.Length; i++, at += 32)
            {
                var l = new Lot
                {
                    x = System.BitConverter.ToSingle(bytes, at), z = System.BitConverter.ToSingle(bytes, at + 4),
                    yaw = System.BitConverter.ToSingle(bytes, at + 8), w = System.BitConverter.ToSingle(bytes, at + 12),
                    d = System.BitConverter.ToSingle(bytes, at + 16), h = System.BitConverter.ToSingle(bytes, at + 20),
                    style = System.BitConverter.ToInt32(bytes, at + 24), colour = System.BitConverter.ToInt32(bytes, at + 28) & 7
                };
                if (l.style < 0 || l.style > Office || l.w < 2 || l.d < 2 || l.h < 2) continue;
                float a = l.yaw * Mathf.Deg2Rad;
                l.front = new Vector2(Mathf.Sin(a), Mathf.Cos(a));
                l.right = new Vector2(l.front.y, -l.front.x);
                l.own = (int)(((uint)i * 2654435761u) >> 8);
                if (HitsSite(l)) continue;
                // It stands level with its highest corner, so no earth comes through a door, but on a slope it digs in a little
                float low = float.MaxValue, high = float.MinValue;
                for (int c = 0; c < 4; c++)
                {
                    var p = new Vector2(l.x, l.z) + l.right * (l.w * ((c & 1) - .5f)) + l.front * (l.d * ((c >> 1) - .5f));
                    float y = IslandData.Height(p.x, p.y);
                    low = Mathf.Min(low, y);
                    high = Mathf.Max(high, y);
                }
                if (high < World.SeaLevel) continue;
                l.floor = Mathf.Min(high, low + 1.4f) + .12f;
                l.foot = low - 1.5f;
                Fill(bins, list.Count, l.x, l.z, l.Reach);
                list.Add(l);
            }
            All = list.ToArray();
            Resources.UnloadAsset(file);
        }

        static void Fill(Dictionary<long, List<int>> into, int index, float x, float z, float reach)
        {
            for (int a = Cell(x - reach); a <= Cell(x + reach); a++)
                for (int b = Cell(z - reach); b <= Cell(z + reach); b++)
                {
                    if (!into.TryGetValue(Key(a, b), out var l)) into.Add(Key(a, b), l = new List<int>());
                    l.Add(index);
                }
        }

        /// <summary>The buildings that touch this square of 64 m. Null if there are none.</summary>
        public static List<int> In(int x, int z) => bins.TryGetValue(Key(x, z), out var l) ? l : null;

        static bool HitsSite(in Lot l)
        {
            foreach (var s in IslandData.Sites)
            {
                float reach = Mathf.Sqrt(s.wide * s.wide + s.deep * s.deep) * .5f + l.Reach, dx = l.x - s.x, dz = l.z - s.z;
                if (dx * dx + dz * dz > reach * reach) continue;
                float a = s.turn * Mathf.Deg2Rad;
                Vector2 front = new Vector2(Mathf.Sin(a), Mathf.Cos(a)), right = new Vector2(front.y, -front.x), way = new Vector2(dx, dz);
                bool apart = false;
                for (int i = 0; i < 4 && !apart; i++)
                {
                    var axis = i == 0 ? front : i == 1 ? right : i == 2 ? l.front : l.right;
                    float mine = (Mathf.Abs(Vector2.Dot(l.right, axis)) * l.w + Mathf.Abs(Vector2.Dot(l.front, axis)) * l.d) * .5f;
                    float its = (Mathf.Abs(Vector2.Dot(right, axis)) * s.wide + Mathf.Abs(Vector2.Dot(front, axis)) * s.deep) * .5f;
                    apart = Mathf.Abs(Vector2.Dot(way, axis)) > mine + its;
                }
                if (!apart) return true;
            }
            return false;
        }

        /// <summary>A building or a place for one of the special buildings is here, or nearer than gap.</summary>
        public static bool Taken(float x, float z, float gap)
        {
            // Bins hold what touches them. A gap over the border is looked up too
            for (int a = Cell(x - gap); a <= Cell(x + gap); a++)
                for (int b = Cell(z - gap); b <= Cell(z + gap); b++)
                {
                    if (bins.TryGetValue(Key(a, b), out var l))
                        foreach (int i in l)
                        {
                            ref var t = ref All[i];
                            float dx = x - t.x, dz = z - t.z;
                            if (Mathf.Abs(dx * t.right.x + dz * t.right.y) < t.w * .5f + gap && Mathf.Abs(dx * t.front.x + dz * t.front.y) < t.d * .5f + gap) return true;
                        }
                    if (siteBins.TryGetValue(Key(a, b), out var s))
                        foreach (int i in s)
                        {
                            ref var t = ref forecourts[i];
                            float dx = x - t.x, dz = z - t.z;
                            // The tree crown can be much wider than the trunk. Grass
                            // cards and boulders also reach beyond their sample point.
                            float margin = gap >= 2 ? Mathf.Max(gap, 5.5f) : gap >= 1 ? 2.2f : 1.1f;
                            if (Mathf.Abs(dx * t.cos - dz * t.sin) < t.halfWidth + margin &&
                                Mathf.Abs(dx * t.sin + dz * t.cos) < t.halfDepth + margin) return true;
                        }
                }
            return false;
        }
    }

    /// <summary>
    /// Builds the buildings of the towns into lists for one mesh. It works on any thread. UVs are the ones of the city's facade
    /// material: one repeat is one window, the second set is glass family and edge, and a number that lights rooms at night.
    /// </summary>
    public sealed class IslandTownShapes
    {
        public readonly List<Vector3> points = new List<Vector3>(8192), normals = new List<Vector3>(8192);
        public readonly List<Vector4> tangents = new List<Vector4>(8192);
        public readonly List<Color> colours = new List<Color>(8192);
        public readonly List<Vector2> uv = new List<Vector2>(8192), uv2 = new List<Vector2>(8192);
        public readonly List<int> triangles = new List<int>(16384);

        static readonly Vector2 Bare = new Vector2(.5f, .941f);          // a light place without a window in the facade picture
        // Painted plaster of the coast. The first eight are close to the city's own tints
        static readonly Color[] Walls = Linear("EEDBC7", "E9C98F", "F3E9D0", "A9CBC9", "BFD3B8", "DDA08E", "E6B486", "A9BFD0");
        static readonly Color[] Trims = Linear("B5574A", "3F7F86", "C98B2E", "356A9A", "8C4C86", "4F8B57", "C2683A", "7A5A46");
        static readonly Color[] Roofs = Linear("B4583B", "A34B34", "C06A45", "8E4A38", "B9714E", "9C5A44", "7D4436", "AE5F3C");
        static readonly Color[] Sheets = Linear("8FA3A8", "6D8791", "A89C8B", "7F8F7A", "9A6A55", "B3B7B5", "65788A", "8B8478");
        static readonly Color[] Thatch = Linear("A98C5A", "9A7C4C", "B59A68", "8D744A", "A5885C", "BBA06C", "93794E", "AC9160");
        static readonly Color[] Glass = Linear("9CC4D6", "D9CBB4", "B9D3DC", "8FB2C4", "E4D6BE", "A9BCC8", "C7D6D2", "9FAEBB");
        static readonly Color Stone = Of("B9B0A2"), Dark = Of("4A4844"), White = Of("F4F0E6"), Tank = Of("2B2D30"), Wood = Of("6E4A2E"), Steel = Of("8E9698");

        static Color Of(string hex) => new Color(Hex(hex, 0), Hex(hex, 2), Hex(hex, 4), 1);
        static float Hex(string s, int at) => Mathf.Pow(System.Convert.ToInt32(s.Substring(at, 2), 16) / 255f, 2.2f);
        static Color[] Linear(params string[] hex) => System.Array.ConvertAll(hex, Of);
        static Color Times(Color c, float f) => new Color(c.r * f, c.g * f, c.b * f, c.a);

        Vector3 centre, right, front;
        float seed;
        int own;

        public void Clear()
        {
            points.Clear(); normals.Clear(); tangents.Clear(); colours.Clear(); uv.Clear(); uv2.Clear(); triangles.Clear();
        }

        float Chance(int i) => ((own >> 2) * 7919 + i * 104729 & 1023) / 1023f;
        Vector3 At(float x, float y, float z) => new Vector3(centre.x + right.x * x + front.x * z, y, centre.z + right.z * x + front.z * z);

        // a and b below, c and d above them, clockwise from outside
        void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Color paint, Vector2 from, Vector2 to, int glass = 0)
        {
            var n = Vector3.Cross(b - a, c - a);
            if (n.sqrMagnitude < 1e-8f) n = Vector3.Cross(c - a, d - a);
            n.Normalize();
            var t = (b - a).sqrMagnitude > 1e-6f ? (b - a).normalized : (c - d).normalized;
            int k = points.Count;
            points.Add(a); points.Add(b); points.Add(c); points.Add(d);
            uv.Add(from); uv.Add(new Vector2(to.x, from.y)); uv.Add(to); uv.Add(new Vector2(from.x, to.y));
            for (int i = 0; i < 4; i++)
            {
                normals.Add(n);
                tangents.Add(new Vector4(t.x, t.y, t.z, 1));
                colours.Add(paint);
                uv2.Add(new Vector2(glass * 2 + (glass > 0 && (i == 1 || i == 2) ? 1 : 0), seed));
            }
            triangles.Add(k); triangles.Add(k + 1); triangles.Add(k + 2);
            if ((c - d).sqrMagnitude > 1e-6f) { triangles.Add(k); triangles.Add(k + 2); triangles.Add(k + 3); }
        }

        void Plain(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Color paint) => Quad(a, b, c, d, paint, Bare, Bare);

        /// Four walls and, if wanted, a lid and a floor. x and z are the middle. bays 0: no windows.
        void Box(float x, float z, float w, float d, float low, float high, Color paint, bool windows = false, bool lid = true, bool under = false, int glass = 0, float bay = 3.4f)
        {
            float a = x - w * .5f, b = x + w * .5f, c = z - d * .5f, e = z + d * .5f;
            float floors = windows ? Mathf.Max(1, Mathf.Round((high - low) / 3.35f)) : 0;
            void Side(float x0, float z0, float x1, float z1, float wide)
            {
                if (windows) Quad(At(x0, low, z0), At(x1, low, z1), At(x1, high, z1), At(x0, high, z0), paint, Vector2.zero, new Vector2(Mathf.Max(1, Mathf.Round(wide / bay)), floors), glass);
                else Plain(At(x0, low, z0), At(x1, low, z1), At(x1, high, z1), At(x0, high, z0), paint);
            }
            Side(a, c, a, e, d);
            Side(a, e, b, e, w);
            Side(b, e, b, c, d);
            Side(b, c, a, c, w);
            if (lid) Plain(At(a, high, c), At(a, high, e), At(b, high, e), At(b, high, c), paint);
            if (under) Plain(At(a, low, e), At(a, low, c), At(b, low, c), At(b, low, e), paint);
        }

        /// A low wall around a flat roof, seen from both sides.
        void Parapet(float x, float z, float w, float d, float y, float high, Color paint)
        {
            const float t = .22f;
            Box(x, z + d * .5f - t * .5f, w, t, y, y + high, paint);
            Box(x, z - d * .5f + t * .5f, w, t, y, y + high, paint);
            Box(x + w * .5f - t * .5f, z, t, d - 2 * t, y, y + high, paint);
            Box(x - w * .5f + t * .5f, z, t, d - 2 * t, y, y + high, paint);
        }

        /// A roof with four slopes. ridge 0: a pyramid, 1: a gable, its two ends are closed with walls.
        void Roof(float x, float z, float w, float d, float y, float rise, float over, float ridge, Color paint, Color wall, bool rich)
        {
            float a = w * .5f + over, b = d * .5f + over;
            bool along = w >= d;                                   // the ridge follows the longer side
            float half = Mathf.Lerp(Mathf.Abs(a - b), along ? a : b, ridge);
            float rx = along ? half : 0, rz = along ? 0 : half, top = y + rise;
            if (rich)
            {
                var edge = Times(paint, .62f);                      // the board under the tiles, with a shadow gap to the wall
                Box(x, z, a * 2, b * 2, y - .16f, y, edge, false, false, true);
            }
            Vector3 p = At(x - a, y, z - b), q = At(x - a, y, z + b), r = At(x + a, y, z + b), s = At(x + a, y, z - b);
            Vector3 m = along ? At(x - rx, top, z) : At(x, top, z - rz), n = along ? At(x + rx, top, z) : At(x, top, z + rz);
            var shade = Times(paint, .9f);
            if (along)
            {
                Plain(q, r, n, m, paint);
                Plain(s, p, m, n, paint);
                if (ridge < .98f) { Plain(p, q, m, m, shade); Plain(r, s, n, n, shade); }
                else { Plain(p, q, m, m, wall); Plain(r, s, n, n, wall); }
            }
            else
            {
                Plain(p, q, n, m, paint);
                Plain(r, s, m, n, paint);
                if (ridge < .98f) { Plain(q, r, n, n, shade); Plain(s, p, m, m, shade); }
                else { Plain(q, r, n, n, wall); Plain(s, p, m, m, wall); }
            }
            if (rich)                                              // ridge tiles
            {
                float lx = along ? rx * 2 + .2f : .26f, lz = along ? .26f : rz * 2 + .2f;
                Box(x, z, lx, lz, top - .09f, top + .09f, Times(paint, .75f));
            }
        }

        void Barrel(float x, float z, float y, float radius, float high, Color paint)
        {
            const int n = 7;
            for (int i = 0; i < n; i++)
            {
                float u = -i * 2 * Mathf.PI / n, v = -(i + 1) * 2 * Mathf.PI / n;
                Vector3 a = At(x + Mathf.Cos(u) * radius, y, z + Mathf.Sin(u) * radius), b = At(x + Mathf.Cos(v) * radius, y, z + Mathf.Sin(v) * radius);
                var up = Vector3.up * high;
                Plain(a, b, b + up, a + up, paint);
                var tip = At(x, y + high * 1.16f, z);
                Plain(a + up, b + up, tip, tip, Times(paint, 1.3f));
            }
        }

        void WaterTank(float x, float z, float y)
        {
            foreach (int s in Sides) Box(x + s * .5f, z, .12f, 1.1f, y, y + .7f, Steel);
            Barrel(x, z, y + .7f, .72f, 1.35f, Tank);
        }

        static readonly int[] Sides = { -1, 1 };

        void Door(float x, float z, float y, float wide, float high, Color paint)
        {
            Box(x, z, wide + .34f, .14f, y, y + high + .17f, White, false, false);
            Plain(At(x - wide * .5f, y, z + .08f), At(x + wide * .5f, y, z + .08f), At(x + wide * .5f, y + high, z + .08f), At(x - wide * .5f, y + high, z + .08f), paint);
        }

        /// Open towards the street: glass with frames that shines at night.
        void ShopWindow(float x, float z, float y, float wide, float high)
        {
            float n = Mathf.Max(1, Mathf.Round(wide / 2.6f));
            Quad(At(x - wide * .5f, y, z), At(x + wide * .5f, y, z), At(x + wide * .5f, y + high, z), At(x - wide * .5f, y + high, z), White, new Vector2(.06f, .19f), new Vector2(n - .06f, .86f));
        }

        void Awning(float x, float z, float y, float wide, float deep, Color paint)
        {
            int n = Mathf.Clamp(Mathf.RoundToInt(wide / 1.1f), 2, 6);
            for (int i = 0; i < n; i++)                             // striped cloth
            {
                float a = x - wide * .5f + wide * i / n, b = a + wide / n;
                var c = i % 2 == 0 ? paint : White;
                Plain(At(a, y - deep * .42f, z + deep), At(b, y - deep * .42f, z + deep), At(b, y, z), At(a, y, z), c);
                Plain(At(b, y - deep * .42f, z + deep), At(a, y - deep * .42f, z + deep), At(a, y, z), At(b, y, z), Times(c, .7f));
                Plain(At(a, y - deep * .42f - .2f, z + deep), At(b, y - deep * .42f - .2f, z + deep), At(b, y - deep * .42f, z + deep), At(a, y - deep * .42f, z + deep), Times(c, .92f));
            }
        }

        void Balcony(float x, float z, float y, float wide, float deep, Color rail)
        {
            Box(x, z + deep * .5f, wide, deep, y - .14f, y + .04f, White, false, true, true);
            Box(x, z + deep - .05f, wide, .08f, y + .16f, y + 1.02f, rail);
            foreach (int s in Sides) Box(x + s * (wide * .5f - .04f), z + deep * .5f, .08f, deep - .1f, y + .16f, y + 1.02f, rail);
        }

        void RoofThings(in IslandLots.Lot l, float y, float w, float d, Color wall)
        {
            float sx = Chance(1) < .5f ? 1 : -1, sz = Chance(2) < .3f ? 1 : -1;
            float hw = Mathf.Min(3.4f, w * .34f), hd = Mathf.Min(4.2f, d * .36f);
            float x = sx * (w * .5f - hw * .5f - .4f), z = sz * (d * .5f - hd * .5f - .4f);
            Box(x, z, hw, hd, y, y + 2.6f, wall, false, false);
            Box(x, z, hw + .5f, hd + .5f, y + 2.6f, y + 2.78f, White, false, true, true);
            if (sz < 0) Door(x, z + hd * .5f, y, .95f, 2, Wood);
            WaterTank(-sx * (w * .5f - 1.4f), z, y);
            if (w > 13) WaterTank(-sx * (w * .5f - 3.3f), z, y);
        }

        void Begin(in IslandLots.Lot l, Vector3 origin)
        {
            centre = new Vector3(l.x - origin.x, 0, l.z - origin.z);
            right = new Vector3(l.right.x, 0, l.right.y);
            front = new Vector3(l.front.x, 0, l.front.y);
            own = l.own;
            seed = own % 997 + 7;
        }

        /// <summary>One building with everything on it. Heights are world metres minus the origin.</summary>
        public void Near(in IslandLots.Lot l, Vector3 origin)
        {
            Begin(l, origin);
            float y = l.floor - origin.y, foot = l.foot - origin.y, w = l.w, d = l.d, top = y + l.h;
            var wall = Walls[l.colour];
            var trim = Trims[(l.colour + own) & 7];
            bool rows = l.style == IslandLots.Shops;
            Box(0, 0, w + (rows ? .1f : .5f), d + .5f, foot, y, Stone, false, true);
            switch (l.style)
            {
                case IslandLots.Shops: ShopRow(l, y, top, wall, trim); break;
                case IslandLots.Flats: Block(l, y, top, wall, trim); break;
                case IslandLots.Tower:
                case IslandLots.Office: Skyscraper(l, y, top, trim); break;
                case IslandLots.Warehouse: Shed(l, y, top); break;
                case IslandLots.Hut: VillageHut(l, y, top, wall); break;
                default: Home(l, y, top, wall, trim); break;
            }
        }

        void Home(in IslandLots.Lot l, float y, float top, Color wall, Color trim)
        {
            float w = l.w, d = l.d, high = top - y;
            bool two = high > 5.4f, tiled = Chance(3) < .62f;
            float eaves = tiled ? top - Mathf.Min(2.4f, high * .3f) : top, storey = two ? (eaves - y) * .5f : eaves - y;
            float porch = Mathf.Min(2.2f, d * .22f), side = Chance(4) < .5f ? 1 : -1;
            float body = d - porch, bz = -porch * .5f, face = bz + body * .5f;
            if (two && !tiled && Chance(5) < .55f)
            {
                // The upper floor is smaller, with a terrace beside it
                float uw = w * .62f, ux = side * (w - uw) * .5f;
                Box(0, bz, w, body, y, y + storey, wall, true);
                Box(0, bz, w + .3f, body + .3f, y + storey, y + storey + .2f, White, false, true, true);
                Parapet(0, bz, w + .1f, body + .1f, y + storey + .2f, .8f, wall);
                Box(ux, bz, uw, body, y + storey + .2f, top, Times(wall, .94f), true, false);
                Box(ux, bz, uw + .7f, body + .7f, top, top + .2f, White, false, true, true);
                WaterTank(ux, bz - body * .25f, top + .2f);
            }
            else
            {
                Box(0, bz, w, body, y, eaves, wall, true, !tiled);
                if (two) Box(0, bz, w + .22f, body + .22f, y + storey - .1f, y + storey + .12f, White, false, true, true);
                if (tiled) Roof(0, bz, w, body, eaves, top - eaves, .75f, Chance(6) < .35f ? 1 : .15f, Roofs[(l.colour * 3 + own) & 7], wall, true);
                else
                {
                    Box(0, bz, w + .5f, body + .5f, eaves, eaves + .18f, White, false, true, true);
                    Parapet(0, bz, w + .1f, body + .1f, eaves + .18f, .85f, wall);
                    RoofThings(l, eaves + .18f, w, body, wall);
                }
            }
            // Porch with pillars, a step and the door
            float pw = Mathf.Min(w * .55f, 5.2f), px = side * (w - pw) * .28f, roof = y + Mathf.Min(storey - .15f, 2.95f);
            foreach (int s in Sides)
            {
                Box(px + s * (pw * .5f - .22f), face + porch - .25f, .26f, .26f, y, roof, White, false, false);
                Box(px + s * (pw * .5f - .22f), face + porch - .25f, .42f, .42f, y, y + .5f, trim);
            }
            if (two) Balcony(px, face, roof + .14f, pw, porch, trim);
            else Box(px, face + porch * .5f, pw + .3f, porch + .3f, roof, roof + .16f, White, false, true, true);
            Box(px, face + porch + .35f, Mathf.Min(pw, 2.4f), .7f, y - .9f, y - .14f, Stone);
            Door(px, face + .02f, y, 1.05f, 2.15f, trim);
        }

        void ShopRow(in IslandLots.Lot l, float y, float top, Color wall, Color trim)
        {
            float w = l.w, d = l.d, face = d * .5f, floor = Mathf.Min(3.7f, top - y);
            int n = Mathf.Clamp(Mathf.RoundToInt(w / 5), 1, 8);
            float unit = w / n;
            Box(0, 0, w, d, y, y + floor, Times(wall, .92f), false, true);
            if (top - y > 5)
            {
                Box(0, 0, w, d - .02f, y + floor, top, wall, true);
                Box(0, .1f, w + .12f, d + .3f, y + floor - .08f, y + floor + .14f, White, false, true, true);
            }
            Box(0, 0, w + .1f, d + .1f, top, top + .2f, White, false, true, true);
            Parapet(0, 0, w, d, top + .2f, .75f, Times(wall, .95f));
            for (int i = 0; i < n; i++)
            {
                float x = -w * .5f + (i + .5f) * unit;
                var own2 = Trims[(l.colour + own + i * 3) & 7];
                bool shut = Chance(20 + i) < .16f;
                if (shut) Plain(At(x - unit * .42f, y, face + .03f), At(x + unit * .42f, y, face + .03f), At(x + unit * .42f, y + 2.6f, face + .03f), At(x - unit * .42f, y + 2.6f, face + .03f), Steel);
                else ShopWindow(x, face + .03f, y + .05f, unit * .84f, 2.55f);
                Box(x + unit * .5f - .01f, face + .08f, .3f, .2f, y, y + floor - .1f, White, false, false);
                Box(x, face + .12f, unit * .88f, .16f, y + 2.72f, y + 3.45f, own2);             // the name board
                if (Chance(30 + i) < .7f) Awning(x, face + .2f, y + 2.7f, unit * .86f, 1.35f, own2);
            }
            if (top - y > 6 && w > 9) Balcony(w * (Chance(7) - .5f) * .5f, d * .5f, y + floor + .2f, Mathf.Min(w * .4f, 5), 1.1f, trim);
            RoofThings(l, top + .2f, w, d, wall);
        }

        void Block(in IslandLots.Lot l, float y, float top, Color wall, Color trim)
        {
            float w = l.w, d = l.d, ground = Mathf.Min(3.6f, (top - y) * .4f);
            int floors = Mathf.Max(1, Mathf.RoundToInt((top - y - ground) / 3.35f));
            float storey = (top - y - ground) / floors;
            Box(0, 0, w, d, y, y + ground, Times(wall, .74f), true, false);
            Box(0, 0, w + .3f, d + .3f, y + ground - .1f, y + ground + .14f, White, false, true, true);
            Box(0, 0, w, d, y + ground, top, wall, true, false);
            // Two bands of another colour go up the front, with the balconies between them
            float bw = Mathf.Min(4.6f, w * .3f), bx = w * .5f - bw * .5f - w * .06f;
            foreach (int s in Sides)
            {
                Box(s * (bx + bw * .5f + .2f), d * .5f, .4f, .5f, y + ground, top + .9f, trim, false, true);
                for (int i = 0; i < floors && i < 12; i++) Balcony(s * bx, d * .5f, y + ground + i * storey + .06f, bw, 1.25f, i % 2 == 0 ? White : Times(wall, 1.05f));
            }
            for (int i = 1; i < floors && i < 12; i += 2) Box(0, -d * .5f, w * .7f, .5f, y + ground + i * storey - .1f, y + ground + i * storey + .06f, White, false, true, true);
            Box(0, 0, w + .4f, d + .4f, top, top + .2f, White, false, true, true);
            Parapet(0, 0, w, d, top + .2f, .95f, wall);
            Box(0, d * .5f + .9f, 3.6f, 1.8f, y + 2.7f, y + 2.9f, trim, false, true, true);
            Door(0, d * .5f + .02f, y, 1.8f, 2.3f, Dark);
            RoofThings(l, top + .2f, w, d, wall);
        }

        // Window family of the city's facades: 1 to 3 are glass fronts, 0 is stone with windows
        int Family(in IslandLots.Lot l) => l.h < 15 ? 0 : l.style == IslandLots.Office ? (own % 4 == 3 ? 3 : 1) : l.h > 145 ? 2 : l.h > 115 ? 3 : 1 + own % 3;

        void Skyscraper(in IslandLots.Lot l, float y, float top, Color trim)
        {
            float w = l.w, d = l.d, high = top - y;
            var skin = Glass[l.colour];
            int glass = Family(l);
            float lobby = Mathf.Min(high > 60 ? 7.4f : 4.4f, high * .3f);
            Box(0, 0, w * .94f, d * .94f, y, y + lobby, Times(skin, .8f), true, false, false, 0, 4.4f);
            for (int i = 0; i < 4; i++) Box(((i & 1) - .5f) * (w - .9f), ((i >> 1) - .5f) * (d - .9f), .9f, .9f, y, y + lobby, Stone, false, false);
            Box(0, 0, w + .3f, d + .3f, y + lobby, y + lobby + .5f, White, false, true, true);
            Box(0, d * .5f + 1.5f, Mathf.Min(9, w * .4f), 3.2f, y + 3.5f, y + 3.8f, trim, false, true, true);
            float at = y + lobby + .5f;
            int tiers = high > 120 ? 4 : high > 60 ? 3 : high > 28 ? 2 : 1;
            float size = 1, slip = (own & 1) == 0 ? .1f : .06f, left = top - at;
            for (int i = 0; i < tiers; i++)
            {
                float next = i == tiers - 1 ? top : at + left * (i == 0 ? .52f : .5f);
                left -= next - at;
                float tw = w * size, td = d * (i > 0 && own % 5 == 1 ? size * .9f : size);
                Box(0, 0, tw, td, at, next - .5f, Times(skin, 1 - .05f * i), true, false, false, glass);
                Box(0, 0, tw + .35f, td + .35f, next - .5f, next, i == tiers - 1 ? White : Stone, false, true, true);
                if (own % 3 != 0)                                   // ribs that throw a shadow on the glass
                {
                    int ribs = Mathf.Clamp(Mathf.RoundToInt(tw / 7), 2, 5);
                    for (int k = 0; k <= ribs; k++)
                    {
                        float x = -tw * .5f + tw * k / ribs;
                        foreach (int s in Sides) Box(x, s * (td * .5f + .12f), .5f, .5f, at, next - .5f, White, false, false);
                    }
                }
                at = next;
                size -= slip + .05f * (own >> 3 & 1);
            }
            size += slip;
            float rw = w * size, rd = d * size;
            Parapet(0, 0, rw * .96f, rd * .96f, top, 1.3f, Stone);
            Box(rw * .12f, -rd * .1f, rw * .42f, rd * .36f, top, top + 3.1f, Steel);
            Box(-rw * .24f, rd * .18f, rw * .2f, rd * .24f, top, top + 1.9f, Dark);
            if (high > 90)
            {
                if (own % 3 == 1) Box(0, 0, .5f, .5f, top + 3, top + 3 + high * .12f, Steel);
                float light = own % 3 == 1 ? top + 3 + high * .12f : top + 3.1f;
                Box(own % 3 == 1 ? 0 : rw * .12f, own % 3 == 1 ? 0 : -rd * .1f, .9f, .9f, light, light + .9f, new Color(1, .02f, .01f, 0));     // alpha 0: the red light on top
            }
        }

        void Shed(in IslandLots.Lot l, float y, float top)
        {
            float w = l.w, d = l.d, rise = Mathf.Min(3.4f, (top - y) * .28f), eaves = top - rise;
            var sheet = Sheets[l.colour];
            var roof = Times(Sheets[(l.colour + 3) & 7], .9f);
            Box(0, 0, w, d, y, y + 1.3f, Stone, false, false);
            Box(0, 0, w - .06f, d - .06f, y + 1.3f, eaves - 1.7f, sheet, false, false);
            Box(0, 0, w - .06f, d - .06f, eaves - 1.7f, eaves, Times(sheet, .95f), true, false, false, 0, 2.6f);
            bool along = w >= d;
            Roof(0, 0, w, d, eaves, rise, .5f, 1, roof, Times(sheet, .9f), true);
            // Frame posts outside, the ventilator on the ridge, the roller gates
            int posts = Mathf.Clamp(Mathf.RoundToInt((along ? w : d) / 7), 2, 7);
            for (int i = 0; i <= posts; i++)
                foreach (int s in Sides)
                {
                    float u = ((float)i / posts - .5f) * ((along ? w : d) - .3f), v = s * ((along ? d : w) * .5f + .06f);
                    if (along) Box(u, v, .3f, .3f, y, eaves, Steel, false, false);
                    else Box(v, u, .3f, .3f, y, eaves, Steel, false, false);
                }
            Box(0, 0, along ? w * .6f : 1.6f, along ? 1.6f : d * .6f, top - .3f, top + .7f, Steel, false, false);
            Box(0, 0, along ? w * .62f : 2.1f, along ? 2.1f : d * .62f, top + .7f, top + .85f, roof, false, true, true);
            int gates = Mathf.Clamp(Mathf.RoundToInt(w / 14), 1, 3);
            float high = Mathf.Min(4.6f, eaves - y - 1.9f);
            for (int i = 0; i < gates && high > 2; i++)
            {
                float x = ((i + .5f) / gates - .5f) * w;
                Box(x, d * .5f + .03f, 4.9f, .3f, y, y + high + .25f, Trims[(own + i) & 7], false, true);
                for (int k = 0; k < 4; k++)
                    Plain(At(x - 2.2f, y + high * k / 4, d * .5f + .2f), At(x + 2.2f, y + high * k / 4, d * .5f + .2f), At(x + 2.2f, y + high * (k + 1) / 4, d * .5f + .23f), At(x - 2.2f, y + high * (k + 1) / 4, d * .5f + .23f), Times(Steel, k % 2 == 0 ? 1 : .88f));
                Box(x, d * .5f + .9f, 5.6f, 1.8f, y + high + .3f, y + high + .42f, roof, false, true, true);
            }
        }

        void VillageHut(in IslandLots.Lot l, float y, float top, Color wall)
        {
            float w = l.w, d = l.d, eaves = y + Mathf.Min(2.35f, (top - y) * .52f), porch = Mathf.Min(1.5f, d * .24f);
            float body = d - porch, z = -porch * .5f, face = z + body * .5f;
            var mud = Color.Lerp(wall, Walls[1], .4f);
            bool straw = Chance(3) < .6f;
            Box(0, z, w, body, y, eaves, mud, false, false);
            Box(0, z, w + .05f, body + .05f, y, y + .55f, Trims[(own >> 3) & 7], false, false);        // the painted foot of the wall
            Roof(0, 0, w, d, eaves, top - eaves, .6f, straw ? .1f : .3f, straw ? Thatch[l.colour] : Roofs[l.colour], mud, true);
            for (int i = 0; i < 3; i++) Box((i * .5f - .5f) * (w - .3f), d * .5f - .15f, .16f, .16f, y, eaves, Wood, false, false);
            float x = (Chance(4) - .5f) * w * .3f;
            Door(x, face + .02f, y, .9f, 1.85f, Trims[(own >> 5) & 7]);
            foreach (int s in Sides)
            {
                float u = x + s * w * .27f;
                if (Mathf.Abs(u) < w * .5f - .6f) ShopWindow(u, face + .05f, y + .85f, .8f, .8f);
                Box(s * (w * .5f + .01f), z, .08f, .9f, y + .9f, y + 1.65f, Wood);
            }
        }

        /// <summary>Kilometres away: walls and a roof, 8 to 12 triangles. High buildings keep their steps.</summary>
        public void Plain(in IslandLots.Lot l, Vector3 origin)
        {
            if (l.h > 28 || l.style == IslandLots.Warehouse) { Far(l, origin); return; }
            Begin(l, origin);
            float y = l.floor - origin.y, foot = y - .5f, top = y + l.h;
            bool tiled = l.style == IslandLots.Hut || l.style == IslandLots.House && Chance(3) < .62f;
            float eaves = tiled ? top - Mathf.Min(2.4f, l.h * .4f) : top + .8f;
            Box(0, 0, l.w, l.d, foot, eaves, Walls[l.colour], l.style != IslandLots.Hut, !tiled);
            if (!tiled) return;
            bool straw = l.style == IslandLots.Hut && Chance(3) < .6f;
            Roof(0, 0, l.w, l.d, eaves, top - eaves, .6f, .15f, straw ? Thatch[l.colour] : Roofs[(l.style == IslandLots.Hut ? l.colour : l.colour * 3 + own) & 7], Walls[l.colour], false);
        }

        /// <summary>The same building from far away: 10 to 40 triangles, the same outline and colours.</summary>
        public void Far(in IslandLots.Lot l, Vector3 origin)
        {
            Begin(l, origin);
            float y = l.floor - origin.y, foot = l.foot - origin.y, w = l.w, d = l.d, top = y + l.h;
            var wall = Walls[l.colour];
            switch (l.style)
            {
                case IslandLots.Tower:
                case IslandLots.Office:
                {
                    var skin = Glass[l.colour];
                    int glass = Family(l), tiers = l.h > 120 ? 4 : l.h > 60 ? 3 : l.h > 28 ? 2 : 1;
                    float lobby = Mathf.Min(l.h > 60 ? 7.4f : 4.4f, l.h * .3f) + .5f, at = y + lobby, left = top - at, size = 1, slip = ((own & 1) == 0 ? .1f : .06f) + .05f * (own >> 3 & 1);
                    for (int i = 0; i < tiers; i++)
                    {
                        float next = i == tiers - 1 ? top : at + left * (i == 0 ? .52f : .5f);
                        left -= next - at;
                        Box(0, 0, w * size, d * (i > 0 && own % 5 == 1 ? size * .9f : size), i == 0 ? foot : at, next, Times(skin, 1 - .05f * i), true, true, false, glass);
                        at = next;
                        size -= slip;
                    }
                    if (l.h > 90) Box(0, 0, 1.1f, 1.1f, top, top + (own % 3 == 1 ? 3.9f + l.h * .12f : 4), new Color(1, .02f, .01f, 0));
                    break;
                }
                case IslandLots.Warehouse:
                {
                    float rise = Mathf.Min(3.4f, l.h * .28f);
                    Box(0, 0, w, d, foot, top - rise, Sheets[l.colour], false, false);
                    Roof(0, 0, w, d, top - rise, rise, .5f, 1, Times(Sheets[(l.colour + 3) & 7], .9f), Times(Sheets[l.colour], .9f), false);
                    break;
                }
                case IslandLots.Hut:
                {
                    float eaves = y + Mathf.Min(2.35f, l.h * .52f);
                    bool straw = Chance(3) < .6f;
                    Box(0, 0, w * .96f, d * .8f, foot, eaves, Color.Lerp(wall, Walls[1], .4f), false, false);
                    Roof(0, 0, w, d, eaves, top - eaves, .6f, straw ? .1f : .3f, straw ? Thatch[l.colour] : Roofs[l.colour], wall, false);
                    break;
                }
                case IslandLots.Shops:
                case IslandLots.Flats:
                    Box(0, 0, w, d, foot, top + .9f, wall, true);
                    if (l.style == IslandLots.Flats) Box(0, d * .5f + .3f, w * .86f, .7f, y + 3.6f, top, Times(wall, 1.08f), true);
                    break;
                default:
                {
                    bool tiled = Chance(3) < .62f;
                    float porch = Mathf.Min(2.2f, d * .22f), eaves = tiled ? top - Mathf.Min(2.4f, l.h * .3f) : top;
                    if (!tiled && l.h > 5.4f && Chance(5) < .55f)
                    {
                        float uw = w * .62f, side = Chance(4) < .5f ? 1 : -1, mid = y + l.h * .5f + .6f;
                        Box(0, -porch * .5f, w, d - porch, foot, mid, wall, true);
                        Box(side * (w - uw) * .5f, -porch * .5f, uw, d - porch, mid, top + .2f, Times(wall, .94f), true);
                        break;
                    }
                    Box(0, -porch * .5f, w, d - porch, foot, tiled ? eaves : top + .8f, wall, true, !tiled);
                    if (tiled) Roof(0, -porch * .5f, w, d - porch, eaves, top - eaves, .75f, Chance(6) < .35f ? 1 : .15f, Roofs[(l.colour * 3 + own) & 7], wall, false);
                    break;
                }
            }
        }
    }
}
