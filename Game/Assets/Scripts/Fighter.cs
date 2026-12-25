using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Somebody who fights back. He walks up, circles, guards, shows that a punch is coming, hits, staggers when he
    /// is hit, and in the end sits down dizzy. Nobody is hurt: a moment later he gets up and walks away.
    /// </summary>
    [RequireComponent(typeof(CharacterController))]
    public class Fighter : MonoBehaviour
    {
        enum State { Watch, WindUp, Attack, Block, Stagger, Down }

        public static readonly List<Fighter> All = new List<Fighter>();
        static Fighter turn;                              // only one attacks at a time, so a group stays fair

        public ClipPlayer clips;
        public Transform model;
        public string title = "Bodyguard";
        public float skill = .4f;                         // 0 is easy, 1 is hard

        const float Full = 100;
        CharacterController body;
        Face face;
        State state;
        Move move;
        float until, contactAt, nextAttack, circle = 1, pressure, health = Full, downAt;
        bool landed;
        Vector3 slide;
        Vector2 jolt;

        public float Health => health / Full;
        public bool Beaten => state == State.Down;
        public bool Weak => health <= 22;

        void Awake()
        {
            body = GetComponent<CharacterController>();
            nextAttack = Time.time + Random.Range(1.2f, 2.5f);
            circle = Random.value < .5f ? -1 : 1;
            face = GetComponentInChildren<Face>(true);
            if (face != null) face.Feel(Mood.Angry);
        }

        void OnEnable() => All.Add(this);
        void OnDisable()
        {
            All.Remove(this);
            if (turn == this) turn = null;
        }

        public void Tint(Color color)
        {
            var block = new MaterialPropertyBlock();
            block.SetColor("_Tint", color);
            foreach (var r in GetComponentsInChildren<Renderer>(true)) r.SetPropertyBlock(block);
        }

        /// <summary>The one Sheru is fighting now: near, and best in front of him.</summary>
        public static Fighter Best(Vector3 from, Vector3 ahead, float reach)
        {
            Fighter best = null;
            float least = float.MaxValue;
            foreach (var f in All)
            {
                if (f.Beaten) continue;
                var d = f.transform.position - from;
                d.y = 0;
                if (d.magnitude > reach) continue;
                float score = d.magnitude + Vector3.Angle(ahead, d) * .012f;
                if (score >= least) continue;
                least = score;
                best = f;
            }
            return best;
        }

        void Set(State next, float seconds)
        {
            state = next;
            until = Time.time + seconds;
            if (next != State.WindUp && next != State.Attack && turn == this) turn = null;
        }

        void Update()
        {
            var player = Game.Instance.player;
            float dt = Time.deltaTime;
            slide = Vector3.Lerp(slide, Vector3.zero, 1 - Mathf.Exp(-6 * dt));
            jolt = Vector2.Lerp(jolt, Vector2.zero, 1 - Mathf.Exp(-9 * dt));
            var way = player.transform.position - transform.position;
            way.y = 0;
            float far = way.magnitude;
            var step = Vector3.zero;
            float tip = 0;

            if (state != State.Down && far > .1f && state != State.Stagger)
                transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(way), 1 - Mathf.Exp(-8 * dt));

            switch (state)
            {
                case State.Watch:
                    bool busy = player.Vehicle != null || player.Fight.Dizzy || player.Swim.InWater;
                    if (far > 2.6f || busy) step = busy && (far < 6 || player.Swim.InWater) ? Vector3.zero : way.normalized * (far > 6 ? 3 : 1.6f);
                    else if (far < 1.25f) step = -way.normalized * 1.2f;
                    else step = Vector3.Cross(Vector3.up, way.normalized) * circle * .8f;
                    Walk(step);
                    if (Random.value < dt * .3f) circle = -circle;
                    if (busy || Time.time < nextAttack || turn != null && turn != this) break;
                    if (far > 2.6f) break;
                    turn = this;
                    float pick = Random.value;
                    move = pick < .4f ? Move.Jab : pick < .65f ? Move.Cross : pick < .82f ? Move.PushKick : pick < .93f ? Move.Hook : Move.Roundhouse;
                    clips.Play(.12f, "fight_idle", "idle");
                    Set(State.WindUp, Mathf.Lerp(.5f, .24f, skill));
                    break;
                case State.WindUp:
                    tip = -9;                                       // he leans back first, so the player can see it coming
                    if (far > move.reach) step = way.normalized * 2.6f;
                    if (Time.time < until) break;
                    clips.Restart(.06f, move.Clips);
                    contactAt = Time.time + move.contact;
                    landed = false;
                    Set(State.Attack, move.seconds);
                    break;
                case State.Attack:
                    if (!landed && Time.time >= contactAt)
                    {
                        landed = true;
                        if (far < move.reach + .15f && Vector3.Angle(transform.forward, way) < 50) player.Fight.TakeHit(this, move, Mathf.Lerp(.5f, 1, skill));
                    }
                    if (far > 1.2f && Time.time < contactAt) step = way.normalized * 1.6f;
                    if (Time.time < until) break;
                    nextAttack = Time.time + Random.Range(.7f, 2.2f) * Mathf.Lerp(1.4f, .7f, skill);
                    Set(State.Watch, 0);
                    break;
                case State.Block:
                case State.Stagger:
                    if (Time.time < until) break;
                    Set(State.Watch, 0);
                    break;
                case State.Down:
                    if (Time.time < downAt + 4.8f || !clips.Play(.15f, "get_up")) Fx.Dizzy(transform.position + Vector3.up * (clips.Has("dizzy_sit") ? 1.15f : .5f));
                    if (Time.time > downAt + 7) Destroy(gameObject);
                    break;
            }
            pressure = Mathf.Max(0, pressure - dt * .5f);
            if (body.enabled) body.Move((step + slide + Vector3.down * 5) * dt);
            bool falls = state == State.Down && !clips.Has("dizzy_sit");       // until the clip is there he lies down
            var goal = Quaternion.Euler(falls ? -84 : tip - jolt.x, jolt.y, 0);
            model.localRotation = Quaternion.Slerp(model.localRotation, goal, 1 - Mathf.Exp(-(falls ? 7 : 20) * dt));
        }

        void Walk(Vector3 step)
        {
            if (step.sqrMagnitude < .05f)
            {
                clips.Play(.2f, "fight_idle", "idle");
                return;
            }
            var local = transform.InverseTransformDirection(step);
            if (local.z > 2 && clips.Move(step.magnitude, .15f)) return;
            string side = Mathf.Abs(local.x) > Mathf.Abs(local.z) ? local.x > 0 ? "fight_step_right" : "fight_step_left" : local.z > 0 ? "fight_step_forward" : "fight_step_back";
            if (clips.Has(side)) clips.Play(.15f, side);
            else clips.Move(step.magnitude, .15f);
        }

        /// <summary>Sheru starts a move. A good fighter sees it and lifts his guard.</summary>
        public void Warn()
        {
            if (state != State.Watch || Random.value > .12f + skill * .4f + pressure * .15f) return;
            clips.Play(.08f, "block", "fight_idle", "idle");
            Set(State.Block, .55f);
        }

        /// <returns>True if it got through his guard.</returns>
        public bool TakeHit(Move m, Vector3 from, float strength)
        {
            if (state == State.Down) return false;
            var way = transform.position - from;
            way.y = 0;
            way.Normalize();
            bool blocked = state == State.Block && m != Move.Finisher;
            health -= m.damage * strength * (blocked ? .15f : 1);
            slide += way * m.push * (blocked ? .5f : 1);
            if (blocked)
            {
                jolt += new Vector2(4, 0);
                if (clips.Has("block_hit")) clips.Restart(.05f, "block_hit");
                until = Mathf.Max(until, Time.time + .6f);
                nextAttack = Mathf.Min(nextAttack, Time.time + .5f);          // he answers after a block
                return false;
            }
            pressure += 1;
            jolt += new Vector2(m.heavy ? 26 : 13, m.clip == "punch_3" ? 28 : Random.Range(-10, 10f));
            if (health <= 0)
            {
                Set(State.Down, 99);
                downAt = Time.time;
                if (face != null) face.Feel(Mood.Sad);
                jolt = Vector2.zero;
                body.enabled = false;
                clips.Play(.15f, "dizzy_sit", "idle");
                return true;
            }
            clips.Restart(.05f, m.heavy ? "hit_heavy" : "hit_light", "fight_idle", "idle");
            Set(State.Stagger, m.heavy ? .75f : .34f);
            return true;
        }

        /// <summary>Sheru blocked at the last moment.</summary>
        public void Parried()
        {
            jolt += new Vector2(22, 0);
            clips.Restart(.05f, "hit_heavy", "fight_idle", "idle");
            Set(State.Stagger, 1.1f);
        }
    }
}
