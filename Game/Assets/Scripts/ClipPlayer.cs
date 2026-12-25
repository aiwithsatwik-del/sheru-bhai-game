using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Animations;
using UnityEngine.Playables;

namespace SheruBhai
{
    /// <summary>
    /// Plays animation clips by name and blends between them. A new clip only has to be in the list, so
    /// there is no controller to edit. Clip names leave out the character: "idle", "walk", "bike_ride".
    /// </summary>
    [RequireComponent(typeof(Animator))]
    [DefaultExecutionOrder(5)]                       // after Player, or in a recording the sitting pose is put back over the new one
    public class ClipPlayer : MonoBehaviour
    {
        public AnimationClip[] clips;
        public ClipSpeeds speeds = new ClipSpeeds();

        class Track
        {
            public AnimationClip clip;
            public AnimationClipPlayable playable;
            public int input;
            public float weight, goal;
        }

        readonly Dictionary<string, Track> tracks = new Dictionary<string, Track>();
        PlayableGraph graph;
        AnimationMixerPlayable mixer;
        Track current;
        float fade = .2f, stride, beat;
        bool moving;
        Track walk, run, sprint;
        readonly HashSet<Track> withPhone = new HashSet<Track>();
        const string PhoneEnd = "_phone";
        const float CurveStride = 1.32f * 1.2f;         // metres for two steps in walk_left and walk_right

        /// <summary>While this is on, every clip that also exists as "name_phone" plays that way.</summary>
        public bool Phone { get; set; }
        /// <summary>How much of what can be seen now comes from phone clips, 0 to 1.</summary>
        public float PhoneWeight { get; private set; }
        /// <summary>Where he is in his walk: 0 is the left heel coming down, 1 the next time.</summary>
        public float Stride { get => stride; set => stride = Mathf.Repeat(value, 1); }

        /// <summary>The clip with this name, or its phone version while he holds the phone.</summary>
        bool Find(string clip, out Track t) => Phone && tracks.TryGetValue(clip + PhoneEnd, out t) || tracks.TryGetValue(clip, out t);

        /// <summary>Clips with a beginning that plays once. After it the rest goes round, from this second on.</summary>
        static readonly Dictionary<string, float> LoopFrom = new Dictionary<string, float> { ["dizzy_sit"] = .8f, ["jump_air"] = 16 / 30f };

        public string Playing { get; private set; } = "";
        public bool Has(string clip) => tracks.ContainsKey(clip);
        public bool Finished => current == null || !current.clip.isLooping && current.playable.GetTime() >= current.clip.length - .05f;

        StreetClock street;
        void Awake()
        {
            street.Prepare(this);
            var animator = GetComponent<Animator>();
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.CullCompletely;
            graph = PlayableGraph.Create(name);
            mixer = AnimationMixerPlayable.Create(graph, clips?.Length ?? 0);
            AnimationPlayableOutput.Create(graph, "pose", animator).SetSourcePlayable(mixer);
            for (int i = 0; clips != null && i < clips.Length; i++)
            {
                if (clips[i] == null) continue;
                var p = AnimationClipPlayable.Create(graph, clips[i]);
                graph.Connect(p, 0, mixer, i);
                var track = new Track { clip = clips[i], playable = p, input = i };
                tracks[ShortName(clips[i].name)] = track;
                if (clips[i].name.EndsWith(PhoneEnd)) withPhone.Add(track);
            }
            tracks.TryGetValue("walk", out walk);
            tracks.TryGetValue("run", out run);
            tracks.TryGetValue("sprint", out sprint);
            walk = walk ?? run ?? sprint;
            run = run ?? sprint ?? walk;
            sprint = sprint ?? run;
            if (tracks.Count > 0) graph.Play();
        }

        void OnDestroy()
        {
            if (graph.IsValid()) graph.Destroy();
        }

        /// <summary>"sheru_walk" becomes "walk".</summary>
        public static string ShortName(string clip)
        {
            int cut = clip.IndexOf('_');
            return cut < 0 ? clip : clip.Substring(cut + 1);
        }

        /// <summary>Plays the first clip in the list that exists. Returns false if none of them do.</summary>
        public bool Play(float fadeTime, params string[] names)
        {
            foreach (var n in names)
            {
                if (!Find(n, out var t)) continue;
                bool same = n == Playing && !moving && current != null;             // only the phone came or went
                Playing = n;
                if (t == current && !moving) return true;
                if (same) t.playable.SetTime(current.playable.GetTime());
                else if (t.weight < .01f || !t.clip.isLooping) t.playable.SetTime(0);
                t.playable.SetSpeed(1);
                foreach (var other in tracks.Values) other.goal = other == t ? 1 : 0;
                moving = false;
                current = t;
                fade = Mathf.Max(.01f, fadeTime);
                return true;
            }
            return false;
        }

