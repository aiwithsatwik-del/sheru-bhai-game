using System;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// The rooms inside one house. Only the room around the camera and the rooms it can see through open doorways
    /// are drawn, so many full rooms cost about as much as one or two. Close to the house its window glass turns
    /// see-through and the rooms behind it are drawn too. On Low the glass stays a mirror.
    /// Rooms that are far from the camera are drawn as their light copy, with a third of the triangles.
    /// </summary>
    [DefaultExecutionOrder(100)]                     // after the camera has moved, so a fast turn never shows an empty room
    public class Rooms : MonoBehaviour
    {
        [Serializable]
        public class Room
        {
            public string name;
            public Bounds bounds;
            public Renderer[] renderers;         // loose things in the room, such as a car
            public Renderer[] full = new Renderer[0], distant = new Renderer[0];    // the room itself and its light copy, for looking in from far away
            public Light[] lamps;
            [NonSerialized] public bool seen, shown = true, near, lit = true, light;
            [NonSerialized] public Rect view;
        }

        [Serializable]
        public class Doorway
        {
            public int a, b;                     // -1 is the garden
            public Bounds bounds;
            public Transform[] doors;            // it only opens the view while one of these stands open
            public RollDoor[] shutters;          // the same for doors that roll up
            public bool glass;                   // glass doors also open it while the windows are see-through
            public bool window;                  // only glass: it opens the view while the windows are see-through
            [NonSerialized] public float[] shut; // the angles of the shut doors
        }

        [Serializable]
        public class Window
        {
            public int room;
            public Bounds bounds;
            public Vector3 outward;
            public bool courtyard;               // its outer side lies between the rooms, so nobody outside can look in there
        }

        /// <summary>A place in the house model that wears the glass material.</summary>
        [Serializable]
        public class Pane
        {
            public Renderer renderer;
            public int slot;
        }

        public Room[] rooms;
        public Doorway[] doorways;
        public Window[] windows = new Window[0];
        public Pane[] panes = new Pane[0];
        public Material mirrorGlass, clearGlass;
        public Bounds house;
        public Bounds[] solid = new Bounds[0];               // boxes inside the walls that nobody can look through while it is Closed

        /// <summary>From outside nobody can look into the house now: the windows are mirrors and the doors to the garden are shut.</summary>
        public bool Closed { get; private set; }
        public bool SealedView { get; private set; }
        public Renderer[] shades = new Renderer[0];          // town buildings: dark glass behind the windows while nobody looks in

        // From how far the windows are see-through: Low, Medium, High
        static readonly float[] ClearFrom = { 0, 28, 45 };
        const float DoorsFrom = 70;
        // From how far a room is drawn as its light copy: Low, Medium, High
        static readonly float[] LightFrom = { 8, 12, 15 };

        Camera cam;
        bool[] used;
        bool clear, started, panoramic;

        void Start()
        {
            cam = Game.Instance.follow.GetComponent<Camera>();
            used = new bool[doorways.Length];
            panoramic = panes.Length > 0 && house.size.x > 45 && windows.Length > 0;
            foreach (var d in doorways) d.shut = Array.ConvertAll(d.doors ?? new Transform[0], t => t.localEulerAngles.y);
        }

        /// <summary>The room at this place, or -1 for the garden.</summary>
        public int At(Vector3 place)
        {
            int best = -1;
            float least = .35f;                  // inside a doorway he still belongs to the nearest room
            for (int i = 0; i < rooms.Length; i++)
            {
                float d = Mathf.Sqrt(rooms[i].bounds.SqrDistance(place));
                if (d >= least) continue;
                least = d;
                best = i;
            }
            return best;
        }

        void LateUpdate()
        {
            var eye = cam.transform.position;
            float away = Mathf.Sqrt(house.SqrDistance(eye));
            int quality = Mathf.Clamp(Quality.Level, 0, 2);
            float limit = ClearFrom[quality];
            // Wide glass fronts can expose two floors of furniture at once.
            // Use their reflective glass from the far side of the forecourt.
            // Actual open doors still traverse their portals at normal range.
            if (panoramic) limit = Mathf.Min(limit, quality == 2 ? 26 : 17);
            // 3 m of slack, so it does not flicker at the border. In a town building he can always look out.
            SetClear(limit > 0 && away < limit + (clear ? 3 : 0) || shades.Length > 0 && At(eye) >= 0);

            SealedView=!clear && At(eye)>=0;
            Closed = !clear && !SealedView;
            for (int i = 0; (Closed || SealedView) && i < doorways.Length; i++)
                if ((doorways[i].a < 0 || doorways[i].b < 0) && Open(doorways[i])) Closed = SealedView = false;

            foreach (var r in rooms) r.seen = r.near = false;
            if (away < DoorsFrom) Look(At(eye), new Rect(0, 0, 1, 1), 0, true);
            if (clear) ThroughWindows(eye);
            foreach (var r in rooms)
            {
                // 2 m of slack here too. The first frame sets everything, because all renderers start switched on.
                float far = LightFrom[quality] - (r.light ? 2 : 0);
                bool light = r.distant.Length > 0 && (Quality.Lite || r.bounds.SqrDistance(eye) > far * far);
                if (r.seen != r.shown || r.seen && light != r.light || !started)
                {
                    r.shown = r.seen;
                    r.light = light;
                    foreach (var x in r.renderers) x.enabled = r.seen;
                    foreach (var x in r.full) x.enabled = r.seen && !light;
                    foreach (var x in r.distant) x.enabled = r.seen && light;
                }
                if (r.near == r.lit) continue;
                r.lit = r.near;
                foreach (var l in r.lamps) l.enabled = r.near;                // behind glass the baked light is enough
            }
            started = true;
        }

        void SetClear(bool on)
        {
            if (on == clear) return;
            clear = on;
            foreach (var s in shades) s.enabled = !on;
            foreach (var p in panes)
            {
                var all = p.renderer.sharedMaterials;
                all[p.slot] = on ? clearGlass : mirrorGlass;
                p.renderer.sharedMaterials = all;
            }
        }

        /// <summary>
        /// Draws the rooms behind every window that faces the camera and is on the screen. All windows of a room are put together,
        /// so each room is looked at once. On High it goes one doorway further from there.
        /// </summary>
        void ThroughWindows(Vector3 eye)
        {
            int inside = At(eye);
            if (inside >= 0)
            {
                // From a room without windows nothing of the other side of the garden can be seen
                bool any = false;
                foreach (var w in windows) any |= rooms[w.room].seen;
                if (!any) return;
            }
            foreach (var r in rooms) r.view = default;
            var screen = new Rect(0, 0, 1, 1);
            foreach (var w in windows)
            {
                if (w.courtyard != inside >= 0) continue;                      // the house itself hides the others
                if (Vector3.Dot(eye - w.bounds.center, w.outward) <= 0) continue;
                var part = OnScreen(w.bounds, screen);
                if (part.width <= 0 || part.height <= 0) continue;
                var r = rooms[w.room];
                r.view = r.view.width <= 0 ? part : Rect.MinMaxRect(Mathf.Min(r.view.xMin, part.xMin), Mathf.Min(r.view.yMin, part.yMin), Mathf.Max(r.view.xMax, part.xMax), Mathf.Max(r.view.yMax, part.yMax));
            }
            int deep = Quality.Level >= 2 ? Deepest : Deepest + 1;
            for (int i = 0; i < rooms.Length; i++) if (rooms[i].view.width > 0) Look(i, rooms[i].view, deep, false);
        }

        const int Deepest = 4;

        void Look(int room, Rect window, int deep, bool near)
        {
            if (room >= 0)
            {
                rooms[room].seen = true;
                rooms[room].near |= near;
            }
            if (deep > Deepest) return;
            for (int i = 0; i < doorways.Length; i++)
            {
                var d = doorways[i];
                if (used[i] || d.a != room && d.b != room || !(d.glass && clear) && !Open(d)) continue;
                var part = OnScreen(d.bounds, window);
                if (part.width <= 0 || part.height <= 0) continue;
                used[i] = true;
                Look(d.a == room ? d.b : d.a, part, deep + 1, near);
                used[i] = false;
            }
        }

        static bool Open(Doorway d)
        {
            if (d.window) return false;
            if (d.shutters != null && d.shutters.Length > 0)
            {
                foreach (var s in d.shutters) if (s == null || s.Open > .01f) return true;
                return false;
            }
            if (d.doors == null || d.doors.Length == 0) return true;
            for (int i = 0; i < d.doors.Length; i++)
                if (d.doors[i] == null || Mathf.Abs(Mathf.DeltaAngle(d.doors[i].localEulerAngles.y, d.shut[i])) > .4f) return true;
            return false;
        }

        /// <summary>The part of the screen a doorway covers, cut to the part we already look through.</summary>
        Rect OnScreen(Bounds b, Rect window)
        {
            float x0 = 1, x1 = 0, y0 = 1, y1 = 0;
            int behind = 0;
            for (int i = 0; i < 8; i++)
            {
                var p = cam.WorldToViewportPoint(b.center + Vector3.Scale(b.extents, new Vector3((i & 1) * 2 - 1, (i & 2) - 1, (i & 4) / 2 - 1)));
                if (p.z < cam.nearClipPlane)
                {
                    behind++;
                    continue;
                }
                x0 = Mathf.Min(x0, p.x);
                x1 = Mathf.Max(x1, p.x);
                y0 = Mathf.Min(y0, p.y);
                y1 = Mathf.Max(y1, p.y);
            }
            if (behind == 8) return default;
            if (behind > 0) return window;                    // he stands in it
            return Rect.MinMaxRect(Mathf.Max(x0, window.xMin), Mathf.Max(y0, window.yMin), Mathf.Min(x1, window.xMax), Mathf.Min(y1, window.yMax));
        }
    }
}
