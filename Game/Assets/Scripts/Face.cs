using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    public enum Mood { Calm, Happy, Sad, Angry, Surprised }

    /// <summary>
    /// Moves a character's face: talking, blinking, moods and looking at somebody. The shapes come from Tools/face/face.py.
    /// With a sound file the mouth follows the loudness of the voice. Without one it follows the letters alone, so
    /// every line already works before voices are recorded. Nothing runs while the character is off the screen.
    /// </summary>
    public class Face : MonoBehaviour
    {
        enum S { Jaw, Wide, Round, Bite, Smile, Sad, BlinkLeft, BlinkRight, BrowUp, BrowDown, Count }

        static readonly string[] names =
        {
            "jaw_open", "mouth_wide", "mouth_round", "mouth_bite", "smile", "sad", "blink_left", "blink_right", "brow_up", "brow_down"
        };

        /// <summary>One sound of a word: how the mouth looks and for how long.</summary>
        public struct Sound
        {
            public float start, seconds, jaw, wide, round, bite;
        }

        class Part
        {
            public SkinnedMeshRenderer skin;
            public readonly int[] index = new int[(int)S.Count];
        }

        const float SideLimit = 25, UpLimit = 12;        // further than this opens a gap at some collars

        readonly List<Part> parts = new List<Part>();
        readonly float[] now = new float[(int)S.Count], want = new float[(int)S.Count], shown = new float[(int)S.Count];
        readonly List<Sound> sounds = new List<Sound>();
        static readonly float[] samples = new float[256];

        AudioSource voice;
        AudioClip said;
        Transform head, neck, lookAt;
        Quaternion headBase, headMade, neckBase, neckMade;
        Mood mood;
        float clock, length, nextBlink, blinkAt = -1, roarUntil, side, up, loud, beat;
        int at;
        bool talking;

        public bool Talking => talking;
        public Transform Head => head != null ? head : transform;

        void Awake()
        {
            foreach (var skin in GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var mesh = skin.sharedMesh;
                if (mesh == null || mesh.blendShapeCount == 0) continue;
                var p = new Part { skin = skin };
                for (int s = 0; s < names.Length; s++)
                {
                    p.index[s] = -1;
                    for (int i = 0; i < mesh.blendShapeCount; i++)
                        if (mesh.GetBlendShapeName(i).EndsWith(names[s], System.StringComparison.Ordinal)) p.index[s] = i;
                }
                parts.Add(p);
                foreach (int shape in p.index)
                    if (shape >= 0) skin.SetBlendShapeWeight(shape, 0);
            }
            if (TryGetComponent<Animator>(out var animator) && animator.isHuman)
            {
                head = animator.GetBoneTransform(HumanBodyBones.Head);
                neck = animator.GetBoneTransform(HumanBodyBones.Neck);
            }
            nextBlink = Time.time + Random.Range(1f, 4f);
        }

        public void Feel(Mood next) => mood = next;

        /// <summary>Turns the head to somebody. Null looks straight ahead again.</summary>
        public void LookAt(Transform who) => lookAt = who;

        /// <summary>Says a line and returns how many seconds it takes. The sound may be missing. Up to "near" metres away it is at full loudness.</summary>
        public float Say(string line, AudioClip clip = null, float near = 4)
        {
            length = Spell(line, sounds);
            clock = 0;
            at = 0;
            loud = 1;
            talking = sounds.Count > 0;
            if (voice != null) voice.Stop();
            said = clip;
            if (clip == null) return length;
            if (voice == null)
            {
                voice = gameObject.AddComponent<AudioSource>();
                voice.playOnAwake = false;
                voice.spatialBlend = .8f;
            }
            voice.minDistance = near;
            voice.maxDistance = near * 7.5f;
            // The letters are stretched over the recording, and the loudness does the exact timing
            float stretch = clip.length / Mathf.Max(length, .01f);
            for (int i = 0; i < sounds.Count; i++)
            {
                var s = sounds[i];
                s.start *= stretch;
                s.seconds *= stretch;
                sounds[i] = s;
            }
            length = clip.length;
            voice.clip = clip;
            voice.Play();
            return length;
        }

        public void Quiet()
        {
            talking = false;
            if (voice != null) voice.Stop();
        }

        public void Roar(float seconds) => roarUntil = Time.time + seconds;

        bool OnScreen()
        {
            foreach (var p in parts) if (p.skin.isVisible) return true;
            return false;
        }

        void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (dt <= 0) return;
            if (talking && (clock += dt) > length) talking = false;
            if (parts.Count == 0 || !OnScreen()) return;

            for (int i = 0; i < want.Length; i++) want[i] = 0;
            Moods();
            if (talking) Speak();
            bool roars = Time.time < roarUntil;
            if (roars)
            {
                want[(int)S.Jaw] = 1;
                want[(int)S.Wide] = .25f;
                want[(int)S.Round] = want[(int)S.Bite] = want[(int)S.Smile] = 0;
                want[(int)S.BrowDown] = 1;
            }
            for (int i = 0; i < want.Length; i++) now[i] = Mathf.Lerp(now[i], want[i], 1 - Mathf.Exp(-(i <= (int)S.Bite ? roars ? 12 : 26 : 8) * dt));
            Blink();
            Show();
            Look(dt);
        }

        void Moods()
        {
            switch (mood)
            {
                case Mood.Happy:
                    want[(int)S.Smile] = .8f;
                    want[(int)S.BrowUp] = .25f;
                    break;
                case Mood.Sad:
                    want[(int)S.Sad] = .9f;
                    break;
                case Mood.Angry:
                    want[(int)S.BrowDown] = 1;
                    want[(int)S.Sad] = .25f;
                    break;
                case Mood.Surprised:
                    want[(int)S.BrowUp] = 1;
                    want[(int)S.Jaw] = .18f;
                    break;
            }
        }

        void Speak()
        {
            bool filmed = Time.captureFramerate > 0 && said != null && clock < said.length;      // a recording is slower than the sound, so it reads the file
            if (filmed || voice != null && voice.isPlaying)
            {
                if (filmed) said.GetData(samples, Mathf.Min((int)(clock * said.frequency), Mathf.Max(0, said.samples - samples.Length)));
                else
                {
                    clock = voice.time;
                    voice.GetOutputData(samples, 0);
                }
                float sum = 0;
                foreach (var s in samples) sum += s * s;
                loud = Mathf.Lerp(loud, Mathf.Clamp(Mathf.Sqrt(sum / samples.Length) * 9, 0, 1.35f), .5f);
            }
            while (at < sounds.Count - 1 && clock >= sounds[at + 1].start) at++;
            var a = sounds[at];
            if (clock < a.start || clock > a.start + a.seconds) return;      // a pause between words
            float jaw = a.jaw * loud;
            want[(int)S.Jaw] = Mathf.Max(jaw, mood == Mood.Surprised ? .1f : 0);
            want[(int)S.Wide] = a.wide;
            want[(int)S.Round] = a.round;
            want[(int)S.Bite] = a.bite;
            want[(int)S.Smile] *= 1 - a.round * .7f;
            // Brows and head move a little with strong sounds, as people do
            beat = Mathf.Lerp(beat, jaw, .12f);
            want[(int)S.BrowUp] = Mathf.Min(1, want[(int)S.BrowUp] + beat * .6f);
        }

        void Blink()
        {
            if (blinkAt < 0 && Time.time > nextBlink)
            {
                blinkAt = Time.time;
                nextBlink = Time.time + (Random.value < .15f ? .3f : Random.Range(2.2f, 5.5f));
            }
            float closed = 0;
            if (blinkAt >= 0)
            {
                float t = (Time.time - blinkAt) / .2f;            // shuts faster than it opens
                closed = t < .35f ? t / .35f : Mathf.Max(0, 1 - (t - .35f) / .65f);
                if (t >= 1) blinkAt = -1;
            }
            now[(int)S.BlinkLeft] = now[(int)S.BlinkRight] = closed;
        }

        void Show()
        {
            for (int s = 0; s < now.Length; s++)
            {
                if (Mathf.Abs(now[s] - shown[s]) < .006f && (now[s] > .006f || shown[s] == 0)) continue;
                shown[s] = now[s] < .006f ? 0 : now[s];
                foreach (var p in parts) if (p.index[s] >= 0) p.skin.SetBlendShapeWeight(p.index[s], shown[s] * 100);
            }
        }

        void Look(float dt)
        {
            if (head == null) return;
            float toSide = 0, toUp = 0;
            if (lookAt != null)
            {
                var way = transform.InverseTransformDirection(lookAt.position - head.position);
                float angle = Mathf.Atan2(way.x, way.z) * Mathf.Rad2Deg;
                if (Mathf.Abs(angle) < 110)                       // nobody looks through his own back
                {
                    toSide = Mathf.Clamp(angle, -SideLimit, SideLimit);
                    toUp = Mathf.Clamp(-Mathf.Atan2(way.y, new Vector2(way.x, way.z).magnitude) * Mathf.Rad2Deg, -UpLimit, UpLimit);
                }
            }
            if (talking) toUp += (beat - .2f) * 6;
            side = Mathf.Lerp(side, toSide, 1 - Mathf.Exp(-6 * dt));
            up = Mathf.Lerp(up, toUp, 1 - Mathf.Exp(-6 * dt));
            if (Mathf.Abs(side) + Mathf.Abs(up) < .05f) return;
            if (neck != null) Turn(neck, .4f, ref neckBase, ref neckMade);
            Turn(head, neck != null ? .6f : 1, ref headBase, ref headMade);
        }

        /// <summary>Adds to the pose of the clip. If no clip has moved the bone since last time, the old turn is taken away first.</summary>
        void Turn(Transform bone, float share, ref Quaternion rest, ref Quaternion made)
        {
            if (bone.localRotation == made) bone.localRotation = rest;
            rest = bone.localRotation;
            bone.rotation = Quaternion.AngleAxis(side * share, transform.up) * Quaternion.AngleAxis(up * share, transform.right) * bone.rotation;
            made = bone.localRotation;
        }

        // ---------------------------------------------------------------- from letters to mouth shapes

        static readonly string[] pairs = { "th", "sh", "ch", "ph", "wh", "ck", "ee", "ea", "oo", "ou", "ow", "ai", "ay", "qu" };

        /// <summary>Turns Telugu or English words, also mixed in one line, into mouth shapes. Returns the length in seconds.</summary>
        public static float Spell(string line, List<Sound> into)
        {
            into.Clear();
            float t = .05f;
            string s = line.ToLowerInvariant();
            for (int i = 0; i < s.Length; i++)
            {
                char c = s[i];
                if (c == '[')                                      // acting directions are not spoken
                {
                    int end = s.IndexOf(']', i);
                    if (end > 0) { i = end; continue; }
                }
                if (IsTelugu(c))
                {
                    i = Telugu(s, i, ref t, into);
                    continue;
                }
                if (!char.IsLetterOrDigit(c))
                {
                    t += c == '.' || c == '!' || c == '?' || c == '…' ? .3f : c == ',' || c == ':' || c == ';' ? .18f : c == ' ' ? .035f : 0;
                    continue;
                }
                string p = c.ToString();
                if (i + 1 < s.Length)
                {
                    string two = s.Substring(i, 2);
                    if (System.Array.IndexOf(pairs, two) >= 0) { p = two; i++; }
                    else if (two[0] == two[1]) i++;                // a double letter is one sound
                }
                bool last = i + 1 >= s.Length || !char.IsLetter(s[i + 1]);
                if (p == "e" && last && i >= 2 && char.IsLetter(s[i - 1]) && "aeiou".IndexOf(s[i - 1]) < 0 && char.IsLetter(s[i - 2])) continue;   // the silent e in "bike"
                var m = Shape(p);
                if (last && m.seconds > .09f) m.seconds *= 1.25f;
                m.start = t;
                t += m.seconds;
                into.Add(m);
            }
            return t + .15f;
        }

        // Telugu is written in syllables: a consonant carries an "a" unless a vowel sign or the joiner (virama) follows it.
        const char Virama = '\u0C4D', Anusvara = '\u0C02';

        static bool IsTelugu(char c) => c >= '\u0C00' && c <= '\u0C7F' && !char.IsDigit(c);
        static bool IsConsonant(char c) => c >= '\u0C15' && c <= '\u0C39' || c >= '\u0C58' && c <= '\u0C5A';
        static bool IsVowelSign(char c) => c >= '\u0C3E' && c <= '\u0C4C';

        /// <summary>Speaks the letter at i with everything attached to it. Returns the place of its last character.</summary>
        static int Telugu(string s, int i, ref float t, List<Sound> into)
        {
            char c = s[i];
            char next = i + 1 < s.Length ? s[i + 1] : ' ';
            if (IsConsonant(c))
            {
                var m = Consonant(c);
                if (next == Virama)
                {
                    i++;
                    if (i + 1 < s.Length && s[i + 1] == c) m.seconds *= .7f;       // a double letter is one sound, held longer
                    Add(m, ref t, into);
                    return i;
                }
                Add(m, ref t, into);
                if (IsVowelSign(next))
                {
                    i++;
                    Add(Vowel(next), ref t, into);
                }
                else Add(Vowel('\u0C05'), ref t, into);
            }
            else if (c == Anusvara)                                // "m" before lip sounds and at the end of a word, else "n"
                Add(Consonant(next >= '\u0C2A' && next <= '\u0C2E' || !IsTelugu(next) ? '\u0C2E' : '\u0C28'), ref t, into);
            else if (c >= '\u0C05' && c <= '\u0C14' || IsVowelSign(c)) Add(Vowel(c), ref t, into);
            return i;
        }

        static void Add(Sound m, ref float t, List<Sound> into)
        {
            m.start = t;
            t += m.seconds;
            into.Add(m);
        }

        /// <summary>Takes a vowel letter or its sign.</summary>
        static Sound Vowel(char c)
        {
            switch (c)
            {
                case '\u0C05': return M(.08f, .42f, .1f);                                  // a
                case '\u0C06': case '\u0C3E': return M(.15f, .7f, .1f);                    // aa
                case '\u0C07': case '\u0C3F': return M(.08f, .24f, .55f);                  // i
                case '\u0C08': case '\u0C40': return M(.15f, .2f, .8f);                    // ii
                case '\u0C09': case '\u0C41': return M(.08f, .22f, 0, .75f);               // u
                case '\u0C0A': case '\u0C42': return M(.15f, .2f, 0, 1);                   // uu
                case '\u0C0B': case '\u0C43': case '\u0C44': return M(.1f, .22f, 0, .5f);  // ru
                case '\u0C0E': case '\u0C46': return M(.09f, .34f, .4f);                   // e
                case '\u0C0F': case '\u0C47': return M(.15f, .36f, .5f);                   // ee
                case '\u0C10': case '\u0C48': return M(.16f, .45f, .4f);                   // ai
                case '\u0C12': case '\u0C4A': return M(.09f, .4f, 0, .6f);                 // o
                case '\u0C13': case '\u0C4B': return M(.15f, .45f, 0, .7f);                // oo
                case '\u0C14': case '\u0C4C': return M(.16f, .5f, 0, .6f);                 // au
                default: return M(.08f, .3f);
            }
        }

        static Sound Consonant(char c)
        {
            if (c >= '\u0C2A' && c <= '\u0C2E') return M(c == '\u0C2B' ? .07f : .075f, c == '\u0C2B' ? .08f : 0, 0, 0, c == '\u0C2B' ? .8f : 0);    // p, ph (said as f), b, bh, m
            switch (c)
            {
                case '\u0C35': return M(.06f, .12f, 0, .3f, .45f);                         // v, between v and w
                case '\u0C1A': case '\u0C1B': case '\u0C1C': case '\u0C1D': return M(.07f, .15f, .15f, .2f);      // ch, j
                case '\u0C36': case '\u0C37': return M(.08f, .15f, 0, .5f);                // sh
                case '\u0C38': return M(.075f, .1f, .4f);                                  // s
                case '\u0C2F': return M(.055f, .22f, .5f);                                 // y
                case '\u0C30': case '\u0C31': return M(.05f, .2f, .1f);                    // r
                case '\u0C39': return M(.045f, .3f);                                       // h
                case '\u0C15': case '\u0C16': case '\u0C17': case '\u0C18': case '\u0C19': return M(.055f, .24f, .1f);   // k, g
                default: return M(.055f, .18f, .2f);                                       // t, d, n, l and their retroflex forms
            }
        }

        static Sound M(float seconds, float jaw, float wide = 0, float round = 0, float bite = 0) => new Sound { seconds = seconds, jaw = jaw, wide = wide, round = round, bite = bite };

        static Sound Shape(string p)
        {
            switch (p)
            {
                case "a": return M(.13f, .55f, .1f);
                case "ai": case "ay": return M(.16f, .42f, .4f);
                case "e": return M(.11f, .34f, .4f);
                case "ee": case "ea": return M(.15f, .2f, .8f);
                case "i": return M(.10f, .28f, .55f);
                case "y": return M(.09f, .22f, .5f);
                case "o": return M(.13f, .45f, 0, .6f);
                case "ou": case "ow": return M(.17f, .46f, 0, .65f);
                case "u": return M(.11f, .3f, 0, .5f);
                case "oo": return M(.15f, .2f, 0, 1);
                case "w": case "wh": case "qu": return M(.08f, .12f, 0, .95f);
                case "m": case "b": case "p": return M(.08f, 0);
                case "f": case "v": case "ph": return M(.08f, .08f, .1f, 0, .9f);
                case "th": return M(.08f, .2f, .15f);
                case "sh": case "ch": case "j": return M(.09f, .15f, 0, .5f);
                case "s": case "z": case "c": case "x": return M(.08f, .1f, .4f);
                case "r": return M(.07f, .18f, 0, .35f);
                case "l": case "n": case "t": case "d": return M(.06f, .18f, .2f);
                case "h": return M(.05f, .28f);
                case "k": case "ck": case "g": return M(.06f, .22f, .1f);
                default: return char.IsDigit(p[0]) ? M(.28f, .4f, .3f) : M(.08f, .2f);
            }
        }
    }
}