        /// <summary>
        /// Walks, runs or sprints at any pace in metres per second. Two clips are mixed in step with each other,
        /// left foot with left foot, and one step always covers as much ground as the character does, so feet do not slide.
        /// </summary>
        public bool Move(float pace, float fadeTime, float turn = 0)
        {
            if (walk == null) return false;
            var straight = Find("walk", out var w) ? w : walk;
            // In a gentle curve some of the walk becomes the clip that turns. turn goes from -1, left, to 1, right.
            Track curve = null;
            float bend = Mathf.Clamp01(Mathf.Abs(turn));
            if (bend < .02f || !Find(turn < 0 ? "walk_left" : "walk_right", out curve)) bend = 0;
            float toRun = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(Mathf.Lerp(speeds.walk, speeds.run, .3f), Mathf.Lerp(speeds.walk, speeds.run, .9f), pace));
            float toSprint = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(Mathf.Lerp(speeds.run, speeds.sprint, .2f), Mathf.Lerp(speeds.run, speeds.sprint, .93f), pace));
            foreach (var t in tracks.Values) t.goal = 0;
            straight.goal += (1 - toRun) * (1 - bend);
            if (bend > 0) curve.goal += (1 - toRun) * bend;
            run.goal += toRun * (1 - toSprint);
            sprint.goal += toRun * toSprint;
            float length = (1 - toRun) * Mathf.Lerp(speeds.walk * straight.clip.length, CurveStride, bend)
                + toRun * (1 - toSprint) * speeds.run * run.clip.length
                + toRun * toSprint * speeds.sprint * sprint.clip.length;
            if (!moving && !keepStride && straight.weight + run.weight + sprint.weight < .05f) stride = 0;                                 // the first step is always the same foot
            stride = Mathf.Repeat(stride + Mathf.Clamp(pace / Mathf.Max(length, .1f), .35f, 3.4f) * Time.deltaTime, 1);
            keepStride = false;
            Step(straight);
            if (bend > 0) Step(curve);
            Step(run);
            Step(sprint);
            moving = true;
            fade = Mathf.Max(.01f, fadeTime);
            current = toRun < .5f ? straight : toSprint < .5f ? run : sprint;
            Playing = current == straight ? "walk" : current == run ? "run" : "sprint";
            return true;
        }

        bool keepStride;
        /// <summary>The next Move goes on from here instead of from the first step.</summary>
        public void GoOnFrom(float place)
        {
            Stride = place;
            keepStride = true;
        }

        /// <summary>Crawl at any speed. Both clips have the same hand in the water at the same moment, so they mix like walk and run.</summary>
        public bool Stroke(float pace, float normal, float fast, float fadeTime)
        {
            if (!tracks.TryGetValue("swim", out var easy)) return false;
            if (!tracks.TryGetValue("swim_fast", out var hard)) hard = easy;
            float power = hard == easy ? 0 : Mathf.SmoothStep(0, 1, Mathf.InverseLerp(normal * 1.05f, fast * .95f, pace));
            if (easy.weight + hard.weight < .05f) stride = 0;
            foreach (var t in tracks.Values) t.goal = 0;
            easy.goal += 1 - power;
            hard.goal += power;
            float length = (1 - power) * normal * easy.clip.length + power * fast * hard.clip.length;         // metres for one round of both arms
            stride = Mathf.Repeat(stride + Mathf.Clamp(pace / Mathf.Max(length, .1f), .4f, 1.8f) * Time.deltaTime, 1);
            Step(easy);
            if (hard != easy) Step(hard);
            moving = true;
            fade = Mathf.Max(.01f, fadeTime);
            current = power < .5f ? easy : hard;
            Playing = current == easy ? "swim" : "swim_fast";
            return true;
        }

        /// <summary>
        /// Mixes loops of the same length, all at the same moment, such as riding straight and leaning. The amounts are shares.
        /// Clips that are not there are left out. Returns false if none of them is.
        /// </summary>
        public bool Blend(string[] names, float[] amounts, float fadeTime)
        {
            Track most = null;
            float top = -1;
            string name = "";
            foreach (var t in tracks.Values) t.goal = 0;
            for (int i = 0; i < names.Length; i++)
            {
                if (!tracks.TryGetValue(names[i], out var t)) continue;
                t.goal = Mathf.Max(0, amounts[i]);
                if (t.goal <= top) continue;
                top = t.goal;
                most = t;
                name = names[i];
            }
            if (most == null) return false;
            if (top <= 0) most.goal = 1;
            beat = Mathf.Repeat(beat + Time.deltaTime / Mathf.Max(.1f, most.clip.length), 1);
            foreach (var n in names)
            {
                if (!tracks.TryGetValue(n, out var t)) continue;
                t.playable.SetSpeed(0);
                t.playable.SetTime(beat * t.clip.length);
            }
            moving = true;
            fade = Mathf.Max(.01f, fadeTime);
            current = most;
            Playing = name;
            return true;
        }

        /// <summary>How many seconds the clip that is playing has run.</summary>
        public float Clock => current == null ? 0 : (float)current.playable.GetTime();

        /// <summary>Seconds, or 0 if there is no such clip.</summary>
        public float Length(string clip) => tracks.TryGetValue(clip, out var t) ? t.clip.length : 0;

        void Step(Track t)
        {
            t.playable.SetSpeed(0);
            t.playable.SetTime(stride * t.clip.length);
        }

        /// <summary>Starts a clip again even if it is already playing.</summary>
        public bool Restart(float fadeTime, params string[] names)
        {
            if (!Play(fadeTime, names)) return false;
            current.playable.SetTime(0);
            return true;
        }

        /// <summary>Starts partway through, if this is the clip that is playing.</summary>
        public void SkipTo(string clip, float seconds)
        {
            if (Playing == clip) current.playable.SetTime(seconds);
        }

        public void SetSpeed(float speed)
        {
            if (current != null && !moving) current.playable.SetSpeed(speed);
        }

        bool byHand;

        void Update()
        {
            if (current == null) return;
            if (!street.Step(this,graph,out float delta)) return;
            // A recording takes longer than the film. Clips go by real time, so there they have to be moved by hand.
            if (!byHand && Time.captureFramerate > 0)
            {
                if (name.Contains("sheru")) Debug.Log("SHERU: clips are recorded by hand and not by " + graph.GetTimeUpdateMode());
                graph.SetTimeUpdateMode(DirectorUpdateMode.Manual);
                byHand = true;
            }
            if (!moving && LoopFrom.TryGetValue(Playing, out float from) && current.playable.GetTime() >= current.clip.length)
                current.playable.SetTime(from + (current.playable.GetTime() - current.clip.length));
            float sum = 0;
            foreach (var t in tracks.Values)
            {
                t.weight = Mathf.MoveTowards(t.weight, t.goal, delta / fade);
                sum += t.weight;
            }
            float phone = 0;
            foreach (var t in tracks.Values)
            {
                mixer.SetInputWeight(t.input, t.weight / Mathf.Max(sum, .0001f));
                if (withPhone.Contains(t)) phone += t.weight;
            }
            PhoneWeight = phone / Mathf.Max(sum, .0001f);
            if (byHand) graph.Evaluate(Time.deltaTime);
            else street.Evaluate(graph,delta);
        }
    }

    /// <summary>How fast a character's moving clips were animated, in metres per second. The scene builder reads them from clips.csv.</summary>
    [System.Serializable]
    public class ClipSpeeds
    {
        public float walk = 1.5f, run = 4.9f, sprint = 7.5f;

        /// <summary>Reads lines such as "sheru_walk,...". The column that names speed is found from the first line.</summary>
        public void Read(string csv)
        {
            var lines = csv.Split('\n');
            var head = lines[0].Split(',');
            int column = System.Array.FindIndex(head, h => h.ToLowerInvariant().Contains("speed") || h.ToLowerInvariant().Contains("m/s"));
            if (column < 0) return;
            float w = 0, r = 0, s = 0;
            foreach (var line in lines)
            {
                var cells = line.Split(',');
                if (cells.Length <= column || !float.TryParse(cells[column].Trim(), System.Globalization.NumberStyles.Float,
                    System.Globalization.CultureInfo.InvariantCulture, out var value) || value <= .1f) continue;
                var name = ClipPlayer.ShortName(cells[0].Trim().Replace(".fbx", ""));
                if (name == "walk") w = value;
                else if (name == "run") r = value;
                else if (name == "sprint") s = value;
            }
            if (w + r + s <= 0) return;
            // A missing clip is replaced by its neighbour, the same way as in ClipPlayer, so it needs that speed
            walk = w > 0 ? w : r > 0 ? r : s;
            run = r > 0 ? r : s > 0 ? s : walk;
            sprint = s > 0 ? s : run;
        }
    }
}
