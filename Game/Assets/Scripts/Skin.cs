using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    /// <summary>
    /// Draws every button and panel after the owner's reference picture: flat, dark, see-through and without borders.
    /// It is drawn from a few triangles, so there are no pictures to load and it stays sharp on every screen.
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

        public static readonly Look Button = new Look { top = C("#26272C", 0.6f), bottom = C("#26272C", 0.6f), rimTop = C("#26272C", 0.6f), rimBottom = C("#26272C", 0.6f), rim = 0.6f, shadow = 0 };
        public static readonly Look Pressed = new Look { top = C("#FFFFFF", 0.42f), bottom = C("#FFFFFF", 0.42f), rimTop = C("#FFFFFF", 0.42f), rimBottom = C("#FFFFFF", 0.42f), rim = 0.6f, shadow = 0 };
        public static readonly Look Panel = new Look { top = C("#1D1E23", 0.72f), bottom = C("#1D1E23", 0.72f), rimTop = C("#1D1E23", 0.72f), rimBottom = C("#1D1E23", 0.72f), rim = 0.6f, shadow = 0 };
        public static readonly Look Stick = new Look { top = C("#26272C", 0.5f), bottom = C("#26272C", 0.5f), rimTop = C("#26272C", 0.5f), rimBottom = C("#26272C", 0.5f), rim = 0.6f, shadow = 0 };
        public static readonly Look Knob = new Look { top = C("#17181C", 0.62f), bottom = C("#17181C", 0.62f), rimTop = C("#17181C", 0.62f), rimBottom = C("#17181C", 0.62f), rim = 0.6f, shadow = 0 };
        public static readonly Look Phone = new Look { top = C("#23283F", 1f), bottom = C("#0C0D13", 1f), rimTop = C("#4A4C55", 1f), rimBottom = C("#2B2C33", 1f), rim = 7f, shadow = 40 };
        public static readonly Look Tile = new Look { top = C("#FFFFFF", 0.1f), bottom = C("#FFFFFF", 0.1f), rimTop = C("#FFFFFF", 0.1f), rimBottom = C("#FFFFFF", 0.1f), rim = 0.6f, shadow = 0 };
        public static readonly Look Main = new Look { top = C("#FFC53D", 1f), bottom = C("#F5A81C", 1f), rimTop = C("#FFC53D", 1f), rimBottom = C("#F5A81C", 1f), rim = 0.6f, shadow = 0 };
        public static readonly Look Call = new Look { top = C("#34C759", 1f), bottom = C("#34C759", 1f), rimTop = C("#34C759", 1f), rimBottom = C("#34C759", 1f), rim = 0.6f, shadow = 0 };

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

        /// <summary>One bright colour, for the apps on the phone.</summary>
        public static Look Paint(string light, string dark) => new Look { top = C(light, 1), bottom = C(dark, 1), rimTop = C(light, 1), rimBottom = C(dark, 1), rim = .6f };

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

        static Vertex At(Vector2 p, Color color) => new Vertex { position = new Vector3(p.x, p.y, Vertex.nearZ), tint = color };

        static void Send(MeshGenerationContext c, int v, int n)
        {
            var mesh = c.Allocate(v, n);
            for (int i = 0; i < v; i++) mesh.SetNextVertex(vertices[i]);
            for (int i = 0; i < n; i++) mesh.SetNextIndex(indices[i]);
        }
    }
}
