using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    /// <summary>
    /// Draws the premium look of every button and panel: colour that runs from light to dark, a gold rim that catches
    /// light at the top, and a soft shadow. It is drawn from a few triangles, so there are no pictures to load and
    /// it stays sharp on every screen. It is only drawn again when something changes.
    /// </summary>
    public static class Skin
    {
        public struct Look
        {
            public Color top, bottom, rimTop, rimBottom, glow;
            public float rim, shadow;
        }

        static Color C(string hex, float alpha)
        {
            ColorUtility.TryParseHtmlString(hex, out var c);
            c.a = alpha;
            return c;
        }

        static readonly Color Shade = new Color(.01f, .015f, .03f, .5f);

        public static readonly Look Button = new Look { top = C("#2B3344", .78f), bottom = C("#090B12", .8f), rimTop = C("#FFFFFF", .85f), rimBottom = C("#8C93A3", .4f), rim = 3, shadow = 15 };
        public static readonly Look Accent = new Look { top = C("#4A3716", .86f), bottom = C("#120D08", .88f), rimTop = C("#FFF0B8", 1), rimBottom = C("#C98A2B", 1), glow = C("#FFC24D", .34f), rim = 6, shadow = 17 };
        public static readonly Look Pressed = new Look { top = C("#FFE093", .97f), bottom = C("#B97A1E", .97f), rimTop = C("#FFF8DC", 1), rimBottom = C("#FFD677", 1), glow = C("#FFC24D", .6f), rim = 5, shadow = 20 };
        public static readonly Look Gold = new Look { top = C("#FFE7A6", 1), bottom = C("#DB9A34", 1), rimTop = C("#FFFBE6", 1), rimBottom = C("#A66A17", 1), glow = C("#FFC24D", .3f), rim = 4, shadow = 16 };
        public static readonly Look Panel = new Look { top = C("#262C39", .96f), bottom = C("#0B0D13", .95f), rimTop = C("#FFE8AE", 1), rimBottom = C("#A87A33", .9f), rim = 3, shadow = 14 };
        public static readonly Look Phone = new Look { top = C("#2A241F", 1), bottom = C("#0A0C12", 1), rimTop = C("#FFEDB9", 1), rimBottom = C("#B27C2C", 1), rim = 8, shadow = 46 };
        public static readonly Look Tile = new Look { top = C("#3A404D", 1), bottom = C("#1C1F27", 1), rimTop = C("#FFE8AE", .55f), rimBottom = C("#FFE8AE", .08f), rim = 2, shadow = 8 };
        public static readonly Look Stick = new Look { top = C("#1B2230", .34f), bottom = C("#0A0D14", .5f), rimTop = C("#FFFFFF", .8f), rimBottom = C("#FFFFFF", .3f), rim = 4, shadow = 12 };
        public static readonly Look Call = new Look { top = C("#36C880", 1), bottom = C("#0E6B3E", 1), rimTop = C("#C9FFE2", .9f), rimBottom = C("#0B5431", 1), rim = 3, shadow = 10 };

        const int Corner = 12, Points = Corner * 4;
        static readonly Vector2[] round = MakeRound();
        static readonly Vertex[] vertices = new Vertex[1 + Points * 7];
        static readonly ushort[] indices = new ushort[Points * 3 + Points * 6 * 3];

        static Vector2[] MakeRound()
        {
            var r = new Vector2[Points];
            for (int i = 0; i < Points; i++)
            {
                float a = (i / Corner * 90 + i % Corner * 90f / (Corner - 1)) * Mathf.Deg2Rad;
                r[i] = new Vector2(Mathf.Sin(a), -Mathf.Cos(a));         // from the top, clockwise
            }
            return r;
        }

        /// <summary>Gives an element this look. The function is asked again each time the element is drawn.</summary>
        public static T Wear<T>(this T element, Func<Look> look) where T : VisualElement
        {
            element.generateVisualContent += c =>
            {
                var size = element.layout.size;
                if (float.IsNaN(size.x) || size.x < 4 || size.y < 4) return;
                Draw(c, new Rect(Vector2.zero, size), element.resolvedStyle.borderTopLeftRadius, look());
            };
            return element;
        }

        public static T Wear<T>(this T element, Look look) where T : VisualElement => element.Wear(() => look);

        static void Draw(MeshGenerationContext c, Rect r, float radius, Look k)
        {
            radius = Mathf.Min(radius, Mathf.Min(r.width, r.height) / 2);
            int v = 0, n = 0;
            float middle = r.center.y;
            vertices[v++] = At(r.center, Color.Lerp(k.top, k.bottom, .5f));

            // Rings from the inside out: fill, inside of the rim, outside of the rim, soft edge, shadow
            void Ring(float grow, Vector2 move, Func<float, Color> color)
            {
                for (int i = 0; i < Points; i++)
                {
                    int q = i / Corner;
                    var corner = new Vector2(q == 0 || q == 1 ? r.xMax - radius : r.xMin + radius, q == 0 || q == 3 ? r.yMin + radius : r.yMax - radius);
                    var p = corner + round[i] * Mathf.Max(0, radius + grow);
                    vertices[v++] = At(p + move, color(Mathf.InverseLerp(r.yMin, r.yMax, p.y)));
                }
            }
            Color Fill(float y) => Color.Lerp(k.top, k.bottom, y);
            Color Rim(float y) => Color.Lerp(k.rimTop, k.rimBottom, Mathf.SmoothStep(0, 1, y));
            Color Gone(Color x) { x.a = 0; return x; }
            var around = k.glow.a > 0 ? k.glow : Shade;
            Ring(-k.rim, Vector2.zero, Fill);
            Ring(-k.rim, Vector2.zero, Rim);
            Ring(-.6f, Vector2.zero, Rim);
            Ring(.6f, Vector2.zero, y => Gone(Rim(y)));
            Ring(0, Vector2.zero, y => around);
            Ring(k.shadow, new Vector2(0, k.glow.a > 0 ? 2 : k.shadow * .4f), y => Gone(around));

            for (int i = 0; i < Points; i++)
            {
                int j = (i + 1) % Points;
                indices[n++] = 0;
                indices[n++] = (ushort)(1 + i);
                indices[n++] = (ushort)(1 + j);
            }
            void Join(int a, int b)
            {
                for (int i = 0; i < Points; i++)
                {
                    int j = (i + 1) % Points;
                    int a0 = 1 + a * Points + i, a1 = 1 + a * Points + j, b0 = 1 + b * Points + i, b1 = 1 + b * Points + j;
                    indices[n++] = (ushort)a0;
                    indices[n++] = (ushort)b0;
                    indices[n++] = (ushort)b1;
                    indices[n++] = (ushort)a0;
                    indices[n++] = (ushort)b1;
                    indices[n++] = (ushort)a1;
                }
            }
            Join(4, 5);
            Join(1, 2);
            Join(2, 3);
            Send(c, v, n);
        }

        /// <summary>A round gauge line. Angles are in degrees from the top, clockwise.</summary>
        public static void Arc(MeshGenerationContext c, Vector2 centre, float radius, float width, float from, float to, Color start, Color end)
        {
            if (Mathf.Abs(to - from) < .5f) return;
            int steps = Mathf.Clamp(Mathf.CeilToInt(Mathf.Abs(to - from) / 6), 1, Points - 1), v = 0, n = 0;
            for (int i = 0; i <= steps; i++)
            {
                float t = i / (float)steps, a = Mathf.Lerp(from, to, t) * Mathf.Deg2Rad;
                var way = new Vector2(Mathf.Sin(a), -Mathf.Cos(a));
                var color = Color.Lerp(start, end, t);
                var clear = color;
                clear.a = 0;
                vertices[v++] = At(centre + way * (radius + width / 2 + 1), clear);
                vertices[v++] = At(centre + way * (radius + width / 2), color);
                vertices[v++] = At(centre + way * (radius - width / 2), color);
                vertices[v++] = At(centre + way * (radius - width / 2 - 1), clear);
                if (i == 0) continue;
                for (int k = 0; k < 3; k++)
                {
                    int a0 = v - 8 + k, a1 = v - 4 + k;
                    indices[n++] = (ushort)a0;
                    indices[n++] = (ushort)a1;
                    indices[n++] = (ushort)(a1 + 1);
                    indices[n++] = (ushort)a0;
                    indices[n++] = (ushort)(a1 + 1);
                    indices[n++] = (ushort)(a0 + 1);
                }
            }
            Send(c, v, n);
        }

        static Vertex At(Vector2 p, Color color) => new Vertex { position = new Vector3(p.x, p.y, Vertex.nearZ), tint = color };

        static void Send(MeshGenerationContext c, int v, int n)
        {
            var mesh = c.Allocate(v, n);
            for (int i = 0; i < v; i++) mesh.SetNextVertex(vertices[i]);
            for (int i = 0; i < n; i++) mesh.SetNextIndex(indices[i]);
        }
    }
}
