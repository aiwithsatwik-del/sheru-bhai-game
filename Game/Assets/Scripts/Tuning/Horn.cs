using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai.Tuning
{
    /// <summary>Original horn effects. Section offsets refer to the 44.1 kHz masters in G322/levels.csv.</summary>
    public static class Horn
    {
        sealed class Sections
        {
            readonly int split, length;
            internal AudioClip attack, sustain, release;
            public Sections(int split, int length) { this.split = split; this.length = length; }

            internal bool Load(string id)
            {
                if (attack && sustain && release) return true;
                var clip = Resources.Load<AudioClip>("Horns/" + id);
                if (!clip || clip.channels != 1) return false;
                var pcm = new float[clip.samples];
                if (!clip.GetData(pcm, 0)) return false;
                int first = Mathf.RoundToInt(split * (clip.frequency / 44100f));
                int end = Mathf.RoundToInt((split + length) * (clip.frequency / 44100f));
                if (end >= pcm.Length) return false;
                AudioClip Part(string suffix, int from, int to)
                {
                    var part = AudioClip.Create(id + suffix, to - from, 1, clip.frequency, false);
                    var data = new float[to - from];
                    System.Array.Copy(pcm, from, data, 0, data.Length);
                    part.SetData(data, 0);
                    return part;
                }
                attack = Part(" attack", 0, first);
                sustain = Part(" sustain", first, end);
                release = Part(" release", end, pcm.Length);
                return true;
            }
        }

        static readonly Dictionary<string, Sections> bank = new Dictionary<string, Sections>
        {
            { "horn_0", new Sections(9922, 12558) },
            { "suv", new Sections(12021, 24684) },
            { "bike", new Sections(10363, 41166) },
            { "scooter", new Sections(10495, 37927) },
            { "horn_3", new Sections(43614, 7075) },
            { "bus", new Sections(9922, 10364) },
            { "horn_1", new Sections(47848, 21777) },
            { "police", new Sections(11245, 39663) },
            { "horn_4", new Sections(14332, 42730) },
            { "ship", new Sections(17904, 42817) },
            { "horn_2", new Sections(24034, 31502) },
            { "horn_5", new Sections(39248, 21503) },
            { "super", new Sections(10142, 13202) },
        };

        // Preserve existing workshop save indices. Each production model has a distinct tuning.
        internal static (string id, float pitch) Voice(string model, int choice)
        {
            if (choice == 6) return ("ship", 1);
            if (choice > 0 && choice < 6) return ("horn_" + choice, 1);
            switch (model)
            {
                case "car_roadster": return ("super", 1.02f);
                case "car_white_gold": return ("super", .93f);
                case "car_black_blue": return ("super", 1.10f);
                case "car_bijli": return ("super", 1.06f);
                case "car_samrat": return ("suv", 1.08f);
                case "car_cheetah": return ("horn_0", 1.12f);
                case "car_angaar": return ("super", .88f);
                case "car_badshah": return ("suv", .87f);
                case "car_nawab": return ("suv", .96f);
                case "car_pahadi": return ("suv", .80f);
                case "car_p1": return ("super", 1.16f);
                case "bike_sport": return ("bike", 1f);
                case "bike_super": return ("bike", .88f);
                case "bike_h2": return ("bike", .94f);
                case "bike_cbr": return ("bike", 1.08f);
                case "bike_zx10r": return ("bike", 1.16f);
            }
            if (model.Contains("police")) return ("police", 1);
            if (model.Contains("truck")) return ("horn_1", 1);
            if (model.Contains("bus")) return ("bus", 1);
            if (model.Contains("scooter")) return ("scooter", 1);
            if (model.Contains("rickshaw") || model == "auto") return ("horn_3", 1);
            if (model.Contains("train")) return ("horn_4", 1);
            if (model.Contains("ship")) return ("ship", 1);
            if (model.Contains("suv")) return ("suv", 1);
            if (model.StartsWith("bike_")) return ("bike", 1);
            return ("horn_0", 1);
        }

        public static void Blow(Vehicle v)
        {
            if (v != null) Sound(v.gameObject, Choice(v), false, false);
        }

        public static void Blow(GameObject from, int horn) => Sound(from, horn, false, false);
        internal static int Choice(Vehicle v) => v.TryGetComponent<CustomLook>(out var look) ? look.Look.horn : 0;

        internal static HornPlayer Sound(GameObject from, int horn, bool held, bool react)
        {
            if (from == null) return null;
            var (id, pitch) = Voice(TuneSet.ModelOf(from).ToLowerInvariant(), horn);
            var voice = bank[id];
            if (!voice.Load(id)) { Debug.LogError("Cannot load horn " + id); return null; }
            if (!from.TryGetComponent<HornPlayer>(out var player)) player = from.AddComponent<HornPlayer>();
            player.Begin(voice.attack, voice.sustain, voice.release, pitch, held, react);
            return player;
        }
    }
}
