using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SheruBhai
{
    /// <summary>
    /// Plays the films of the auction house from Resources/Auction/films.json: the cameras, and what everybody does and when.
    /// To change a film, change that file. Tools/auction_preview.py shows it as a rough video without Unity.
    /// Places are counted from the front door of the hall: x to the right when he looks out, y up, the stage at -z.
    /// It also has the light, the sound and what people hold in their hands.
    /// </summary>
    [DefaultExecutionOrder(55)]                      // after FollowCamera, before Rooms and ViewKeeper
    public class AuctionFilm : MonoBehaviour
    {
        [System.Serializable]
        class Shot
        {
            public string name, on, lookOn, ease;
            public float seconds, shake;
            public float[] eye, look, lens, orbit, radius, height;
        }

        [System.Serializable]
        class Act
        {
            public float at, to = 1, over, from;
            public string what, who, a;
        }

        [System.Serializable]
        class Film
        {
            public string name;
            public Shot[] shots;
            public Act[] acts;
        }

        [System.Serializable]
        class Book { public Film[] films; }

        public Transform seat, table, aim;                                   // his chair, the turning table, and the middle of what stands on it
        public Transform curtainLeft, curtainRight, doorLeft, doorRight;
        public Transform phone, hammerInHand, hammerOnDesk;
        public Transform[] boards;                                           // one for each rival
        public Transform[] pendulums;
        public GameObject doorShade, doorTrim;
        public Light spot, rim, stage, stageBack, doorway, portrait, flash, fillLeft, fillRight;
        public Volume lens;

        // Who "$bidder" and "$lover" in the films are now
        public Auction.Person Bidder, Lover;
        /// <summary>He has already said his sentence, so the film leaves it out.</summary>
        public bool SaidIt;
        public bool Aura => playing != null && playing.name == "aura";
        /// <summary>0 is a black screen.</summary>
        public float Fade { get; private set; } = 1;

        const float SeatedEyes = 1.3f, Dais = .14f, DaisRadius = 1.42f;
        static readonly Color RoomLamp = new Color(1, .78f, .52f) * 1.1f;
        static readonly HashSet<string> Loops = new HashSet<string> { "sit", "sit_boss", "sit_calm", "clap_sit", "clap_slow", "whisper", "photo", "ovation", "host_idle", "host_talk" };

        /// <summary>A number that goes to another number in its own time.</summary>
        class Slide
        {
            public float now, from, goal, began, over = .01f;
            public void To(float value, float seconds, float clock)
            {
                from = now;
                goal = value;
                began = clock;
                over = Mathf.Max(.01f, seconds);
            }
            public void Tick(float clock) => now = Mathf.Lerp(from, goal, Mathf.SmoothStep(0, 1, (clock - began) / over));
            public void Set(float value) => now = from = goal = value;
        }

        readonly Slide house = new Slide(), stageLight = new Slide(), spotLight = new Slide(), doorLight = new Slide(), curtain = new Slide(), doors = new Slide(), hush = new Slide(), fade = new Slide();
        readonly List<(float at, System.Action what)> later = new List<(float, System.Action)>();
        readonly Dictionary<string, AudioClip> sounds = new Dictionary<string, AudioClip>();
        Dictionary<string, Film> films;
        Auction auction;
        Game game;
        Player player;
        Face sheru;
        Camera cam;
        Film playing, cover, cut;
        float clock, began, cutBegan, coverBegan, slowUntil, slowTo, gold, musicLoud, musicGoal;
        int nextAct, nextCutAct;
        bool open, onPhone, closing;
        string sheruRest = "sit_calm";
        List<Vector2> path;
        float pathDone, pace;
        AudioSource music, crowd, effects;
        AudioClip nextMusic;
        float nextMusicFrom, under = 1;
        ParticleSystem dust, paper;
        Transform sheruHand, sheruKnuckle, sheruIndex, sheruLittle, hostHand, hostKnuckle, hostIndex, hostLittle;
        Transform[][] rivalHands;
        Quaternion leftShut, rightShut;
        Light[] roomLamps = new Light[0];
        ReflectionProbe mirror;                                              // what gold and lacquer in the hall reflect
        Transform[][] crowdHands;
        Transform[] crowdPhones;
        Vector3[] crowdHomes;
        float[] crowdUp;
        float[] roomPower;
        DepthOfField focus;
        int lightsPerThing;
        float shadowsFrom;
        /// <summary>For AuctionTest: "film,shot" on the screen now, and how far it is, 0 to 1.</summary>
        internal string Showing { get; private set; } = "";
        internal float Part { get; private set; }

        // ------------------------------------------------------------ beginning and end

        public void Setup(Auction owner)
        {
            auction = owner;
            game = Game.Instance;
            player = game.player;
            sheru = player.GetComponentInChildren<Face>(true);
            cam = game.follow.GetComponent<Camera>();
            films = JsonUtility.FromJson<Book>(Resources.Load<TextAsset>("Auction/films").text).films.ToDictionary(f => f.name);
            foreach (var f in films.Values) f.acts = f.acts.OrderBy(a => a.at).ToArray();
            (sheruHand, sheruKnuckle, sheruIndex, sheruLittle) = Hand(player.GetComponentInChildren<Animator>(true));
            (hostHand, hostKnuckle, hostIndex, hostLittle) = Hand(owner.host.root.GetComponentInChildren<Animator>(true));
            rivalHands = owner.rivals.Select(r => { var h = Hand(r.root.GetComponentInChildren<Animator>(true)); return new[] { h.Item1, h.Item2, h.Item3, h.Item4 }; }).ToArray();
            crowdHands = owner.crowd.Select(r => { var a = r.root.GetComponentInChildren<Animator>(true); return a == null || !a.isHuman ? new Transform[2] : new[] { a.GetBoneTransform(HumanBodyBones.LeftMiddleProximal), a.GetBoneTransform(HumanBodyBones.RightMiddleProximal) }; }).ToArray();
            phone.localScale = Vector3.one * 1.15f;                          // for big hands
            crowdPhones = owner.crowd.Select(_ => { var p = Instantiate(phone, phone.parent); p.gameObject.SetActive(false); return p; }).ToArray();
            crowdHomes = owner.crowd.Select(p => p.root.localPosition).ToArray();
            crowdUp = new float[owner.crowd.Length];
            leftShut = doorLeft.rotation;
            rightShut = doorRight.rotation;
            fade.Set(1);
            foreach (var l in Lights) l.enabled = false;
            phone.gameObject.SetActive(false);
            hammerInHand.gameObject.SetActive(false);
            foreach (var b in boards) b.gameObject.SetActive(false);
            lens.weight = 0;
            Curtains(1);
            float later = 0;
            foreach (var p in owner.Everybody) Rest(p, later += .77f);
        }

        IEnumerable<Light> Lights => new[] { spot, rim, stage, stageBack, doorway, portrait, flash, fillLeft, fillRight };

        /// <summary>His resting loop. Everybody begins it somewhere else, so they do not breathe together.</summary>
        void Rest(Auction.Person p, float from)
        {
            p.rest = p == auction.host ? "host_idle" : "sit";
            p.clips.Play(.01f, Full(p.rest), "idle", "breathing");
            p.clips.SkipTo(Full(p.rest), from % 4);
        }

        static string Full(string clip) => "auction_" + clip;

        static (Transform, Transform, Transform, Transform) Hand(Animator a) => a == null || !a.isHuman ? default :
            (a.GetBoneTransform(HumanBodyBones.RightHand), a.GetBoneTransform(HumanBodyBones.RightMiddleProximal), a.GetBoneTransform(HumanBodyBones.RightIndexProximal), a.GetBoneTransform(HumanBodyBones.RightLittleProximal));

        /// <summary>Before the first film.</summary>
        public void Open()
        {
            open = true;
            closing = false;
            clock = slowUntil = 0;
            doorTrim.SetActive(true);
            later.Clear();
            var clip = Resources.Load<AudioClip>("Auction/crowd");
            if (music == null)
            {
                music = Speaker("Music of the auction", true);
                crowd = Speaker("People in the hall", true);
                effects = Speaker("Sounds of the auction", false);
                crowd.clip = clip;
            }
            crowd.volume = 0;
            crowd.Play();
            game.Music.Hush = true;
            hush.Set(1);
            house.Set(.8f);
            stageLight.Set(0);
            spotLight.Set(0);
            doorLight.Set(0);
            curtain.Set(1);
            doors.Set(0);
            fade.Set(0);
            fade.To(1, .9f, clock);
            Fade = 0;
            foreach (var l in Lights) l.enabled = true;
            var rooms = FindObjectsByType<Rooms>().SelectMany(r => r.rooms).FirstOrDefault(r => r.name == "auctionhall");
            roomLamps = rooms != null ? rooms.lamps : new Light[0];
            roomPower = roomLamps.Select(l => l.intensity).ToArray();
            mirror = FindObjectsByType<ReflectionProbe>().Where(p => p.bounds.Contains(seat.position + Vector3.up)).OrderByDescending(p => p.importance).FirstOrDefault();
            foreach (var d in new[] { doorLeft, doorRight }) if (d.TryGetComponent<Rigidbody>(out var body)) body.isKinematic = true;
            if (dust == null)
            {
                dust = Particles("Gold dust", 260, -.012f, .03f);
                paper = Particles("Confetti", 420, .16f, .1f);
            }
            // The rooms of the game have one or two lights for each thing. A film needs more, and nothing else is drawn meanwhile.
            if (QualitySettings.GetQualityLevel() > 0 && GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset look)
            {
                lightsPerThing = look.maxAdditionalLightsCount;
                look.maxAdditionalLightsCount = 6;
                shadowsFrom = look.shadowDistance;                           // finer shadows for close pictures; the hall is not bigger
                look.shadowDistance = Mathf.Min(shadowsFrom, 20);
            }
            if (lens.profile.TryGet(out focus)) focus.active = QualitySettings.GetQualityLevel() >= 2;
        }

        AudioSource Speaker(string title, bool loop)
        {
            var o = new GameObject(title);
            o.transform.SetParent(transform, false);
            var s = o.AddComponent<AudioSource>();
            s.playOnAwake = false;
            s.spatialBlend = 0;
            s.loop = loop;
            return s;
        }

        /// <summary>After the last film everything is as it was before.</summary>
        public void Close()
        {
            if (!open) return;
            open = false;
            playing = cover = cut = null;
            later.Clear();
            path = null;
            closing = true;                                                  // the music fades on by itself
            musicGoal = 0;
            game.Music.Hush = false;
            foreach (var l in Lights) l.enabled = false;
            for (int i = 0; i < roomLamps.Length; i++) roomLamps[i].intensity = roomPower[i];
            foreach (var (d, shut) in new[] { (doorLeft, leftShut), (doorRight, rightShut) })
            {
                d.rotation = shut;
                if (d.TryGetComponent<Rigidbody>(out var body)) body.isKinematic = false;
            }
            Curtains(1);
            doorShade.SetActive(false);
            doorTrim.SetActive(false);
            slowUntil = 0;
            if (mirror != null) mirror.intensity = 1;
            for (int i = 0; i < crowdHomes.Length; i++)
            {
                crowdUp[i] = 0;
                auction.crowd[i].root.localPosition = crowdHomes[i];
                crowdPhones[i].gameObject.SetActive(false);
            }
            lens.weight = 0;
            gold = 0;
            fade.Set(1);
            Fade = 1;
            phone.gameObject.SetActive(false);
            hammerInHand.gameObject.SetActive(false);
            hammerOnDesk.gameObject.SetActive(true);
            foreach (var b in boards) b.gameObject.SetActive(false);
            GiveLightsBack();
            float from = 0;
            foreach (var p in auction.Everybody)
            {
                p.face.Quiet();
                p.face.Feel(Mood.Calm);
                p.face.LookAt(null);
                Rest(p, from += .77f);
            }
            sheru.Quiet();
            sheru.Feel(Mood.Calm);
            sheru.LookAt(null);
        }

        void GiveLightsBack()
        {
            if (lightsPerThing > 0 && GraphicsSettings.currentRenderPipeline is UniversalRenderPipelineAsset look)
            {
                look.maxAdditionalLightsCount = lightsPerThing;
                look.shadowDistance = shadowsFrom;
            }
            lightsPerThing = 0;
        }

        void OnDestroy() => GiveLightsBack();                                // in the editor this is a file, and must not stay changed

        // ------------------------------------------------------------ playing

        /// <summary>A whole film. If it is skipped, everything that would have happened is put in its last place at once.</summary>
        public IEnumerator Play(string name)
        {
            playing = films[name];
            cover = cut = null;
            began = clock;
            nextAct = 0;
            float seconds = playing.shots.Sum(s => s.seconds);
            while (clock - began < seconds && !auction.SkipAsked) yield return null;
            if (clock - began < seconds) Settle();
            // The picture stays with this film until the next one takes over
        }

        /// <summary>Quiet pictures of the hall one after the other, while people bid.</summary>
        public void Cover()
        {
            playing = null;
            cover = films["cover"];
            coverBegan = clock;
        }

        /// <summary>A short film in the middle of the bidding.</summary>
        public void Cut(string name)
        {
            cut = films[name];
            cutBegan = clock;
            nextCutAct = 0;
        }

        void Settle()
        {
            slowUntil = 0;
            foreach (var l in later.OrderBy(l => l.at).ToArray()) l.what();
            later.Clear();
            for (; nextAct < playing.acts.Length; nextAct++)
            {
                var a = playing.acts[nextAct];
                switch (a.what)
                {
                    case "light": Lamp(a.who).Set(a.to); break;
                    case "curtain": curtain.Set(a.to); break;
                    case "doors": doors.Set(a.to); break;
                    case "hush": hush.Set(a.to); break;
                    case "walk": path = null; break;
                    case "clip" when !Loops.Contains(a.a): break;
                    case "clip": case "phone": case "place": case "feel": case "look": case "music": case "gold": case "sold": Do(a, true); break;
                }
            }
            foreach (var s in new[] { house, stageLight, spotLight, doorLight, curtain, doors, hush }) s.Set(s.goal);
            foreach (var p in auction.Everybody)
            {
                p.face.Quiet();
                p.clips.Play(.3f, Full(p.rest), "idle", "breathing");
            }
            sheru.Quiet();
            auction.Hush();
            path = null;
            if (playing.name == "leave") return;
            Sit();
            effects.Stop();
        }

        /// <summary>Puts him in his chair at once.</summary>
        void Sit()
        {
            player.transform.SetPositionAndRotation(seat.position, seat.rotation);
            player.clips.Play(.3f, Full(sheruRest), "idle", "breathing");
        }

        IEnumerable<Auction.Person> Who(string who)
        {
            switch (who)
            {
                case "rivals": return auction.rivals;
                case "guests": return auction.crowd;
                case "room": return auction.rivals.Concat(auction.crowd);
                case "host": return new[] { auction.host };
                case "$bidder": return Bidder != null ? new[] { Bidder } : new Auction.Person[0];
                case "$lover": return Lover != null ? new[] { Lover } : new Auction.Person[0];
            }
            if (who.Length > 1 && who[0] == 'g' && int.TryParse(who.Substring(1), out int i)) return auction.crowd.Skip(i).Take(1);
            return auction.rivals.Where(r => r.id == who);
        }

        Slide Lamp(string who) => who switch { "house" => house, "stage" => stageLight, "spot" => spotLight, _ => doorLight };

        void Do(Act a, bool atOnce = false)
        {
            switch (a.what)
            {
                case "light": Lamp(a.who).To(a.to, a.over, clock); break;
                case "curtain": curtain.To(a.to, a.over, clock); break;
                case "doors": doors.To(a.to, a.over, clock); break;
                case "hush": hush.To(a.to, a.over, clock); break;
                case "fade": fade.To(a.to, a.over, clock); break;
                case "gold": gold = a.to; break;
                case "music": Music(a.who, a.from); break;
                case "sound": Sound(a.who, a.to); break;
                case "phone":
                    onPhone = a.to > .5f;
                    sheruRest = onPhone ? "sit_boss" : "sit_calm";
                    if (path == null && (player.clips.Playing == Full("sit_boss") || player.clips.Playing == Full("sit_calm"))) player.clips.Play(.8f, Full(sheruRest));
                    break;
                case "place":
                    path = null;
                    player.transform.SetPositionAndRotation(seat.position, seat.rotation);
                    player.clips.Restart(.01f, Full("sit_down"));
                    player.clips.SetSpeed(0);
                    break;
                case "walk":
                    path = a.who.Split(';').Select(s => s.Split(',')).Select(s => new Vector2(Number(s[0]), Number(s[1]))).ToList();
                    pathDone = 0;
                    pace = a.to;
                    player.transform.position = On(path[0]);
                    break;
                case "clip":
                    if (a.who == "sheru")
                    {
                        player.clips.Restart(a.a == "sit_down" ? .01f : .3f, Full(a.a));
                        player.clips.SetSpeed(1);
                        break;
                    }
                    Each(a, atOnce, p =>
                    {
                        if (Loops.Contains(a.a)) p.rest = a.a;
                        if (Loops.Contains(a.a)) p.clips.Play(.45f, Full(a.a), "idle", "breathing");
                        else p.clips.Restart(.22f, Full(a.a), "idle", "breathing");
                    });
                    break;
                case "feel":
                    System.Enum.TryParse(a.a, out Mood mood);
                    if (a.who == "sheru") sheru.Feel(mood);
                    else Each(a, atOnce, p => p.face.Feel(mood));
                    break;
                case "look":
                    var to = a.a == "sheru" ? sheru.Head : a.a == "table" ? aim : null;
                    if (a.who == "sheru") sheru.LookAt(to);
                    else Each(a, atOnce, p => p.face.LookAt(to));
                    break;
                case "say":
                    if (a.a == "Won" && SaidIt) break;
                    foreach (var p in a.who == "sheru" ? new Auction.Person[] { null } : Who(a.who)) auction.Tell(p, a.a);
                    break;
                case "flash": Flash(); break;
                case "slow":
                    slowTo = a.to;
                    slowUntil = clock + a.over;
                    break;
                case "bidword": auction.ShowBid(); break;
                case "sold": auction.ShowSold(); break;
                case "confetti": Confetti(); break;
                case "fireworks": game.world.Fireworks(9); break;
            }
        }

        static float Number(string s) => float.Parse(s.Trim(), System.Globalization.CultureInfo.InvariantCulture);

        /// <summary>A crowd never does anything all at once: each one a little later, up to "over" seconds.</summary>
        void Each(Act a, bool atOnce, System.Action<Auction.Person> what)
        {
            int i = 0;
            foreach (var p in Who(a.who))
            {
                float wait = a.over * Mathf.Repeat(i++ * .618f, 1);
                var who = p;
                if (atOnce || wait < .01f) what(who);
                else later.Add((clock + wait, () => what(who)));
            }
        }

        // ------------------------------------------------------------ each frame

        void Update()
        {
            foreach (var p in pendulums) p.localRotation = Quaternion.Euler(0, 0, Mathf.Sin(Time.time * Mathf.PI) * 5);
            if (closing) Fading();
            if (!open || Auction.Step <= 0) return;
            clock += Auction.Step;
            if (playing != null) Acts(playing, clock - began, ref nextAct);
            if (cut != null) Acts(cut, clock - cutBegan, ref nextCutAct);
            for (int i = 0; i < later.Count; i++)
            {
                if (later[i].at > clock) continue;
                var what = later[i].what;
                later.RemoveAt(i--);
                what();
            }
            if (clock < slowUntil) game.SlowMoment(slowTo, .001f);           // on the clock of the film, so a recording is slow for as long as the game
            foreach (var s in new[] { house, stageLight, spotLight, doorLight, curtain, doors, hush, fade }) s.Tick(clock);
            Fade = fade.now;
            Curtains(curtain.now);
            // Outwards. The left leaf hangs on his left when he looks out.
            doorLeft.rotation = leftShut * Quaternion.Euler(0, doors.now, 0);
            doorRight.rotation = rightShut * Quaternion.Euler(0, -doors.now, 0);
            doorShade.SetActive(doors.now < .4f);
            Walk();
            Resting();
            BesideChairs();
            Fading();
            Dust();
        }

        void Acts(Film f, float t, ref int next)
        {
            while (next < f.acts.Length && f.acts[next].at <= t) Do(f.acts[next++]);
        }

        /// <summary>When somebody has done his one thing, he goes back to sitting, clapping or whatever he did for longer.</summary>
        void Resting()
        {
            foreach (var p in auction.Everybody)
            {
                if (p == auction.host && p.rest == "host_talk" && !p.face.Talking) p.rest = "host_idle";
                if (p.clips.Playing != Full(p.rest) && (p.clips.Finished || p.rest == "host_idle" && p.clips.Playing == Full("host_talk"))) p.clips.Play(.45f, Full(p.rest), "idle", "breathing");
            }
            if (path != null || !player.clips.Finished) return;
            var now = player.clips.Playing;
            if (now != Full(sheruRest) && now != Full("stand_up") && now.StartsWith("auction_")) player.clips.Play(.45f, Full(sheruRest));
        }

        /// <summary>A place on the floor of the hall, on the round step under his chair, or outside.</summary>
        Vector3 On(Vector2 p)
        {
            float step = Dais * Mathf.Clamp01((DaisRadius + .3f - Vector2.Distance(p, new Vector2(0, -11.75f))) / .3f);
            return transform.TransformPoint(new Vector3(p.x, .2f + step, p.y));
        }

        /// <summary>He walks in his own time, and his feet do not slide.</summary>
        void Walk()
        {
            if (path == null) return;
            float dt = Time.deltaTime;
            pathDone += pace * dt;
            float left = pathDone;
            for (int i = 0; i + 1 < path.Count; i++)
            {
                float part = Vector2.Distance(path[i], path[i + 1]);
                bool last = i + 2 == path.Count;
                if (left > part && !last)
                {
                    left -= part;
                    continue;
                }
                var way = path[i + 1] - path[i];
                player.transform.position = On(Vector2.MoveTowards(path[i], path[i + 1], left));
                var turn = transform.rotation * Quaternion.LookRotation(new Vector3(way.x, 0, way.y));
                player.transform.rotation = pathDone < .1f ? turn : Quaternion.RotateTowards(player.transform.rotation, turn, 210 * dt);
                if (left >= part)
                {
                    path = null;
                    player.clips.Play(.35f, "idle", "breathing");
                    return;
                }
                break;
            }
            player.clips.Move(pace / player.Size, .25f);
        }

        /// <summary>
        /// A clip has its hips at one place, but nobody can stand where the cushion is. So whoever gets up goes a step forward, and
        /// while he sits down his feet stay where they are and his body goes back into the chair.
        /// </summary>
        void BesideChairs()
        {
            float picture = player.clips.Clock * 30, off = -1;
            if (player.clips.Playing == Full("sit_down")) off = .435f * (1 - Mathf.SmoothStep(0, 1, (picture - 6) / 28));
            else if (player.clips.Playing == Full("stand_up")) off = .25f * Mathf.SmoothStep(0, 1, (picture - 22) / 22);
            if (off >= 0 && path == null) player.transform.position = seat.position + seat.forward * off;
            for (int i = 0; i < crowdUp.Length; i++)
            {
                var root = auction.crowd[i].root;
                crowdUp[i] = Mathf.MoveTowards(crowdUp[i], auction.crowd[i].clips.Playing == Full("ovation") ? 1 : 0, Auction.Step / .5f);
                root.localPosition = crowdHomes[i] + root.localRotation * Vector3.forward * (.42f * Mathf.SmoothStep(0, 1, crowdUp[i]));
            }
        }

        void Curtains(float shut)
        {
            var size = new Vector3(Mathf.Lerp(.16f, 1, shut), 1, 1);
            curtainLeft.localScale = curtainRight.localScale = size;
        }

        // ------------------------------------------------------------ sound

        AudioClip Clip(string name)
        {
            if (!sounds.TryGetValue(name, out var clip)) sounds[name] = clip = Resources.Load<AudioClip>("Auction/" + name);
            return clip;
        }

        /// <summary>Tells AuctionTest which sound begins now, so the video can get the same ones.</summary>
        internal static System.Action<string, float, float> Heard;

        void Sound(string name, float loud)
        {
            Heard?.Invoke(name, loud, 0);
            if (name == "thump") game.Thump(loud);
            else if (Clip(name) != null) effects.PlayOneShot(Clip(name), loud);
        }

        void Music(string name, float from)
        {
            var clip = Clip(name);
            if (clip == null || music.clip == clip && musicGoal > 0 && from <= 0 && name == "music_bidding") return;
            nextMusic = clip;
            nextMusicFrom = from;
            musicGoal = 0;
        }

        void Fading()
        {
            if (music == null) return;
            float dt = Mathf.Min(Time.unscaledDeltaTime, .1f);
            musicLoud = Mathf.MoveTowards(musicLoud, musicGoal, dt * (closing ? .4f : 3));
            if (nextMusic != null && musicLoud <= 0)
            {
                Heard?.Invoke(nextMusic.name, 1, nextMusicFrom);
                music.clip = nextMusic;
                music.time = Mathf.Min(nextMusicFrom, nextMusic.length - .1f);
                music.Play();
                nextMusic = null;
                musicGoal = musicLoud = 1;
            }
            under = Mathf.MoveTowards(under, auction.Voice ? .4f : 1, dt * 3);
            music.volume = under * musicLoud * .55f * Mathf.Max(.25f, game.Music.Volume * 1.6f);
            crowd.volume = Mathf.MoveTowards(crowd.volume, open ? hush.now * .4f : 0, dt * .8f);
            if (!closing || musicLoud > 0 || crowd.volume > 0) return;
            closing = false;
            music.Stop();
            crowd.Stop();
        }

        // ------------------------------------------------------------ gold dust, confetti and cameras in the crowd

        ParticleSystem Particles(string title, int most, float weight, float size)
        {
            var o = new GameObject(title);
            o.transform.SetParent(transform, false);
            var p = o.AddComponent<ParticleSystem>();
            p.Stop();
            var main = p.main;
            main.maxParticles = most;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.gravityModifier = weight;
            main.startSize = size;
            var emission = p.emission;
            emission.enabled = false;
            var limit = p.limitVelocityOverLifetime;
            limit.enabled = true;
            limit.limit = weight > 0 ? 1.1f : .5f;
            limit.dampen = .12f;
            var noise = p.noise;
            noise.enabled = true;
            noise.strength = .35f;
            noise.frequency = .6f;
            var fades = p.sizeOverLifetime;
            fades.enabled = true;
            fades.size = new ParticleSystem.MinMaxCurve(1, new AnimationCurve(new Keyframe(0, 0), new Keyframe(.15f, 1), new Keyframe(.7f, 1), new Keyframe(1, 0)));
            var r = o.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = game.world.sparkMaterial;
            r.shadowCastingMode = ShadowCastingMode.Off;
            p.Play();
            return p;
        }

        float dustLeft;
        /// <summary>Gold dust rises slowly around his chair. Not on him, and nothing glows on his face.</summary>
        void Dust()
        {
            if (gold <= 0) return;
            dustLeft += 46 * gold * Time.deltaTime;
            for (; dustLeft > 1; dustLeft--)
            {
                float a = Random.Range(0, 2 * Mathf.PI), far = Random.Range(.95f, 2.3f);
                dust.Emit(new ParticleSystem.EmitParams
                {
                    position = seat.position + new Vector3(Mathf.Cos(a) * far, Random.Range(-.1f, 1.7f), Mathf.Sin(a) * far),
                    velocity = new Vector3(Random.Range(-.1f, .1f), Random.Range(.12f, .4f), Random.Range(-.1f, .1f)),
                    startLifetime = Random.Range(2.2f, 4.5f),
                    startSize = Random.Range(.012f, .034f),
                    startColor = Color.Lerp(new Color(1, .72f, .25f), new Color(1, .92f, .6f), Random.value)
                }, 1);
            }
        }

        void Confetti()
        {
            Color[] colours = { new Color(1, .78f, .25f), new Color(.95f, .16f, .22f), new Color(1, .95f, .85f), new Color(1, .6f, .12f) };
            foreach (float x in new[] { -7f, 7f })
                for (int i = 0; i < 190; i++)
                    paper.Emit(new ParticleSystem.EmitParams
                    {
                        position = transform.TransformPoint(new Vector3(x + Random.Range(-1f, 1f), 6.2f, -13.5f + Random.Range(-1.5f, 1.5f))),
                        velocity = new Vector3(-x * Random.Range(.2f, 1.3f), Random.Range(0, 2.5f), Random.Range(-1f, 6)),
                        startLifetime = Random.Range(3.5f, 6.5f),
                        startSize = Random.Range(.05f, .1f),
                        startColor = colours[Random.Range(0, colours.Length)]
                    }, 1);
        }

        /// <summary>Somebody in the crowd takes a picture. Soft, and never more than three in a second.</summary>
        void Flash()
        {
            flash.transform.position = auction.crowd[Random.Range(0, auction.crowd.Length)].root.position + Vector3.up * 1.35f;
            flash.intensity = 11;
            Sound("shutter", .5f);
        }

        // ------------------------------------------------------------ after the animation: light, hands and camera

        void LateUpdate()
        {
            if (!open) return;
            Lit();
            Hold();
            if (Auction.Step > 0) flash.intensity = Mathf.MoveTowards(flash.intensity, 0, 70 * Auction.Step);
            Film f = null;
            float t = 0;
            if (cut != null)
            {
                f = cut;
                t = clock - cutBegan;
                if (t > f.shots.Sum(s => s.seconds)) f = cut = null;
            }
            if (f == null && playing != null)
            {
                f = playing;
                t = Mathf.Min(clock - began, f.shots.Sum(s => s.seconds) - .001f);
            }
            if (f == null && cover != null)
            {
                f = cover;
                t = Mathf.Repeat(clock - coverBegan, f.shots.Sum(s => s.seconds));
            }
            if (f == null) return;
            int i = 0;
            while (i + 1 < f.shots.Length && t >= f.shots[i].seconds) t -= f.shots[i++].seconds;
            Showing = f.name + "," + f.shots[i].name;
            Part = Mathf.Clamp01(t / f.shots[i].seconds);
            Look(f.shots[i], Part);
        }

        /// <summary>The house lights go down like in a theatre. World sets these colours anew in each frame, so nothing has to be put back.</summary>
        void Lit()
        {
            Shader.SetGlobalColor("_RoomLamp", RoomLamp * Mathf.Lerp(.08f, 1, house.now));
            float air = Mathf.Lerp(.42f, .95f, house.now);
            RenderSettings.ambientSkyColor *= air;
            RenderSettings.ambientEquatorColor *= air;
            RenderSettings.ambientGroundColor *= air;
            for (int i = 0; i < roomLamps.Length; i++) roomLamps[i].intensity = roomPower[i] * house.now;
            spot.intensity = 32 * spotLight.now;
            rim.intensity = 46 * Mathf.Max(spotLight.now, .25f);
            stage.intensity = 85 * stageLight.now;
            stageBack.intensity = 34 * stageLight.now;
            doorway.intensity = 26 * doorLight.now;
            // The guests are never black, also in the dark: a little light comes back from the stage
            fillLeft.intensity = fillRight.intensity = 11 + 8 * house.now;
        }

        /// <summary>
        /// Holds a thing in a right hand. The fingers of each character are a little different, so the place comes from the knuckles:
        /// along is where the fingers go, across from the little finger to the index finger, and palm is the way the palm looks.
        /// </summary>
        static bool Grip(Transform hand, Transform knuckle, Transform index, Transform little, out Vector3 along, out Vector3 across, out Vector3 palm)
        {
            along = across = palm = Vector3.up;
            if (hand == null || knuckle == null || index == null || little == null) return false;
            along = (knuckle.position - hand.position).normalized;
            across = Vector3.ProjectOnPlane(index.position - little.position, along).normalized;
            palm = Vector3.Cross(along, across);
            return true;
        }

        void Hold()
        {
            var clip = player.clips.Playing;
            bool on = onPhone && path == null && (clip == Full("sit_boss") || clip == Full("flick"));
            if (phone.gameObject.activeSelf != on) phone.gameObject.SetActive(on);
            if (on && Grip(sheruHand, sheruKnuckle, sheruIndex, sheruLittle, out var along, out var across, out var palm))
                phone.SetPositionAndRotation(sheruKnuckle.position + palm * .045f + along * .06f, Quaternion.LookRotation(palm, along));
            on = auction.host.clips.Playing == Full("host_hammer") && auction.host.clips.Clock < 1.33f;      // after the blow it stays on the desk
            if (hammerInHand.gameObject.activeSelf != on)
            {
                hammerInHand.gameObject.SetActive(on);
                hammerOnDesk.gameObject.SetActive(!on);
            }
            if (on && Grip(hostHand, hostKnuckle, hostIndex, hostLittle, out along, out across, out palm))
                hammerInHand.SetPositionAndRotation(hostKnuckle.position + palm * .035f, Quaternion.LookRotation(along, across));
            for (int i = 0; i < crowdPhones.Length; i++)
            {
                // Whoever takes a picture has a phone between his hands, with the screen to himself
                Transform a = crowdHands[i][0], b = crowdHands[i][1];
                on = a != null && b != null && auction.crowd[i].clips.Playing == Full("photo") && Vector3.Distance(a.position, b.position) < .34f;
                if (crowdPhones[i].gameObject.activeSelf != on) crowdPhones[i].gameObject.SetActive(on);
                if (on) crowdPhones[i].SetPositionAndRotation((a.position + b.position) / 2 + Vector3.up * .03f, Quaternion.LookRotation(-auction.crowd[i].root.forward, auction.crowd[i].root.right));
            }
            for (int i = 0; i < boards.Length; i++)
            {
                on = auction.rivals[i].clips.Playing == Full("bid");
                if (boards[i].gameObject.activeSelf != on) boards[i].gameObject.SetActive(on);
                var h = rivalHands[i];
                if (on && Grip(h[0], h[1], h[2], h[3], out along, out across, out palm))
                    boards[i].SetPositionAndRotation(h[1].position + palm * .035f, Quaternion.LookRotation(along, across));
            }
        }

        static Vector3 Between(float[] v, float u) => v.Length < 6 ? new Vector3(v[0], v[1], v[2]) : Vector3.Lerp(new Vector3(v[0], v[1], v[2]), new Vector3(v[3], v[4], v[5]), u);
        static float One(float[] v, float u) => v.Length < 2 ? v[0] : Mathf.Lerp(v[0], v[1], u);
        static string Name(string s) => string.IsNullOrEmpty(s) ? null : s;

        /// <summary>A place counted from somebody: x to his right, y up from his feet, z in front of him.</summary>
        Vector3 From(string anchor, Vector3 v)
        {
            switch (anchor)
            {
                case "hall": return transform.TransformPoint(v);
                case "table": return table.position + transform.rotation * v;
                case "seat": return seat.TransformPoint(v);
                case "sheru": return player.transform.position + player.transform.rotation * v;
            }
            var p = Who(anchor).FirstOrDefault() ?? auction.host;
            return p.root.TransformPoint(v);
        }

        void Look(Shot s, float t)
        {
            float u = s.ease switch { "both" => Mathf.SmoothStep(0, 1, t), "in" => t * t, "out" => 1 - (1 - t) * (1 - t), _ => t };
            Vector3 eye, look = From(Name(s.lookOn) ?? s.on, Between(s.look, u));
            if (s.orbit != null && s.orbit.Length > 0)
            {
                float a = One(s.orbit, u) * Mathf.Deg2Rad, r = One(s.radius, u);
                eye = From(s.on, new Vector3(Mathf.Sin(a) * r, One(s.height, u), Mathf.Cos(a) * r));
            }
            else eye = From(s.on, Between(s.eye, u));
            var turn = Quaternion.LookRotation(look - eye);
            // A camera on a shoulder is never quite still
            float wild = 1 + s.shake * 1.6f, fast = clock * (.35f + s.shake * .5f);
            var drift = new Vector3(Mathf.PerlinNoise(fast, 0) - .5f, Mathf.PerlinNoise(0, fast) - .5f, 0) * .035f * wild;
            cam.transform.SetPositionAndRotation(eye + turn * drift, turn);
            cam.fieldOfView = One(s.lens, u);
            // A soft light from the side for the one we look at
            bool person = s.on != "hall" && s.on != "table" && s.on != "seat" && s.on != "sheru";
            bool him = !person && (s.on == "sheru" || path != null || s.name == "rise" || s.name == "chair" || s.name == "gone");      // the light also goes along when he walks
            bool dark = s.on == "kaal_bhai" || s.on == "black_panther";
            bool beside = s.on == "seat" && s.eye != null && s.eye.Length > 2 && Mathf.Abs(s.eye[0]) > .9f && s.eye[2] > 0;      // and a little from the side of the camera
            portrait.intensity = person ? (dark ? 12 : 8.5f) * (s.name != "paddle" ? 1 : dark ? .85f : .65f) : him ? 7 : beside ? 4 : 0;
            if (beside)
            {
                portrait.transform.position = From("seat", new Vector3(Mathf.Sign(s.eye[0]) * 1.5f, 2.3f, 1.9f));
                portrait.transform.rotation = Quaternion.LookRotation(From("seat", new Vector3(0, SeatedEyes, 0)) - portrait.transform.position);
            }
            if (him)
            {
                portrait.transform.position = player.transform.TransformPoint(new Vector3(1.2f, 2.7f, s.name == "gone" ? -2.4f : 2.4f) / Mathf.Max(.01f, player.transform.lossyScale.y));
                portrait.transform.rotation = Quaternion.LookRotation(player.transform.position + Vector3.up * 1.35f - portrait.transform.position);
            }
            bool thing = s.on == "table" || s.lookOn == "table";
            if (mirror != null) mirror.intensity = thing ? 1.7f : 1;                              // a dark hall makes gold brown
            if (person)
            {
                float side = s.eye[0] > 0 ? -1.25f : 1.25f;
                portrait.transform.position = From(s.on, new Vector3(side, 2.35f, 1.9f));
                portrait.transform.rotation = Quaternion.LookRotation(From(s.on, new Vector3(0, SeatedEyes, 0)) - portrait.transform.position);
            }
            // What is behind him becomes soft in the close pictures
            bool close = s.lens[s.lens.Length - 1] < 41 && s.on != "hall";
            lens.weight = focus != null && focus.active && close ? 1 : 0;
            if (lens.weight <= 0) return;
            // On the eyes. They are in front of the head bone, and a big lion's head is deep.
            bool low = s.on == "sheru" && s.look[1] < 1;                        // his shoes
            thing |= low;
            var head = thing ? look : s.on == "seat" || s.on == "sheru" ? sheru.Head.position : (Who(s.on).FirstOrDefault() ?? auction.host).face.Head.position;
            float away = Vector3.Dot(head - eye, cam.transform.forward) - (thing ? 0 : .13f);
            focus.focusDistance.Override(Mathf.Max(.5f, away));
            focus.focalLength.Override(thing ? s.on == "seat" ? 60 : 34 : 26 * Mathf.Sqrt(Mathf.Max(1, away) * 2.2f));
        }
    }
}
