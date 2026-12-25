using System.Collections.Generic;
using System.Globalization;

namespace SheruBhai
{
    /// <summary>One punch or kick. Contact time and reach come from clips.csv once ChatGPT's clip is there.</summary>
    public class Move
    {
        public string clip;
        public float damage, push, seconds, contact, reach;
        public bool heavy;

        public string[] Clips => new[] { clip, "punch_1", "punch" };

        public static readonly Move Jab = new Move { clip = "punch_1", damage = 6, push = 1.2f, seconds = .45f, contact = .15f, reach = 1.5f };
        public static readonly Move Cross = new Move { clip = "punch_2", damage = 9, push = 1.8f, seconds = .5f, contact = .17f, reach = 1.55f };
        public static readonly Move Hook = new Move { clip = "punch_3", damage = 14, push = 3.4f, seconds = .6f, contact = .23f, reach = 1.45f, heavy = true };
        public static readonly Move Straight = new Move { clip = "punch_4", damage = 9, push = 1.8f, seconds = .6f, contact = .17f, reach = 1.3f };
        public static readonly Move Elbow = new Move { clip = "punch_5", damage = 18, push = 4.2f, seconds = .87f, contact = .23f, reach = 1.1f, heavy = true };
        public static readonly Move PushKick = new Move { clip = "kick_1", damage = 10, push = 5, seconds = .7f, contact = .28f, reach = 1.8f };
        public static readonly Move Roundhouse = new Move { clip = "kick_2", damage = 17, push = 4.2f, seconds = .85f, contact = .34f, reach = 1.75f, heavy = true };
        public static readonly Move Finisher = new Move { clip = "finisher", damage = 40, push = 7, seconds = 1.2f, contact = .5f, reach = 2, heavy = true };

        public static readonly Move[] All = { Jab, Cross, Hook, Straight, Elbow, PushKick, Roundhouse, Finisher };

        /// <summary>Reads "hit 5 reach 1.1" from the events column of clips.csv.</summary>
        public static void Read(string csv)
        {
            var lines = csv.Split('\n');
            int column = System.Array.FindIndex(lines[0].Split(','), h => h.Trim() == "events"), length = System.Array.FindIndex(lines[0].Split(','), h => h.Trim() == "seconds");
            if (column < 0) return;
            foreach (var line in lines)
            {
                var cells = line.Split(',');
                if (cells.Length <= column) continue;
                foreach (var m in All)
                {
                    if (m.clip != cells[0].Trim() && m.clip != ClipPlayer.ShortName(cells[0].Trim())) continue;
                    if (Number(cells[column], "hit") is float frame) m.contact = frame / 30;
                    if (Number(cells[column], "reach") is float reach) m.reach = reach + .45f;           // to the middle of the other one
                    if (length >= 0 && float.TryParse(cells[length], NumberStyles.Float, CultureInfo.InvariantCulture, out var s) && s > m.contact) m.seconds = s;
                }
            }
        }

        static float? Number(string events, string word)
        {
            var parts = new List<string>(events.Split(' '));
            int i = parts.IndexOf(word);
            return i >= 0 && i + 1 < parts.Count && float.TryParse(parts[i + 1], NumberStyles.Float, CultureInfo.InvariantCulture, out var v) ? v : (float?)null;
        }
    }
}
