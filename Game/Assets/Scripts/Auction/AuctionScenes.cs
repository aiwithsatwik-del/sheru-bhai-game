using System.Collections;
using System.Linq;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// The films of the auction. Everything around Sheru is loud, and he is slow and calm in the middle of the picture.
    /// Every film can be skipped, and then ends in the same place. Places are counted from the middle of the hall: the stage is at -z.
    /// </summary>
    public partial class Auction
    {
        struct Shot
        {
            public Vector3 eye, look;
            public float lens;
            public Shot(Vector3 eye, Vector3 look, float lens) { this.eye = eye; this.look = look; this.lens = lens; }
        }

        System.Func<Shot> view, cut;
        float cutUntil;

        Vector3 P(float x, float y, float z) => transform.TransformPoint(new Vector3(x, y, z));
        Vector3 Head => sheru.Head.position;
        Vector3 Body => player.transform.position;
        /// <summary>The height of his eyes when he stands still. It does not bob with his steps.</summary>
        Vector3 Eyes => Body + Vector3.up * 1.55f * player.Size;

        void Cut(System.Func<Shot> shot, float seconds)
        {
            cut = shot;
            cutUntil = Clock + seconds;
        }

        void LateUpdate()
        {
            if (!Running || view == null) return;
            var s = cut != null && Clock < cutUntil ? cut() : view();
            // A camera on a shoulder is never quite still
            var drift = new Vector3(Mathf.PerlinNoise(Clock * .35f, 0) - .5f, Mathf.PerlinNoise(0, Clock * .35f) - .5f, 0) * .07f;
            var way = s.look - s.eye;
            var turn = way.sqrMagnitude > .001f ? Quaternion.LookRotation(way) : cam.transform.rotation;
            cam.transform.SetPositionAndRotation(s.eye + turn * drift, turn);
            cam.fieldOfView = s.lens;
        }

        // ------------------------------------------------------------ views

        Shot Watch() => new Shot(P(1.7f, 2.15f, 5.6f), P(-.3f, 1.35f, -8), 50);
        Shot SheruClose() => new Shot(Eyes + transform.TransformDirection(new Vector3(.55f, .02f, -1.75f)), Eyes, 34);
        static Shot Portrait(Person p) => new Shot(p.root.position + p.root.forward * 2.1f + p.root.right * .45f + Vector3.up * 1.6f, p.face.Head.position, 36);

        // ------------------------------------------------------------ tools

        /// <summary>Goes on for some seconds. each gets 0 to 1. A skip ends it at 1.</summary>
        IEnumerator For(float seconds, System.Action<float> each = null)
        {
            for (float t = 0; t < seconds && !skip; t += Step)
            {
                each?.Invoke(t / seconds);
                yield return null;
            }
            each?.Invoke(1);
        }

        void Say(Person p, AuctionBook.Said said) => Say(p.title, p.face, p.clips, said);

        float Say(string who, Face face, ClipPlayer clips, AuctionBook.Said said)
        {
            Speaker = who;
            Line = said.text;
            float seconds = Mathf.Max(face.Say(said.text, Resources.Load<AudioClip>("Voices/" + said.id)), 1 + said.text.Length * .045f);
            lineUntil = Clock + seconds + .3f;
            if (clips != player.clips) clips.Play(.25f, "talk_1", "idle", "breathing");
            return seconds + .3f;
        }

        float SheruSays(AuctionBook.Said said) => Say("Sheru Bhai", sheru, player.clips, said);

        void Everyone(params string[] names)
        {
            foreach (var p in crowd) p.clips.Play(.3f, names);
        }

        void Flash()
        {
            // Somebody in the crowd takes a picture. Soft, and never more than three in a second.
            flash.transform.position = crowd[Random.Range(0, crowd.Length)].root.position + Vector3.up * 1.6f;
            flash.intensity = 9;
        }

        /// <summary>He walks in his own time, and his feet do not slide.</summary>
        void Stroll(Vector3 to, float dt)
        {
            var at = player.transform.position;
            var way = to - at;
            way.y = 0;
            if (way.magnitude < .05f)
            {
                player.clips.Play(.35f, "idle", "breathing");
                return;
            }
            player.transform.rotation = Quaternion.RotateTowards(player.transform.rotation, Quaternion.LookRotation(way), 260 * dt);
            player.transform.position = Vector3.MoveTowards(at, new Vector3(to.x, at.y, to.z), player.walkSpeed * dt);
            player.clips.Move(player.walkSpeed / player.Size, .25f);
        }

        void Stand(Vector3 at, Quaternion turn)
        {
            player.transform.SetPositionAndRotation(at, turn);
            player.clips.Play(.3f, "idle", "breathing");
        }

        IEnumerator Hammer()
        {
            yield return For(.16f, t => gavel.localRotation = Quaternion.Euler(-60 * t, 0, 0));
            yield return For(.08f, t => gavel.localRotation = Quaternion.Euler(-60 * (1 - t), 0, 0));
            game.Thump(1);
        }

        // ------------------------------------------------------------ films

        IEnumerator Arrive()
        {
            InScene = true;
            skip = false;
            player.Teleport(door.position, door.rotation);
            Everyone("idle_look_around", "idle", "breathing");
            float total = Vector3.Distance(door.position, spot.position) / player.walkSpeed, next = 0;
            view = () => new Shot(Body + transform.TransformDirection(new Vector3(.5f, .55f, -3.1f)), Body + Vector3.up * 1.25f * player.Size, 42);
            Say(host, AuctionBook.Welcome);
            for (float t = 0; t < total + .4f && !skip; t += Time.deltaTime)
            {
                Stroll(spot.position, Time.deltaTime);
                if (t > total * .36f && t < total * .68f) view = () => new Shot(P(8.6f, 2.8f, 11), Eyes, 27);
                else if (t >= total * .68f) view = () => new Shot(Body + transform.TransformDirection(new Vector3(-.5f, 2, 3.3f)), P(0, 1.7f, -8), 46);
                if (Clock > next)
                {
                    next = Clock + Random.Range(.5f, 1.1f);
                    Flash();
                }
                yield return null;
            }
            Stand(spot.position, spot.rotation);
            view = SheruClose;
            if (!skip) yield return For(SheruSays(AuctionBook.Begin));
            InScene = false;
        }

        /// <summary>First the thing itself, from all sides, with its name and what it is worth.</summary>
        IEnumerator Present()
        {
            InScene = true;
            skip = false;
            if (Lot.IsCar)
            {
                car = MakeCar(Lot);
                car.transform.SetParent(table, true);
                car.transform.SetLocalPositionAndRotation(Vector3.up * .02f, Quaternion.identity);
            }
            else foreach (var o in shown) o.SetActive(o.name == Lot.id);
            bool tall = Lot.id == "clock" || Lot.id == "throne";
            float far = Lot.IsCar ? 6.4f : tall ? 3.4f : 2.5f, high = Lot.IsCar ? 1.5f : 1.7f, middle = Lot.IsCar ? .55f : 1.2f;
            view = () =>
            {
                float a = Mathf.Lerp(-38, 38, Mathf.PingPong(Clock * .14f, 1)) * Mathf.Deg2Rad;
                return new Shot(table.position + transform.TransformDirection(new Vector3(Mathf.Sin(a) * far, high, Mathf.Cos(a) * far)), table.position + Vector3.up * middle, 42);
            };
            Say(host, Lot.IsCar ? AuctionBook.Car : AuctionBook.Antique);
            StartCoroutine(Spin(Lot));
            yield return For(5);
            InScene = false;
        }

        IEnumerator Spin(AuctionLot lot)
        {
            while (Running && Lot == lot)
            {
                table.Rotate(0, 14 * Step, 0);
                yield return null;
            }
        }

        /// <summary>
        /// The bid that silences the room. Loud people, then nothing, then one quiet sentence. He never looks at anybody.
        /// </summary>
        IEnumerator AuraScene()
        {
            InScene = true;
            skip = false;
            Call = "";
            onPhone = false;
            foreach (var p in rivals.Concat(crowd).Append(host))
            {
                p.face.Quiet();
                p.clips.Play(.4f, "idle", "breathing");
            }
            Speaker = Line = "";
            // 1. Slow motion. The camera comes to him, he does not come to the camera.
            glow.enabled = true;
            game.SlowMoment(.3f, 2.8f);
            float start = Clock, next = 0;
            view = () => new Shot(Eyes + transform.TransformDirection(new Vector3(.3f, -.25f, -Mathf.Lerp(3.2f, 1.5f, Mathf.SmoothStep(0, 1, (Clock - start) / 2.8f)))), Eyes, 32);
            yield return For(2.8f, _ =>
            {
                if (Clock < next) return;
                next = Clock + .45f;
                Flash();
            });
            // 2. The number has to be understood first
            view = () => Portrait(host);
            game.Thump(.7f);
            yield return For(.9f);
            if (!skip) yield return For(Mathf.Max(1.6f, Say(host.title, host.face, host.clips, AuctionBook.Shock)));
            // 3. The one who was so sure sits down
            var loser = rivals.FirstOrDefault(r => r.lovesCars == Lot.IsCar) ?? rivals[0];
            loser.clips.Play(.15f, "dizzy_sit", "idle");
            view = () => new Shot(loser.root.position + loser.root.right * 2.6f + loser.root.forward * .5f + Vector3.up * 1.3f, loser.root.position + Vector3.up * .75f, 42);
            yield return For(1.8f);
            // 4. From the side, slowly. He still looks straight ahead.
            sheru.LookAt(null);
            float turn = Clock;
            view = () =>
            {
                float a = Mathf.Lerp(105, 160, Mathf.SmoothStep(0, 1, (Clock - turn) / 4)) * Mathf.Deg2Rad;
                return new Shot(Eyes + transform.TransformDirection(new Vector3(Mathf.Sin(a) * 1.9f, .02f, Mathf.Cos(a) * 1.9f)), Eyes, 32);
            };
            if (!skip) yield return For(.7f);
            if (!skip) yield return For(SheruSays(AuctionBook.Aura[Random.Range(0, AuctionBook.Aura.Length)]) + .3f);
            glow.enabled = false;
            InScene = false;
        }

        IEnumerator Win(bool withAura)
        {
            Buy();
            InScene = true;
            skip = false;
            view = () => Portrait(host);
            yield return For(Say(host.title, host.face, host.clips, AuctionBook.Sold) * .6f);
            yield return Hammer();
            Call = "SOLD TO SHERU BHAI";
            Everyone("dance_1", "idle_look_around", "idle");
            if (withAura) game.world.Fireworks(6);
            // From the stage: his new thing in front, and he behind it, not surprised at all
            float side = Lot.IsCar ? 3.6f : 1.5f, back = Lot.IsCar ? 4.4f : 2.4f;
            view = () => new Shot(table.position + transform.TransformDirection(new Vector3(side, 1.9f, -back)), Vector3.Lerp(table.position, Body, .45f) + Vector3.up * 1.1f, 48);
            yield return For(2.4f);
            view = SheruClose;
            if (!withAura && !skip) yield return For(SheruSays(AuctionBook.Won[Random.Range(0, AuctionBook.Won.Length)]));
            Everyone("idle", "breathing");
            foreach (var r in rivals) r.clips.Play(.5f, "idle", "breathing");
            Call = "";
            InScene = false;
        }

        IEnumerator Lose(Person winner)
        {
            InScene = true;
            skip = false;
            view = () => Portrait(host);
            if (winner == null)
            {
                yield return For(Say(host.title, host.face, host.clips, AuctionBook.NoBid));
                InScene = false;
                yield break;
            }
            yield return For(Say(host.title, host.face, host.clips, AuctionBook.Sold) * .6f);
            yield return Hammer();
            Call = "SOLD TO " + winner.title.ToUpperInvariant();
            view = () => Portrait(winner);
            if (!skip) yield return For(Say(winner.title, winner.face, winner.clips, AuctionBook.Rivals[winner.id][2]));
            winner.clips.Play(.3f, "idle", "breathing");
            Call = "";
            InScene = false;
        }

        /// <summary>Fireworks behind him, and he does not turn round.</summary>
        IEnumerator Leave()
        {
            InScene = true;
            skip = false;
            view = Watch;
            yield return For(Say(host.title, host.face, host.clips, AuctionBook.End));
            Everyone("dance_1", "wave", "idle_look_around", "idle");
            var tiger = rivals[0];
            view = () => Portrait(tiger);
            if (!skip) yield return For(Say(tiger.title, tiger.face, tiger.clips, AuctionBook.AskPrice));
            game.world.Fireworks(9);
            view = () => new Shot(Body + transform.TransformDirection(new Vector3(-.45f, .6f, 3.4f)), Body + Vector3.up * 1.3f * player.Size, 40);
            float total = Vector3.Distance(door.position, spot.position) / player.walkSpeed;
            bool said = false;
            for (float t = 0; t < total + .2f && !skip; t += Time.deltaTime)
            {
                Stroll(door.position, Time.deltaTime);
                if (!said && t > 1.6f)
                {
                    said = true;
                    SheruSays(AuctionBook.LastWord);
                }
                yield return null;
            }
            Stand(door.position, door.rotation * Quaternion.Euler(0, 180, 0));
            InScene = false;
        }
    }
}
