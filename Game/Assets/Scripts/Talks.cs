using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>Somebody Sheru can talk to. "who" picks the conversations in TalkBook.</summary>
    public class Talker : MonoBehaviour
    {
        public static readonly List<Talker> All = new List<Talker>();

        public string who = "guard_gate", title = "Bodyguard";
        public Face face;
        public ClipPlayer clips;

        [System.NonSerialized] public int next;             // so he does not say the same thing twice in a row
        Quaternion home;

        void Awake() => home = transform.rotation;
        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);

        public static Talker Closest(Vector3 from, float reach)
        {
            Talker best = null;
            foreach (var t in All)
            {
                float d = Vector3.Distance(t.transform.position, from);
                if (d >= reach) continue;
                reach = d;
                best = t;
            }
            return best;
        }

        /// <summary>Turns to somebody, or back to where he stood.</summary>
        public void Turn(Transform to, float dt)
        {
            var goal = home;
            if (to != null)
            {
                var way = to.position - transform.position;
                way.y = 0;
                if (way.sqrMagnitude > .01f) goal = Quaternion.LookRotation(way);
            }
            transform.rotation = Quaternion.RotateTowards(transform.rotation, goal, 200 * dt);
        }
    }

    /// <summary>
    /// Runs conversations: who may be talked to, whose turn it is, and what the faces do. It also gives Sheru his moods.
    /// A line's sound is Resources/Voices/ID, for example Voices/sheru_013. Until it exists the line is text only.
    /// </summary>
    public class Talks : MonoBehaviour
    {
        const float Reach = 2.6f, TooFar = 4.5f;

        public Talker Near { get; private set; }
        public Talker With { get; private set; }
        public string Speaker { get; private set; } = "";
        public string Line { get; private set; } = "";

        readonly List<Talker> turningBack = new List<Talker>();
        Game game;
        Face sheru;
        Conversation talk;
        int line;
        float until;

        public void Begin(Game owner)
        {
            game = owner;
            sheru = owner.player.GetComponentInChildren<Face>(true);
        }

        public void Roar()
        {
            if (sheru != null) sheru.Roar(1.5f);
        }

        void Update()
        {
            var player = game.player;
            float dt = Time.deltaTime;
            for (int i = turningBack.Count - 1; i >= 0; i--)
            {
                var t = turningBack[i];
                if (t != null && t != With)
                {
                    var before = t.transform.rotation;
                    t.Turn(null, dt);
                    if (Quaternion.Angle(before, t.transform.rotation) > .01f || dt <= 0) continue;
                }
                turningBack.RemoveAt(i);
            }
            bool free = player.Vehicle == null && player.Fight.Target == null && !player.Fight.Dizzy;
            Near = free ? Talker.Closest(player.transform.position, Reach * Mathf.Max(1, player.Size)) : null;
            bool pressed = GameInput.TakeTalk();
            if (With == null)
            {
                if (sheru != null) sheru.Feel(player.Fight.Target != null ? Mood.Angry : player.Fight.Dizzy ? Mood.Sad : Mood.Calm);
                if (pressed && Near != null) Open(Near);
                return;
            }
            if (!free || Vector3.Distance(With.transform.position, player.transform.position) > TooFar * Mathf.Max(1, player.Size))
            {
                Close();
                return;
            }
            With.Turn(player.transform, dt);
            if (!pressed && Time.time < until) return;
            if (++line < talk.lines.Length) Speak();
            else Close();
        }

        void Open(Talker t)
        {
            talk = TalkBook.Pick(t, game);
            if (talk == null) return;
            With = t;
            line = 0;
            if (sheru != null) sheru.LookAt(t.face != null ? t.face.Head : t.transform);
            if (t.face != null) t.face.LookAt(sheru != null ? sheru.Head : game.player.transform);
            if (!turningBack.Contains(t)) turningBack.Add(t);
            Speak();
        }

        void Speak()
        {
            var l = talk.lines[line];
            bool his = l.sheru;
            var speaks = his ? sheru : With.face;
            var listens = his ? With.face : sheru;
            Speaker = his ? "Sheru Bhai" : With.title;
            Line = l.text;
            if (listens != null)
            {
                listens.Quiet();
                listens.Feel(l.mood == Mood.Happy ? Mood.Happy : Mood.Calm);
            }
            float seconds = 0;
            if (speaks != null)
            {
                speaks.Feel(l.mood);
                seconds = speaks.Say(l.text, Resources.Load<AudioClip>("Voices/" + l.id));
            }
            until = Time.time + Mathf.Max(seconds, 1 + Letters(l.text) * .07f) + .45f;       // always long enough to read
            if (his) game.player.Act(seconds, "talk_1", "talk_2");
            else if (With.clips != null) With.clips.Play(.25f, "talk_1", "idle", "breathing");
        }

        /// <summary>Letters without the Telugu signs attached to them, which add no width to read.</summary>
        static int Letters(string text)
        {
            int count = 0;
            foreach (char c in text) if (char.IsLetterOrDigit(c)) count++;
            return count;
        }

        void Close()
        {
            Speaker = Line = "";
            if (sheru != null)
            {
                sheru.Quiet();
                sheru.LookAt(null);
            }
            if (With != null)
            {
                if (With.face != null)
                {
                    With.face.Quiet();
                    With.face.LookAt(null);
                    With.face.Feel(Mood.Calm);
                }
                if (With.clips != null && !game.EveryoneDances) With.clips.Play(.3f, "idle", "breathing");
            }
            With = null;
            talk = null;
        }
    }
}
