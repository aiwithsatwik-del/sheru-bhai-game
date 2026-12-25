using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Sheru's fighting. Punch again and again: right, left, right, left hook, right elbow. Kick pushes away, kick after a punch is a
    /// roundhouse. Hold block to guard, block at the last moment to throw him off balance, dodge to slip away.
    /// </summary>
    public class PlayerFight : MonoBehaviour
    {
        const float Look = 7;
        static readonly Move[] Combo = { Move.Jab, Move.Cross, Move.Straight, Move.Hook, Move.Elbow };
        const float GetUp = 2.13f, BlockHit = .7f;                // seconds of the clips get_up and block_hit

        Player player;
        Move move;
        int combo;
        float startAt = -9, blockHitUntil, contactAt, blockAt = -9, dodgeUntil, stunUntil, dizzyUntil, lastHurt, roarReady;
        bool landed, punchNext, kickNext;
        Vector3 dash;

        public Fighter Target { get; private set; }
        public bool Blocking { get; private set; }
        public bool Dizzy => Time.time < dizzyUntil;
        bool Attacking => move != null && Time.time < startAt + move.seconds;
        /// <summary>His feet do not follow the stick now.</summary>
        public bool Busy => Attacking || Dizzy || Time.time < stunUntil || Time.time < dodgeUntil;
        /// <summary>Extra movement from lunges, dodges and hits.</summary>
        public Vector3 Dash => dash;
        public Vector2 Jolt { get; private set; }
        public event System.Action Lost;

        public void Begin(Player owner) => player = owner;

        /// <summary>Forgets the fight, because he is in the water now.</summary>
        public void Stop()
        {
            Target = null;
            move = null;
            combo = 0;
            Blocking = false;
            dash = Vector3.zero;
            Jolt = Vector2.zero;
            dizzyUntil = stunUntil = dodgeUntil = 0;
        }

        public void Tick(Vector3 wish)
        {
            float dt = Time.deltaTime;
            dash = Vector3.Lerp(dash, Vector3.zero, 1 - Mathf.Exp(-7 * dt));
            Jolt = Vector2.Lerp(Jolt, Vector2.zero, 1 - Mathf.Exp(-9 * dt));
            if (Target == null || Target.Beaten || !Attacking) Target = Fighter.Best(transform.position, wish.sqrMagnitude > .1f ? wish : transform.forward, Look);
            bool punch = GameInput.TakePunch(), kick = GameInput.TakeKick(), dodge = GameInput.TakeDodge();
            if (Dizzy)
            {
                if (Time.time > dizzyUntil - GetUp && player.clips.Play(.15f, "get_up")) return;
                Fx.Dizzy(transform.position + Vector3.up * (player.clips.Has("dizzy_sit") ? 1.15f : 1.9f) * player.Size);
                Blocking = false;
                return;
            }
            if (Time.time - lastHurt > 5) player.Heal(12 * dt);

            bool guard = GameInput.Block && !Attacking && Time.time > stunUntil && player.OnGround;
            if (guard && !Blocking)
            {
                blockAt = Time.time;
                blockHitUntil = 0;
            }
            if (guard && Time.time >= blockHitUntil) player.clips.Play(Time.time < blockAt + .1f ? .07f : .15f, "block", "fight_idle", "idle");
            Blocking = guard;

            if (Attacking)
            {
                punchNext |= punch;
                kickNext |= kick;
                if (!landed && Time.time >= contactAt) Land();
                if (!landed || Time.time < contactAt + .12f) return;
                // The next move may start before this one has fully ended, which makes a combo flow
                if (punchNext || kickNext) Attack(kickNext);
                return;
            }
            if (dodge && player.OnGround && Time.time > dodgeUntil + .25f)
            {
                var way = wish.sqrMagnitude > .1f ? wish.normalized : -transform.forward;
                dash = way * 7.5f;
                dodgeUntil = Time.time + .4f;
                player.clips.Restart(.05f, "dodge", "fight_idle", "idle");
                return;
            }
            if ((punch || kick) && player.OnGround && Time.time > stunUntil && Time.time > dodgeUntil - .1f) Attack(kick);
        }

        void Attack(bool kick)
        {
            bool chain = move != null && Time.time < startAt + move.seconds + .45f;
            if (Target != null && Target.Weak && chain && combo >= 1 && Near(2.4f)) move = Move.Finisher;
            else if (kick)
            {
                move = chain && combo > 0 ? Move.Roundhouse : Move.PushKick;
                combo = 0;
            }
            else
            {
                combo = chain && move != Move.Elbow && move != Move.Finisher ? combo % Combo.Length : 0;
                move = Combo[combo++];
            }
            startAt = Time.time;
            contactAt = startAt + move.contact;
            landed = punchNext = kickNext = false;
            player.clips.Restart(.06f, move.Clips);
            player.Tell("punch");
            if (Target == null) return;
            var way = Flat(Target.transform.position - transform.position);
            transform.rotation = Quaternion.LookRotation(way);
            float gap = way.magnitude - move.reach * .8f;                 // a small step in, so the glove really arrives
            if (gap > 0 && gap < 1.6f) dash = way.normalized * gap / Mathf.Max(.1f, move.contact) * 1.5f;
            Target.Warn();
            if (move == Move.Finisher) Game.Instance.SlowMoment(.35f, .8f);
        }

        bool Near(float reach) => Flat(Target.transform.position - transform.position).magnitude < reach;

        static Vector3 Flat(Vector3 v) => new Vector3(v.x, 0, v.z);

        void Land()
        {
            landed = true;
            bool any = false;
            foreach (var f in Fighter.All.ToArray())
            {
                var way = Flat(f.transform.position - transform.position);
                if (f.Beaten || way.magnitude > (move.reach + .2f) * player.Size || Vector3.Angle(transform.forward, way) > (move == Move.Roundhouse ? 75 : 45)) continue;
                bool through = f.TakeHit(move, transform.position, player.Size > 1.5f ? 2 : 1);
                Fx.Hit(f.transform.position - way.normalized * .3f + Vector3.up * (move.clip.StartsWith("kick") ? 1.1f : 1.5f), move.heavy && through);
                any |= through;
            }
            var ahead = transform.position + transform.forward * move.reach * .6f * player.Size + Vector3.up * 1.1f * player.Size;
            foreach (var c in Physics.OverlapSphere(ahead, .7f * player.Size))
            {
                if (!(c.GetComponentInParent<ICanBeHit>() is ICanBeHit soft)) continue;
                soft.Punched(move, transform.position);
                any = true;
                break;
            }
            if (!any) return;
            player.follow.Shake(move.heavy ? 1 : .4f);
            Game.Instance.Thump(move.heavy ? 1 : .6f);
            if (move != Move.Finisher) Game.Instance.SlowMoment(.06f, move.heavy ? .09f : .045f);          // the hit "sticks" for an instant
        }

        public void TakeHit(Fighter by, Move m, float strength)
        {
            if (player.Vehicle != null || player.Swim.InWater || Dizzy || Time.time < dodgeUntil) return;
            var way = Flat(transform.position - by.transform.position).normalized;
            bool front = Vector3.Angle(transform.forward, -way) < 80;
            if (Blocking && front)
            {
                bool perfect = Time.time - blockAt < .25f;
                dash += way * m.push * .4f;
                Jolt += new Vector2(4, 0);
                if (player.clips.Has("block_hit"))
                {
                    player.clips.Restart(.05f, "block_hit");          // he leans away behind his arms
                    blockHitUntil = Time.time + BlockHit;
                }
                Fx.Hit(transform.position - way * .4f + Vector3.up * 1.4f, false);
                Game.Instance.Thump(.35f);
                if (perfect) by.Parried();
                else player.Hurt(m.damage * strength * .15f);
                return;
            }
            lastHurt = Time.time;
            move = null;
            combo = 0;
            dash += way * m.push * .8f;
            Jolt += new Vector2(m.heavy ? 22 : 11, Random.Range(-14, 14f));
            stunUntil = Time.time + (m.heavy ? .5f : .25f);
            player.clips.Restart(.05f, m.heavy ? "hit_heavy" : "hit_light", "fight_idle", "idle");
            player.follow.Shake(m.heavy ? 1.3f : .7f);
            Fx.Hit(transform.position - way * .3f + Vector3.up * 1.5f, m.heavy);
            Game.Instance.Thump(m.heavy ? 1 : .7f);
            if (player.Hurt(m.damage * strength) > 0) return;
            dizzyUntil = Time.time + 4;
            player.clips.Play(.15f, "dizzy_sit", "fight_idle", "idle");
            player.Heal(60);
            Lost?.Invoke();
        }

        /// <summary>The lion roar pushes everyone near him off balance.</summary>
        public void Roar()
        {
            if (Time.time < roarReady) return;
            roarReady = Time.time + 10;
            foreach (var f in Fighter.All.ToArray())
                if (Flat(f.transform.position - transform.position).magnitude < 5) f.TakeHit(Move.Hook, transform.position, .7f);
        }
    }
}
