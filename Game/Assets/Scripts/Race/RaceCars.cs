using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Who owns which car. The winner of a race takes the other one's car, and this remembers it. A car is known by the name of its
    /// prefab. Cars that are not in this list, such as ones from other parts of the game, stay with Sheru and cannot be lost.
    /// </summary>
    public static class RaceCars
    {
        public const string Sheru = "sheru";

        public class Entry
        {
            public string key, name, home;               // home is the first owner
            public GameObject prefab;
        }

        static readonly List<Entry> all = new List<Entry>();

        public static void Clear() => all.Clear();

        public static void Add(GameObject prefab, string name, string home)
        {
            if (prefab == null || Find(prefab.name) != null) return;
            all.Add(new Entry { key = prefab.name, name = name, home = home, prefab = prefab });
        }

        public static Entry Find(string key) => all.Find(e => e.key == key);
        public static Entry Of(Vehicle v) => v == null ? null : Find(v.name.Split('(')[0].Trim());

        public static string Owner(Entry e) => PlayerPrefs.GetString("race_owner_" + e.key, e.home);

        public static void Give(Entry e, string to)
        {
            PlayerPrefs.SetString("race_owner_" + e.key, to);
            PlayerPrefs.Save();
        }

        public static List<Entry> OwnedBy(string who) => all.FindAll(e => Owner(e) == who);

        /// <summary>What a rival can lose: first a car he took from Sheru, then his own. Null when he has none left.</summary>
        public static Entry StakeOf(string rival)
        {
            var his = OwnedBy(rival);
            return his.Find(e => e.home != rival) ?? (his.Count > 0 ? his[0] : null);
        }

        /// <summary>For the garage in the phone: cars he lost go away, and cars he won are there.</summary>
        public static void Garage(List<(string name, string picture, System.Action bring)> choices)
        {
            choices.RemoveAll(c => Find(c.picture) is Entry e && Owner(e) != Sheru);
            foreach (var e in OwnedBy(Sheru))
                if (e.home != Sheru) choices.Add((e.name, e.key, () => Game.Instance.Bring(e.prefab)));
        }
    }
}
