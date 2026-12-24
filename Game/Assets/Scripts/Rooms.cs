using System;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// The rooms inside the mansion. Only the room around the camera and the rooms it can see through open doorways
    /// are drawn, so nine full rooms cost about as much as one or two.
    /// Town buildings also have "near": from further away nothing inside is drawn, and dark glass stands behind the windows.
    /// </summary>
    public class Rooms : MonoBehaviour
    {
        [Serializable]
        public class Room
        {
            public string name;
            public Bounds bounds;
            public Renderer[] renderers;
            public Light[] lamps;
            [NonSerialized] public bool seen, shown = true;
        }

        [Serializable]
        public class Doorway
        {
            public int a, b;                     // -1 is the garden
            public Bounds bounds;
            public Transform[] doors;            // it only opens the view while one of these stands open
            public RollDoor[] shutters;          // the same for doors that roll up
        }

        public Room[] rooms;
        public Doorway[] doorways;
        public float near;                       // 0 means always
        public Renderer[] shades;                // dark glass for when the rooms are switched off

        Camera cam;
        Bounds all;
        bool shaded = true;
        readonly bool[] used = new bool[64];

        void Start()
        {
            cam = Game.Instance.follow.GetComponent<Camera>();
            all = rooms[0].bounds;
            foreach (var r in rooms) all.Encapsulate(r.bounds);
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
            foreach (var r in rooms) r.seen = false;
            bool close = near <= 0 || all.SqrDistance(cam.transform.position) < near * near;
            if (close) Look(At(cam.transform.position), new Rect(0, 0, 1, 1), 0);
            if (shades != null && shaded == close)
            {
                shaded = !close;
                foreach (var s in shades) s.enabled = shaded;
            }
            foreach (var r in rooms)
            {
                if (r.seen == r.shown) continue;
                r.shown = r.seen;
                foreach (var x in r.renderers) x.enabled = r.seen;
                foreach (var l in r.lamps) l.enabled = r.seen;
            }
        }

        void Look(int room, Rect window, int deep)
        {
            if (room >= 0) rooms[room].seen = true;
            if (deep > 4) return;
            for (int i = 0; i < doorways.Length; i++)
            {
                var d = doorways[i];
                if (used[i] || d.a != room && d.b != room || !Open(d)) continue;
                var part = OnScreen(d.bounds, window);
                if (part.width <= 0 || part.height <= 0) continue;
                used[i] = true;
                Look(d.a == room ? d.b : d.a, part, deep + 1);
                used[i] = false;
            }
        }

        static bool Open(Doorway d)
        {
            if (d.shutters != null && d.shutters.Length > 0)
            {
                foreach (var s in d.shutters) if (s == null || s.Open > .01f) return true;
                return false;
            }
            if (d.doors == null || d.doors.Length == 0) return true;
            foreach (var t in d.doors) if (t == null || Mathf.Abs(Mathf.DeltaAngle(t.localEulerAngles.y, 0)) > .4f) return true;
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
