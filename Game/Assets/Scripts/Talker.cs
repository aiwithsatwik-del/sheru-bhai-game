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

        /// <summary>He has something important to say, so he is chosen before others who stand nearer.</summary>
        [System.NonSerialized] public bool wants;
        [System.NonSerialized] public int next;             // so he does not say the same thing twice in a row
        Quaternion home;

        void Awake() => home = transform.rotation;
        void Start()
        {
            if (clips != null) clips.Play(0, "idle", "breathing");
        }
        void OnEnable() => All.Add(this);
        void OnDisable() => All.Remove(this);

        public static Talker Closest(Vector3 from, float reach)
        {
            Talker best = null;
            float nearest = float.MaxValue;
            foreach (var t in All)
            {
                float d = Vector3.Distance(t.transform.position, from);
                if (d >= reach) continue;
                if (t.wants) d -= reach;
                if (d >= nearest) continue;
                nearest = d;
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
}
