using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    /// <summary>
    /// Draws the roads of one part of the world over the map picture, because the picture of the whole island is too coarse up close.
    /// It draws only when Show is called with another place or size.
    /// </summary>
    public class MapRoads : VisualElement
    {
        static readonly Color32 Casing = new Color32(24, 46, 52, 255), Street = new Color32(232, 230, 217, 255), Fast = new Color32(244, 191, 97, 255), Track = new Color32(190, 160, 118, 255);
        readonly List<int> roads = new List<int>();
        Rect part;
        float scale;

        public MapRoads()
        {
            pickingMode = PickingMode.Ignore;
            style.position = Position.Absolute;
            generateVisualContent += Draw;
        }

        /// <summary>part is seen from above in metres (x, z), scale is pixels for each metre. The upper left corner of this element is the north-west corner of part.</summary>
        public void Show(Rect part, float scale)
        {
            if (this.part == part && this.scale == scale) return;
            this.part = part;
            this.scale = scale;
            style.width = part.width * scale;
            style.height = part.height * scale;
            CityMap.Now.Near(part, roads);
            MarkDirtyRepaint();
        }

        static bool IsFast(CityMap.Road r) => r.kind == "highway" || r.kind == "expressway";

        void Draw(MeshGenerationContext context)
        {
            if (scale <= 0) return;
            var p = context.painter2D;
            p.lineJoin = LineJoin.Round;
            p.lineCap = LineCap.Round;
            var all = CityMap.Now.roads;
            // Small roads lie under the big ones, and bridges on top of all
            for (int layer = 0; layer < 3; layer++)
                for (int pass = 0; pass < 2; pass++)
                    foreach (int id in roads)
                    {
                        var r = all[id];
                        if ((r.bridge ? 2 : IsFast(r) ? 1 : 0) != layer) continue;
                        bool dirt = r.kind == "track" || r.kind == "dirt";
                        float wide = Mathf.Max(r.width * scale, IsFast(r) ? 2.6f : dirt ? 1 : 1.5f);
                        p.lineWidth = pass == 0 ? wide + Mathf.Min(2.5f, wide * .5f) : wide;
                        p.strokeColor = pass == 0 ? Casing : IsFast(r) ? Fast : dirt ? Track : Street;
                        Line(p, r);
                    }
        }

        void Line(Painter2D p, CityMap.Road r)
        {
            int n = r.metres.Length;
            bool open = false;
            Vector2 last = default;
            for (int i = 1; i < n; i++)
            {
                var a = Spot(r, i - 1);
                var b = Spot(r, i);
                bool inside = Mathf.Max(a.x, b.x) > -40 && Mathf.Min(a.x, b.x) < part.width * scale + 40 &&
                              Mathf.Max(a.y, b.y) > -40 && Mathf.Min(a.y, b.y) < part.height * scale + 40;
                if (!inside)
                {
                    if (open)
                    {
                        p.LineTo(a);
                        p.Stroke();
                    }
                    open = false;
                    continue;
                }
                if (!open)
                {
                    p.BeginPath();
                    p.MoveTo(a);
                    last = a;
                    open = true;
                }
                if (i < n - 1 && (b - last).sqrMagnitude < 6) continue;          // closer than one can see
                p.LineTo(b);
                last = b;
            }
            if (open) p.Stroke();
        }

        Vector2 Spot(CityMap.Road r, int i) => new Vector2(r.points[i * 3] - part.xMin, part.yMax - r.points[i * 3 + 2]) * scale;
    }
}
