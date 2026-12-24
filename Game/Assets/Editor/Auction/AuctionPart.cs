using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace SheruBhai.EditorTools
{
    /// <summary>
    /// The auction hall between the villa and the café, open to the beach road. A flat roof on black posts, a stage with a turning table,
    /// the auctioneer, three rivals and six guests. In here z is counted from the middle of the hall: the road is at +z and the stage at -z.
    /// A person gets his own body as soon as a model with his id is in Assets/Art. Until then he is a bodyguard in another colour.
    /// </summary>
    public class AuctionPart : MapPart
    {
        static readonly Vector3 Middle = new Vector3(-76, 0, 56);
        const float Floor = .1f, StageTop = .75f, TableZ = -8.2f, Roof = 6.6f;

        public override int Order => 20;
        public override IEnumerable<Rect> FlatLand() => new[] { Rect.MinMaxRect(-93, 40, -59, 73) };

        Transform hall;
        int number;

        public override void Build(Transform map)
        {
            number = 0;
            hall = map;
            hall.position = Middle;
            House();
            var auction = hall.gameObject.AddComponent<Auction>();
            Stage(auction);
            People(auction);
            Lights(auction);
        }

        // ------------------------------------------------------------ tools

        GameObject Put(string material, Mesh mesh, Transform parent, Vector3 at, bool solid = false) => Put(SceneBuilder.Mat(material), mesh, parent, at, solid);

        /// <summary>Numbers in a mesh are counted from the place where it is put.</summary>
        GameObject Put(Material material, Mesh mesh, Transform parent, Vector3 at, bool solid = false)
        {
            mesh.name = "auction_" + number++;
            var o = solid ? SceneBuilder.Solid(mesh.name, mesh, "black") : SceneBuilder.Show(mesh.name, mesh, "black");
            o.transform.SetParent(parent, false);
            o.transform.localPosition = at;
            var r = o.GetComponent<Renderer>();
            r.sharedMaterial = material;
            r.shadowCastingMode = ShadowCastingMode.On;
            return o;
        }

        static Transform Empty(string name, Transform parent, Vector3 at, float turn = 0)
        {
            var t = new GameObject(name).transform;
            t.SetParent(parent, false);
            t.localPosition = at;
            t.localRotation = Quaternion.Euler(0, turn, 0);
            return t;
        }

        static Mesh Boxes(params (Vector3 at, Vector3 size)[] boxes)
        {
            var s = new Shapes();
            foreach (var (at, size) in boxes) s.Box(at, size);
            return s.Make("boxes");
        }

        static Vector3 V(float x, float y, float z) => new Vector3(x, y, z);

        /// <summary>One of the game's materials in another colour.</summary>
        static Material Colour(string name, string from, string hex, float metal, float smooth, float glow = 0)
        {
            string path = "Assets/Settings/Generated/mat_auction_" + name + ".mat";
            var like = SceneBuilder.Mat(from);
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null)
            {
                m = new Material(like);
                AssetDatabase.CreateAsset(m, path);
            }
            m.shader = like.shader;
            m.CopyPropertiesFromMaterial(like);
            ColorUtility.TryParseHtmlString(hex, out var c);
            m.SetColor(m.HasProperty("_Tint") ? "_Tint" : "_BaseColor", c);
            m.SetFloat("_Metallic", metal);
            m.SetFloat("_Smoothness", smooth);
            if (glow > 0) m.SetColor("_EmissionColor", c * glow);
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>A round thing with soft shading, like something from a potter's wheel. Points are (radius, height), from the bottom to the top. The same point twice makes a sharp edge.</summary>
        static Mesh Turned(int sides, params Vector2[] line)
        {
            var points = new List<Vector3>();
            var uvs = new List<Vector2>();
            var faces = new List<int>();
            for (int i = 0; i < line.Length; i++)
                for (int s = 0; s <= sides; s++)
                {
                    float a = s * 2 * Mathf.PI / sides;
                    points.Add(new Vector3(Mathf.Cos(a) * line[i].x, line[i].y, Mathf.Sin(a) * line[i].x));
                    uvs.Add(new Vector2(s / (float)sides * 2, line[i].y));
                }
            for (int i = 0; i + 1 < line.Length; i++)
            {
                if ((line[i] - line[i + 1]).sqrMagnitude < 1e-8f) continue;
                for (int s = 0; s < sides; s++)
                {
                    int a = i * (sides + 1) + s, b = a + sides + 1;
                    faces.AddRange(new[] { a, b, b + 1, a, b + 1, a + 1 });
                }
            }
            var m = new Mesh { name = "turned" };
            m.SetVertices(points);
            m.SetUVs(0, uvs);
            m.SetTriangles(faces, 0);
            m.RecalculateNormals();
            // The first and last point of a ring are in the same place, so they must share their shading
            var n = m.normals;
            for (int i = 0; i < line.Length; i++)
            {
                int first = i * (sides + 1), last = first + sides;
                n[first] = n[last] = (n[first] + n[last]).normalized;
            }
            m.normals = n;
            m.RecalculateTangents();
            m.RecalculateBounds();
            return m;
        }

        /// <summary>The same for a line that begins at the top.</summary>
        static Mesh FromTop(int sides, params Vector2[] line) => Turned(sides, line.Reverse().ToArray());

        static Vector2 R(float radius, float height) => new Vector2(radius, height);

        // ------------------------------------------------------------ the hall

        void House()
        {
            var floor = Boxes((V(0, Floor - .15f, -.5f), V(31, .3f, 27)));
            Put("floor", floor, hall, Vector3.zero, true);
            // The way in is a slope, so that he can also drive his new car out
            Put("paving", new Shapes().Quad(V(15.5f, -.08f, 15.5f), V(15.5f, Floor, 13), V(-15.5f, Floor, 13), V(-15.5f, -.08f, 15.5f)).Make("slope"), hall, Vector3.zero, true);
            Put(Colour("carpet", "paint", "#8E1020", 0, .15f), Boxes((V(0, Floor + .005f, 3.6f), V(2.6f, .01f, 18.8f))), hall, Vector3.zero);
            Put("gold", Boxes((V(-1.36f, Floor + .016f, 3.6f), V(.1f, .032f, 18.8f)), (V(1.36f, Floor + .016f, 3.6f), V(.1f, .032f, 18.8f))), hall, Vector3.zero);

            var posts = new List<(Vector3, Vector3)>();
            var feet = new List<(Vector3, Vector3)>();
            foreach (float x in new[] { -9.5f, 9.5f })
                foreach (float z in new[] { -12.5f, -4f, 4.5f, 12f })
                {
                    posts.Add((V(x, Roof / 2, z), V(.42f, Roof, .42f)));
                    feet.Add((V(x, Floor + .15f, z), V(.52f, .3f, .52f)));
                    feet.Add((V(x, Roof - .5f, z), V(.5f, .12f, .5f)));
                }
            Put("marble", Boxes(posts.ToArray()), hall, Vector3.zero, true);
            Put("gold", Boxes(feet.ToArray()), hall, Vector3.zero);
            Put("trim", Boxes((V(0, Roof + .25f, -.2f), V(21.4f, .5f, 27))), hall, Vector3.zero, true);
            Put("gold", Boxes((V(0, Roof + .25f, 13.33f), V(21.5f, .16f, .08f)), (V(-10.73f, Roof + .25f, -.2f), V(.08f, .16f, 27.1f)), (V(10.73f, Roof + .25f, -.2f), V(.08f, .16f, 27.1f))), hall, Vector3.zero);
            Put("light", Boxes((V(-4.6f, Roof - .03f, 0), V(.25f, .06f, 22)), (V(4.6f, Roof - .03f, 0), V(.25f, .06f, 22)), (V(0, Roof - .03f, TableZ), V(5, .06f, .25f))), hall, Vector3.zero);
            // The wall behind the stage
            Put("marble", Boxes((V(0, Roof / 2, -13.4f), V(19.4f, Roof, .4f))), hall, Vector3.zero, true);
            var strips = new List<(Vector3, Vector3)>();
            for (int i = -4; i <= 4; i++) if (i != 0) strips.Add((V(i * 2.05f, Roof / 2, -13.17f), V(.07f, Roof - .5f, .06f)));
            Put("gold", Boxes(strips.ToArray()), hall, Vector3.zero);
            Put("gold", Letters("AUCTION", .11f, .12f), hall, V(0, 5.05f, -13.02f));
            Put("gold", Letters("ROYAL AUCTION", .1f, .1f), hall, V(0, Roof + .55f, 13.2f));
        }

        static readonly Dictionary<char, string> Font = new Dictionary<char, string>
        {
            ['A'] = "01110 10001 10001 11111 10001 10001 10001", ['C'] = "01111 10000 10000 10000 10000 10000 01111", ['I'] = "01110 00100 00100 00100 00100 00100 01110",
            ['E'] = "11111 10000 10000 11110 10000 10000 11111", ['G'] = "01111 10000 10000 10011 10001 10001 01111", ['H'] = "10001 10001 10001 11111 10001 10001 10001",
            ['K'] = "10001 10010 10100 11000 10100 10010 10001", ['P'] = "11110 10001 10001 11110 10000 10000 10000",
            ['L'] = "10000 10000 10000 10000 10000 10000 11111", ['N'] = "10001 11001 10101 10101 10011 10001 10001", ['O'] = "01110 10001 10001 10001 10001 10001 01110",
            ['R'] = "11110 10001 10001 11110 10100 10010 10001", ['T'] = "11111 00100 00100 00100 00100 00100 00100", ['U'] = "10001 10001 10001 10001 10001 10001 01110",
            ['Y'] = "10001 10001 01010 00100 00100 00100 00100"
        };

        /// <summary>Block letters that can be read from +z, where right is -x. Points in a row become one box.</summary>
        static Mesh Letters(string words, float dot, float deep)
        {
            var s = new Shapes();
            float x = -(words.Length * 6 - 1) * dot / 2;
            foreach (char c in words)
            {
                if (Font.TryGetValue(c, out var rows))
                {
                    var lines = rows.Split(' ');
                    for (int row = 0; row < 7; row++)
                        for (int from = 0; from < 5; from++)
                        {
                            if (lines[row][from] == '0') continue;
                            int to = from;
                            while (to < 4 && lines[row][to + 1] == '1') to++;
                            s.Box(new Vector3(-x - (from + to + 1) / 2f * dot, (6.5f - row) * dot, 0), new Vector3((to - from + 1) * dot, dot, deep));
                            from = to;
                        }
                }
                x += 6 * dot;
            }
            return s.Make("letters");
        }

        void Stage(Auction a)
        {
            Put("marble", Boxes((V(0, (Floor + StageTop) / 2, -9), V(14, StageTop - Floor, 8.4f))), hall, Vector3.zero, true);
            Put("gold", Boxes((V(0, StageTop - .05f, -4.78f), V(14.05f, .1f, .06f))), hall, Vector3.zero);
            Put("light", Boxes((V(0, Floor + .05f, -4.77f), V(13.6f, .05f, .05f))), hall, Vector3.zero);
            Put("marble", Boxes((V(-6, Floor + .16f, -4.5f), V(1.6f, .33f, .7f))), hall, Vector3.zero, true);

            a.table = Empty("Table", hall, V(0, StageTop + .14f, TableZ));
            SceneBuilder.KeepMoving(a.table);
            Put("black", FromTop(56, R(0, 0), R(3.05f, 0), R(3.05f, 0), R(3.05f, -.14f)), a.table, Vector3.zero);
            Put("gold", FromTop(56, R(2.95f, .006f), R(3.06f, .006f), R(3.06f, .006f), R(3.06f, -.04f)), a.table, Vector3.zero);

            a.spot = Empty("Sheru stands here", hall, V(0, Floor + .01f, 1.3f), 180);
            a.door = Empty("Way in", hall, V(0, Floor + .01f, 12), 180);
            a.marker = Empty("Gold ring", hall, V(0, Floor + .03f, 12));
            SceneBuilder.KeepMoving(a.marker);
            Put("light", FromTop(40, R(.95f, 0), R(1.1f, .05f), R(1.1f, .05f), R(1.25f, 0)), a.marker, Vector3.zero).GetComponent<Renderer>().shadowCastingMode = ShadowCastingMode.Off;

            // The auctioneer's desk with the hammer
            Put("wood", Boxes((V(0, .55f, 0), V(1.1f, 1.1f, .55f))), hall, V(-4.9f, StageTop, -7), true);
            Put("gold", Boxes((V(0, 1.12f, 0), V(1.2f, .05f, .65f)), (V(0, .55f, .29f), V(.7f, .06f, .03f)), (V(0, .75f, .29f), V(.7f, .06f, .03f))), hall, V(-4.9f, StageTop, -7));
            a.gavel = Empty("Hammer", hall, V(-4.6f, StageTop + 1.19f, -7.1f));
            SceneBuilder.KeepMoving(a.gavel);
            Put("wood", Boxes((V(0, 0, .15f), V(.03f, .03f, .3f)), (V(0, 0, .3f), V(.08f, .09f, .08f))), a.gavel, Vector3.zero);

            a.parking = new[] { -9f, -4.8f, -.6f, 3.6f }.Select(z => Empty("Parking", hall, V(-12.7f, Floor + .05f, z), -90)).ToArray();
            var lines = new[] { -11.1f, -6.9f, -2.7f, 1.5f, 5.7f }.Select(z => (V(-12.7f, Floor + .008f, z), V(5, .016f, .1f))).ToArray();
            Put("gold_paint", Boxes(lines), hall, Vector3.zero);

            // The same antiques twice: on the table, and in the row of things he has won
            var names = new[] { "gramophone", "vase", "clock", "throne", "telescope", "diamond" };
            a.shown = names.Select(n => Antique(n, a.table, Vector3.zero)).ToArray();
            a.owned = names.Select((n, i) => Antique(n, hall, V(12.6f, Floor, -10 + i * 3.6f), -90)).ToArray();
            Put("gold", Boxes(names.Select((_, i) => (V(12.6f, Floor + .01f, -10 + i * 3.6f), V(1.7f, .02f, 1.7f))).ToArray()), hall, Vector3.zero);
        }

        // ------------------------------------------------------------ antiques

        GameObject Antique(string name, Transform parent, Vector3 at, float turn = 0)
        {
            var o = Empty(name, parent, at, turn);
            SceneBuilder.KeepMoving(o);
            bool low = name == "throne" || name == "clock";                     // these stand on the floor
            float high = low ? .12f : .85f;
            Put("marble", Boxes((V(0, high / 2, 0), V(low ? 1.5f : .8f, high, low ? 1.3f : .8f))), o, Vector3.zero);
            Put("gold", Boxes((V(0, high - .03f, 0), V(low ? 1.54f : .84f, .05f, low ? 1.34f : .84f))), o, Vector3.zero);
            var top = V(0, high, 0);
            switch (name)
            {
                case "gramophone":
                    Put("wood", Boxes((V(0, .11f, 0), V(.5f, .2f, .5f)), (V(0, .02f, 0), V(.56f, .04f, .56f)), (V(0, .215f, 0), V(.54f, .03f, .54f))), o, top);
                    Put("black", FromTop(36, R(0, .012f), R(.2f, .012f), R(.2f, .012f), R(.2f, 0)), o, top + V(0, .235f, .02f));
                    Put("gold", new Shapes().Tube(V(-.27f, .12f, 0), V(-.36f, .12f, 0), .012f, .012f, 8).Tube(V(-.36f, .12f, 0), V(-.36f, .03f, .04f), .012f, .012f, 8).Tube(V(0, .23f, -.2f), V(0, .5f, -.22f), .022f, .02f, 10).Make("arm"), o, top);
                    // The horn opens to the front, and is seen from both sides
                    var line = new[] { R(.018f, 0), R(.03f, .12f), R(.055f, .24f), R(.1f, .35f), R(.17f, .44f), R(.26f, .5f), R(.35f, .53f) };
                    foreach (var side in new[] { line, line.Reverse().ToArray() })
                        Put("gold", Turned(40, side), o, top + V(0, .5f, -.22f)).transform.localRotation = Quaternion.Euler(48, 0, 0);
                    break;
                case "vase":
                    var clay = Colour("vase", "marble", "#123C7A", 0, .9f);
                    Put(clay, Turned(48, R(0, 0), R(.15f, 0), R(.15f, 0), R(.13f, .05f), R(.2f, .16f), R(.27f, .32f), R(.28f, .44f), R(.23f, .57f), R(.13f, .67f), R(.1f, .75f), R(.12f, .82f), R(.17f, .86f), R(.17f, .86f), R(.15f, .86f), R(.1f, .8f), R(.08f, .7f)), o, top);
                    foreach (var (radius, height) in new[] { (.152f, .012f), (.284f, .42f), (.107f, .73f), (.172f, .85f) })
                        Put("gold", Turned(48, R(radius, -.012f), R(radius + .009f, 0), R(radius, .012f)), o, top + V(0, height, 0));
                    foreach (float x in new[] { -1f, 1f })
                        Put("gold", new Shapes().Tube(V(x * .11f, .76f, 0), V(x * .28f, .72f, 0), .016f, .016f, 8).Tube(V(x * .28f, .72f, 0), V(x * .3f, .6f, 0), .016f, .016f, 8).Tube(V(x * .3f, .6f, 0), V(x * .22f, .56f, 0), .016f, .016f, 8).Make("handle"), o, top);
                    break;
                case "clock":
                    Put("wood", Boxes((V(0, .2f, 0), V(.62f, .4f, .42f)), (V(0, .95f, 0), V(.46f, 1.1f, .32f)), (V(0, 1.75f, 0), V(.6f, .56f, .4f)), (V(0, 2.06f, 0), V(.68f, .06f, .46f))), o, top);
                    Put("black", Boxes((V(0, .95f, .162f), V(.3f, .9f, .01f))), o, top);
                    Put("gold", Boxes((V(0, 1.1f, .175f), V(.02f, .62f, .01f)), (V(0, 2.12f, 0), V(.4f, .06f, .3f)), (V(0, 1.45f, .01f), V(.5f, .03f, .34f)), (V(0, .43f, .01f), V(.5f, .03f, .34f))), o, top);
                    Round("gold", o, top + V(0, .77f, .18f), .085f, .02f);
                    Round("gold", o, top + V(0, 1.76f, .2f), .24f, .02f);
                    Round("paint", o, top + V(0, 1.76f, .212f), .21f, .015f);
                    Put("black", Boxes((V(0, 1.83f, .234f), V(.016f, .15f, .006f)), (V(.05f, 1.76f, .234f), V(.11f, .018f, .006f))), o, top);
                    break;
                case "throne":
                    var velvet = Colour("velvet", "paint", "#7A0F1C", 0, .2f);
                    Put("gold", Boxes((V(0, .36f, 0), V(1.05f, .14f, .85f)), (V(0, 1.2f, -.4f), V(1.05f, 1.6f, .12f)), (V(-.48f, .72f, .02f), V(.12f, .1f, .84f)), (V(.48f, .72f, .02f), V(.12f, .1f, .84f)), (V(-.48f, .56f, .38f), V(.1f, .3f, .1f)), (V(.48f, .56f, .38f), V(.1f, .3f, .1f))), o, top);
                    Put(velvet, Boxes((V(0, .47f, .03f), V(.82f, .1f, .74f)), (V(0, 1.15f, -.33f), V(.76f, 1.12f, .06f))), o, top);
                    foreach (float x in new[] { -.42f, .42f })
                        foreach (float z in new[] { -.34f, .34f })
                            Put("gold", Turned(20, R(0, 0), R(.05f, 0), R(.05f, 0), R(.075f, .06f), R(.05f, .14f), R(.06f, .3f)), o, top + V(x, 0, z));
                    foreach (float x in new[] { -.48f, .48f }) Ball("gold", o, top + V(x, .8f, .42f), .085f);
                    foreach (float x in new[] { -.5f, -.25f, 0, .25f, .5f }) Put("gold", Turned(16, R(.06f, 0), R(.045f, .08f), R(0, .2f + (.5f - Mathf.Abs(x)) * .35f)), o, top + V(x, 2, -.4f));
                    foreach (float x in new[] { -.25f, 0, .25f }) Ball(Colour("ruby", "marble", "#C01030", .1f, .95f), o, top + V(x, 1.88f, -.33f), .05f);
                    break;
                case "telescope":
                    for (int i = 0; i < 3; i++)
                    {
                        float a = (i * 120 + 30) * Mathf.Deg2Rad;
                        Put("wood", new Shapes().Tube(V(0, .62f, 0), V(Mathf.Cos(a) * .34f, 0, Mathf.Sin(a) * .34f), .02f, .016f, 10).Make("leg"), o, top);
                    }
                    Ball("gold", o, top + V(0, .64f, 0), .05f);
                    var tube = Put("gold", Turned(32, R(0, -.4f), R(.03f, -.4f), R(.03f, -.4f), R(.03f, -.12f), R(.03f, -.12f), R(.045f, -.12f), R(.045f, -.12f), R(.045f, .2f), R(.045f, .2f), R(.06f, .2f), R(.06f, .2f), R(.06f, .52f), R(.06f, .52f), R(.072f, .52f), R(.072f, .52f), R(.072f, .58f)), o, top + V(0, .7f, 0));
                    tube.transform.localRotation = Quaternion.Euler(68, 0, 0);
                    var lens = Put("glass", FromTop(32, R(0, .565f), R(.07f, .565f)), o, top + V(0, .7f, 0));
                    lens.transform.localRotation = Quaternion.Euler(68, 0, 0);
                    break;
                case "diamond":
                    Put(Colour("velvet", "paint", "#7A0F1C", 0, .2f), FromTop(40, R(0, .12f), R(.2f, .13f), R(.3f, .1f), R(.32f, .05f), R(.28f, 0)), o, top);
                    var stone = Colour("diamond", "light", "#BFEFFF", .1f, .98f, .55f);
                    Put(stone, Gem(.3f, .16f), o, top + V(0, .38f, 0));
                    for (int i = 0; i < 4; i++)
                        Put("gold", new Shapes().Tube(V(0, 0, 0), V(0, .22f, .24f), .016f, .01f, 8).Make("claw"), o, top + V(0, .13f, 0)).transform.localRotation = Quaternion.Euler(0, i * 90 + 45, 0);
                    break;
            }
            return o.gameObject;
        }

        void Round(string material, Transform parent, Vector3 at, float radius, float deep) =>
            Put(material, FromTop(40, R(0, deep), R(radius, deep), R(radius, deep), R(radius, 0)), parent, at).transform.localRotation = Quaternion.Euler(90, 0, 0);

        void Ball(string material, Transform parent, Vector3 at, float radius) => Ball(SceneBuilder.Mat(material), parent, at, radius);
        void Ball(Material material, Transform parent, Vector3 at, float radius) =>
            Put(material, Turned(20, Enumerable.Range(0, 11).Select(i => R(Mathf.Sin(i * Mathf.PI / 10) * radius, -Mathf.Cos(i * Mathf.PI / 10) * radius)).ToArray()), parent, at);

        /// <summary>A cut stone with flat sides.</summary>
        static Mesh Gem(float radius, float high)
        {
            var s = new Shapes();
            Vector3 On(int i, float r, float y) => new Vector3(Mathf.Cos(i * Mathf.PI / 8) * r, y, Mathf.Sin(i * Mathf.PI / 8) * r);
            for (int i = 0; i < 16; i += 2)
            {
                Vector3 a = On(i, radius, 0), b = On(i + 2, radius, 0), c = On(i + 1, radius * .62f, high * .75f), d = On(i + 3, radius * .62f, high * .75f), low = V(0, -high * 1.5f, 0), mid = V(0, high * .75f, 0);
                s.Quad(a, c, b, b).Quad(b, c, d, d).Quad(mid, d, c, c).Quad(b, low, a, a);
            }
            return s.Make("gem");
        }

        // ------------------------------------------------------------ people

        Auction.Person Person(string id, string title, Vector3 at, float turn, string tint, bool cars = false)
        {
            var root = Empty(title, hall, at, turn);
            SceneBuilder.KeepMoving(root);
            var c = root.gameObject.AddComponent<CapsuleCollider>();
            c.height = 1.8f;
            c.radius = .4f;
            c.center = Vector3.up * .9f;
            bool own = SceneBuilder.Load(id) != null;
            var body = SceneBuilder.Character(own ? id : "gorilla_bodyguard", root);
            ColorUtility.TryParseHtmlString(own ? "#FFFFFF" : tint, out var colour);
            return new Auction.Person { id = id, title = title, lovesCars = cars, tint = colour, root = root, clips = body.GetComponent<ClipPlayer>(), face = body.GetComponent<Face>() };
        }

        void People(Auction a)
        {
            a.host = Person("auctioneer", "Auctioneer", V(-4.9f, StageTop, -8), 20, "#FFFFFF");
            a.rivals = new[]
            {
                Person("tiger_bhai", "Tiger Bhai", V(4.6f, Floor, -2.4f), 200, "#FFA850", true),
                Person("kaal_bhai", "Kaal Bhai", V(-4.6f, Floor, -2.4f), 160, "#8A6A70"),
                Person("black_panther", "Black Panther", V(6.8f, Floor, -.4f), 200, "#6A62A0")
            };
            // Their suits are black in any colour, so the desks with their names tell them apart
            var signs = new Dictionary<string, (string word, string colour)> { ["tiger_bhai"] = ("TIGER", "#E07A18"), ["kaal_bhai"] = ("KAAL", "#8E1020"), ["black_panther"] = ("PANTHER", "#5A3A9A") };
            foreach (var r in a.rivals)
            {
                var (word, colour) = signs[r.id];
                var desk = r.root.localPosition + r.root.localRotation * V(0, 0, .75f);
                var o = Put(Colour(r.id, "paint", colour, .1f, .5f), Boxes((V(0, .5f, 0), V(.8f, 1, .35f))), hall, desk, true);
                var plate = Put("gold", Letters(word, .017f, .02f), hall, desk + r.root.localRotation * V(0, .68f, .18f));
                plate.transform.localRotation = r.root.localRotation;
                o.transform.localRotation = r.root.localRotation;
                var edge = Put("gold", Boxes((V(0, 1.02f, 0), V(.88f, .05f, .43f)), (V(0, .08f, 0), V(.84f, .05f, .39f))), hall, desk);
                edge.transform.localRotation = r.root.localRotation;
            }
            string[] tints = { "#FFFFFF", "#D8C8B0", "#B8C4D8", "#E0B8B0", "#C0D4B8", "#D0C0E0" };
            a.crowd = new[] { V(-3.6f, Floor, 4.2f), V(3.6f, Floor, 4.2f), V(-5.6f, Floor, 5.6f), V(5.6f, Floor, 5.6f), V(-3.9f, Floor, 7.4f), V(3.9f, Floor, 7.4f) }
                .Select((p, i) => Person("guest_" + i, "Guest", p, p.x < 0 ? 170 : 190, tints[i])).ToArray();
        }

        void Lights(Auction a)
        {
            Light Lamp(string name, Vector3 at, LightType type, Color color, float power, float range)
            {
                var t = Empty(name, hall, at);
                SceneBuilder.KeepMoving(t);
                var l = t.gameObject.AddComponent<Light>();
                l.type = type;
                l.color = color;
                l.intensity = power;
                l.range = range;
                l.shadows = LightShadows.None;
                return l;
            }
            var stage = Lamp("Stage light", V(0, Roof - .3f, -4.5f), LightType.Spot, new Color(1, .9f, .74f), 26, 13);
            stage.spotAngle = 74;
            stage.transform.localRotation = Quaternion.LookRotation(V(0, -5.4f, -3.7f));
            // Soft and warm from behind him, only in his calm moment. On his mane, and no ring around him.
            a.glow = Lamp("Light behind Sheru", V(.5f, 3.6f, 3.6f), LightType.Spot, new Color(1, .78f, .42f), 24, 7);
            a.glow.spotAngle = 48;
            a.glow.transform.localRotation = Quaternion.LookRotation(V(-.5f, -2.1f, -2.3f));
            a.glow.enabled = false;
            a.flash = Lamp("Camera flash", V(3, 1.7f, 6), LightType.Point, new Color(.92f, .96f, 1), 0, 9);
        }
    }
}
