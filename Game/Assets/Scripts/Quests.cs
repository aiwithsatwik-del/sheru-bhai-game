using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>Runs the quest that is on: gold markers in the world, counting, time and rewards. Failing costs nothing.</summary>
    public class Quests : MonoBehaviour
    {
        const string DoneKey = "quests_done", ReadKey = "quests_read";

        public Quest Now { get; private set; }
        public string Line { get; private set; } = "";            // what to do, for the top of the screen
        public string Clock { get; private set; } = "";
        public bool Hurry { get; private set; }
        public Vector3? Target { get; private set; }
        public event System.Action<string, string> Finished;      // name, words under it
        public event System.Action<string> Said;
        public event System.Action<Quest> Started;               // a quest begins
        public event System.Action<Quest, bool> Ended;           // it is over, and true if it was finished
        /// <summary>Which step of the quest he is at, from 0.</summary>
        public int Step => step;

        readonly HashSet<string> done = new HashSet<string>(), read = new HashSet<string>();
        readonly List<Fighter> rivals = new List<Fighter>();
        readonly List<Transform> marks = new List<Transform>();
        Game game;
        Material glow;
        Mesh beam, crown, ring;
        int step, reached;
        float count, left, lastNumber = -1;
        string lastClock;

        public void Begin(Game owner)
        {
            game = owner;
            Load(DoneKey, done);
            Load(ReadKey, read);
            glow = owner.world.sparkMaterial;
            beam = Beam();
            crown = Crown();
            ring = Ring();
            game.player.Did += Did;
        }

        // Not in Begin, because Sheru only gets his fighting when he wakes up, and that may be after the game
        void Start()
        {
            game.player.Fight.Lost += () =>
            {
                if (Now == null || Now.steps[step].kind != QuestStep.Kind.Fight) return;
                Said?.Invoke("You got dizzy! Rest a moment and try again");
                Stop();
            };
        }

        static void Load(string key, HashSet<string> into)
        {
            foreach (var id in PlayerPrefs.GetString(key, "").Split(',')) if (id != "") into.Add(id);
        }

        static void Save(string key, HashSet<string> from)
        {
            PlayerPrefs.SetString(key, string.Join(",", from));
            PlayerPrefs.Save();
        }

        public bool IsDone(Quest q) => done.Contains(q.id);

        public bool IsOpen(Quest q)
        {
            if (q.after != null) return q.after == "" || done.Contains(q.after) || IsDone(q);
            int i = QuestBook.All.IndexOf(q);
            return i <= 0 || IsDone(QuestBook.All[i - 1]) || IsDone(q);
        }

        /// <summary>Messages that have not been opened yet.</summary>
        public int Unread
        {
            get
            {
                int n = 0;
                foreach (var q in QuestBook.All) if (IsUnread(q)) n++;
                return n;
            }
        }

        public bool IsUnread(Quest q) => IsOpen(q) && !read.Contains(IsDone(q) ? q.id + "!" : q.id);

        public void MarkRead(Quest q)
        {
            bool changed = read.Add(q.id);
            if (IsDone(q)) changed |= read.Add(q.id + "!");
            if (changed) Save(ReadKey, read);
        }

        public void StartQuest(Quest q)
        {
            Stop();
            Now = q;
            step = 0;
            BeginStep();
            Started?.Invoke(q);
        }

        public void Stop() => End(false);

        void End(bool finished)
        {
            var q = Now;
            Clear();
            Now = null;
            Line = Clock = "";
            if (q != null) Ended?.Invoke(q, finished);
        }

        void Clear()
        {
            foreach (var m in marks) if (m != null) Destroy(m.gameObject);
            marks.Clear();
            foreach (var f in rivals) if (f != null && !f.Beaten) Destroy(f.gameObject);
            rivals.Clear();
            Target = null;
            Hurry = false;
        }

        void BeginStep()
        {
            Clear();
            var s = Now.steps[step];
            reached = 0;
            count = 0;
            left = s.seconds;
            lastNumber = -1;
            lastClock = null;
            Clock = "";
            if (s.kind == QuestStep.Kind.Fight)
            {
                for (int i = 0; i < s.amount && game.fighterPrefab != null; i++)
                {
                    var spot = OnGround(s.places[0] + Quaternion.Euler(0, i * 360 / s.amount, 0) * Vector3.forward * (s.amount > 1 ? 2.2f : 0));
                    var f = Instantiate(game.fighterPrefab, spot + Vector3.up * .1f, Quaternion.Euler(0, 180, 0)).GetComponent<Fighter>();
                    f.title = s.action;
                    f.skill = s.skill;
                    if (s.action != "Bodyguard") f.Tint(new Color(.62f, .5f, .55f));
                    rivals.Add(f);
                }
                return;
            }
            if (s.places == null) return;
            foreach (var p in s.places)
            {
                var at = OnGround(p);
                marks.Add(s.kind == QuestStep.Kind.Go ? Mark(beam, at, new Color(1, .76f, .2f, .55f), glow)
                    : s.kind == QuestStep.Kind.Race ? Mark(ring, at, new Color(1, .76f, .2f, .9f), glow)
                    : Mark(crown, at + Vector3.up * .9f, Color.white, game.goldMaterial));
            }
            if (s.kind == QuestStep.Kind.Race)
                for (int i = 0; i < marks.Count; i++)
                {
                    var before = i == 0 ? game.player.transform.position : s.places[i - 1];
                    var way = (i + 1 < marks.Count ? s.places[i + 1] : s.places[i]) - before;
                    way.y = 0;
                    if (way.sqrMagnitude > .1f) marks[i].rotation = Quaternion.LookRotation(way);
                    marks[i].gameObject.SetActive(i < 2);
                }
        }

        static Vector3 OnGround(Vector3 p)
        {
            p.y = Physics.Raycast(p + Vector3.up * 30, Vector3.down, out var hit, 60, ~(1 << 2), QueryTriggerInteraction.Ignore) ? hit.point.y : 0;
            return p;
        }

        Transform Mark(Mesh mesh, Vector3 at, Color color, Material material)
        {
            var o = new GameObject("Quest mark");
            o.transform.position = at;
            o.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = o.AddComponent<MeshRenderer>();
            r.sharedMaterial = material;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            if (material == glow)
            {
                var block = new MaterialPropertyBlock();
                block.SetColor("_Color", color);
                r.SetPropertyBlock(block);
            }
            return o.transform;
        }

        void Did(string action)
        {
            if (Now == null) return;
            var s = Now.steps[step];
            if (s.kind != QuestStep.Kind.Do || s.action != action) return;
            count++;
            if (action == "dance") game.CrowdDances(6);
            if (count >= s.amount) Next();
        }

        static bool Right(QuestStep.By by, Vehicle v) => by switch
        {
            QuestStep.By.Foot => v == null,
            QuestStep.By.Bike => v is Bike,
            QuestStep.By.Car => v is Car,
            _ => true
        };

        void Update()
        {
            if (Now == null || Time.timeScale == 0) return;
            var s = Now.steps[step];
            var v = game.player.Vehicle;
            var here = v != null ? v.transform.position : game.player.transform.position;
            bool right = Right(s.by, v);
            float number = 0;
            if (s.seconds > 0)
            {
                left -= Time.deltaTime;
                Hurry = left < 10;
                int t = Mathf.Max(0, Mathf.CeilToInt(left));
                string clock = $"{t / 60}:{t % 60:00}";
                if (clock != lastClock) Clock = lastClock = clock;
                if (left <= 0)
                {
                    Said?.Invoke("Time is up. Try again from your phone!");
                    Stop();
                    return;
                }
            }
            switch (s.kind)
            {
                case QuestStep.Kind.Go:
                    Target = s.places[0];
                    number = Mathf.Ceil(Flat(here, s.places[0]) / 5) * 5;
                    if (right && Flat(here, s.places[0]) < (v != null ? 6 : 3))
                    {
                        Next();
                        return;
                    }
                    break;
                case QuestStep.Kind.Race:
                    Target = s.places[reached];
                    number = reached;
                    if (right && Flat(here, s.places[reached]) < 8.5f)
                    {
                        marks[reached].gameObject.SetActive(false);
                        reached++;
                        game.Ding();
                        if (reached >= marks.Count)
                        {
                            Next();
                            return;
                        }
                        for (int i = reached; i < Mathf.Min(reached + 2, marks.Count); i++) marks[i].gameObject.SetActive(true);
                    }
                    break;
                case QuestStep.Kind.Collect:
                    float near = float.MaxValue;
                    for (int i = 0; i < marks.Count; i++)
                    {
                        if (marks[i] == null) continue;
                        marks[i].Rotate(0, 90 * Time.deltaTime, 0, Space.World);
                        float d = Flat(here, marks[i].position);
                        if (d < 2.4f)
                        {
                            Destroy(marks[i].gameObject);
                            marks[i] = null;
                            reached++;
                            game.Ding();
                            if (reached < marks.Count) continue;
                            Next();
                            return;
                        }
                        if (d >= near) continue;
                        near = d;
                        Target = marks[i].position;
                    }
                    number = reached;
                    break;
                case QuestStep.Kind.Wheelie:
                    bool up = v is Bike bike && bike.WheelieAngle > 14 && bike.Speed > 3;
                    count = up ? count + Time.deltaTime : 0;
                    number = Mathf.Floor(count * 10) / 10;
                    if (count >= s.amount)
                    {
                        Next();
                        return;
                    }
                    break;
                case QuestStep.Kind.Fight:
                    reached = 0;
                    Target = null;
                    foreach (var f in rivals)
                    {
                        if (f == null || f.Beaten) reached++;
                        else Target = f.transform.position;
                    }
                    number = reached;
                    if (reached >= rivals.Count)
                    {
                        Next();
                        return;
                    }
                    break;
                case QuestStep.Kind.Speed:
                    if (right && v != null && Mathf.Abs(v.Speed) * 3.6f >= s.amount)
                    {
                        Next();
                        return;
                    }
                    break;
            }
            number = right ? number : -2;
            if (Mathf.Approximately(number, lastNumber)) return;
            lastNumber = number;
            Line = s.kind switch
            {
                _ when !right && s.by == QuestStep.By.Bike => s.words + "  (you need the bike)",
                _ when !right && s.by == QuestStep.By.Car => s.words + "  (you need a car)",
                _ when !right => s.words + "  (get off first)",
                QuestStep.Kind.Go => $"{s.words}  {number:0} m",
                QuestStep.Kind.Race or QuestStep.Kind.Collect => $"{s.words}  {reached}/{s.places.Length}",
                QuestStep.Kind.Fight => $"{s.words}  {reached}/{s.amount:0}",
                QuestStep.Kind.Wheelie => $"{s.words}  {number:0.0}/{s.amount:0} s",
                _ => s.words
            };
        }

        static float Flat(Vector3 a, Vector3 b) => new Vector2(a.x - b.x, a.z - b.z).magnitude;

        void Next()
        {
            game.Ding();
            if (++step < Now.steps.Length)
            {
                BeginStep();
                return;
            }
            var q = Now;
            bool first = done.Add(q.id);
            Save(DoneKey, done);
            End(true);
            Reward(q, first);
        }

        internal void Reward(Quest q, bool first)
        {
            long reward = first ? q.rupees : q.rupees / 4;
            long before = game.Rupees;
            game.Earn(reward, "Quest: " + q.name);
            if (q.fireworks) game.world.Fireworks(12);
            Finished?.Invoke(q.name, Money.Change(game.Rupees - before));
        }

        // ------------------------------------------------------------ shapes. The glow fades from the middle of the picture (0.5) to its edge (1).

        static Mesh Make(List<Vector3> v, List<Vector2> u, List<int> t, bool normals)
        {
            var m = new Mesh();
            m.SetVertices(v);
            m.SetUVs(0, u);
            var white = new Color[v.Count];
            for (int i = 0; i < white.Length; i++) white[i] = Color.white;
            m.colors = white;
            m.SetTriangles(t, 0);
            if (normals)
            {
                m.RecalculateNormals();
                m.RecalculateTangents();
            }
            m.RecalculateBounds();
            return m;
        }

        /// <summary>A tall light with a bright foot, easy to see from far away.</summary>
        static Mesh Beam()
        {
            const int sides = 24;
            var v = new List<Vector3>();
            var u = new List<Vector2>();
            var t = new List<int>();
            foreach (var (radius, height) in new[] { (2.2f, 2.4f), (.7f, 26f) })
                for (int i = 0; i < sides; i++)
                {
                    int n = v.Count;
                    for (int k = 0; k < 2; k++)
                    {
                        float a = (i + k) * Mathf.PI * 2 / sides;
                        var side = new Vector3(Mathf.Sin(a) * radius, .05f, Mathf.Cos(a) * radius);
                        v.Add(side);
                        v.Add(side + Vector3.up * height);
                        u.Add(new Vector2(.5f, .5f));
                        u.Add(new Vector2(.5f, 1));
                    }
                    t.AddRange(new[] { n, n + 1, n + 2, n + 2, n + 1, n + 3 });
                }
            return Make(v, u, t, false);
        }

        /// <summary>A big ring standing over the road.</summary>
        static Mesh Ring()
        {
            const int sides = 40;
            var v = new List<Vector3>();
            var u = new List<Vector2>();
            var t = new List<int>();
            for (int i = 0; i <= sides; i++)
            {
                float a = i * Mathf.PI * 2 / sides;
                var way = new Vector3(Mathf.Sin(a), Mathf.Cos(a), 0);
                for (int k = 0; k < 3; k++)
                {
                    v.Add(way * (4.6f + k * .45f) + Vector3.up * 3.6f);
                    u.Add(new Vector2(.5f, k * .5f));
                }
                if (i == 0) continue;
                int n = i * 3;
                for (int k = 0; k < 2; k++) t.AddRange(new[] { n + k - 3, n + k - 2, n + k, n + k, n + k - 2, n + k + 1 });
            }
            return Make(v, u, t, false);
        }

        static Mesh Crown()
        {
            const int points = 6, sides = points * 2;
            var v = new List<Vector3>();
            var u = new List<Vector2>();
            var t = new List<int>();
            void Face(Vector3 a, Vector3 b, Vector3 c, Vector3 d)
            {
                int n = v.Count;
                v.AddRange(new[] { a, b, c, d });
                for (int i = 0; i < 4; i++) u.Add(new Vector2(i % 2, i / 2));
                t.AddRange(new[] { n, n + 1, n + 2, n + 2, n + 1, n + 3 });
            }
            Vector3 At(int i, float r, float y) => new Vector3(Mathf.Sin(i * Mathf.PI * 2 / sides) * r, y, Mathf.Cos(i * Mathf.PI * 2 / sides) * r);
            for (int i = 0; i < sides; i++)
            {
                float h0 = i % 2 == 0 ? .62f : .3f, h1 = i % 2 == 0 ? .3f : .62f;
                float o0 = i % 2 == 0 ? .5f : .42f, o1 = i % 2 == 0 ? .42f : .5f;
                Vector3 a = At(i, .38f, 0), b = At(i, o0, h0), c = At(i + 1, .38f, 0), d = At(i + 1, o1, h1);
                Vector3 ai = At(i, .33f, 0), bi = At(i, o0 - .05f, h0), ci = At(i + 1, .33f, 0), di = At(i + 1, o1 - .05f, h1);
                Face(c, d, a, b);
                Face(ai, bi, ci, di);
                Face(d, di, b, bi);
                Face(a, ai, c, ci);
            }
            return Make(v, u, t, true);
        }
    }
}
