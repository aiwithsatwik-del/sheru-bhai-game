using System;
using System.Collections.Generic;

namespace SheruBhai
{
    /// <summary>
    /// The rules for cheat numbers, with nothing from Unity in it, so it can be tested on its own.
    /// Numbers are 74378 (SHERU on the keys) and three digits. The full list is in Docs/cheat-codes.md.
    /// </summary>
    public class CheatBook
    {
        public const string Prefix = "74378";
        public const string ResetNumber = "74378820";

        public enum Result { Wrong, NotReady, TurnedOn, TurnedOff, Done, AllOff }

        public class Cheat
        {
            public string number, name, group;
            public bool once;                  // happens one time instead of staying on
            public Action<bool> run;
            public bool on;
        }

        readonly Dictionary<string, Cheat> cheats = new Dictionary<string, Cheat>();
        readonly Dictionary<string, string> later = new Dictionary<string, string>();

        public IEnumerable<Cheat> All => cheats.Values;
        public int Count => cheats.Count;

        /// <summary>True while a cheat that should stop rewards from being saved is on.</summary>
        public bool AnyOn
        {
            get
            {
                foreach (var c in cheats.Values) if (c.on) return true;
                return false;
            }
        }

        /// <summary>Adds a cheat. Two cheats in the same group can't be on together: the newest one wins.</summary>
        public void Add(string lastThree, string name, Action<bool> run, string group = null, bool once = false)
        {
            var c = new Cheat { number = Prefix + lastThree, name = name, run = run, group = group, once = once };
            cheats.Add(c.number, c);
        }

        /// <summary>A number from the list that this version of the game can't do yet.</summary>
        public void AddLater(string number, string name)
        {
            if (!cheats.ContainsKey(number)) later[number] = name;
        }

        public Result Dial(string typed, out string name)
        {
            var number = Digits(typed);
            name = "";
            if (number == ResetNumber)
            {
                TurnAllOff();
                return Result.AllOff;
            }
            if (!cheats.TryGetValue(number, out var c)) return later.TryGetValue(number, out name) ? Result.NotReady : Result.Wrong;
            name = c.name;
            if (c.once)
            {
                c.run(true);
                return Result.Done;
            }
            if (c.on)
            {
                c.on = false;
                c.run(false);
                return Result.TurnedOff;
            }
            if (c.group != null)
                foreach (var other in cheats.Values)
                    if (other != c && other.on && other.group == c.group)
                    {
                        other.on = false;
                        other.run(false);
                    }
            c.on = true;
            c.run(true);
            return Result.TurnedOn;
        }

        public void TurnAllOff()
        {
            foreach (var c in cheats.Values)
            {
                if (!c.on) continue;
                c.on = false;
                c.run(false);
            }
        }

        public static string Digits(string text)
        {
            var s = new System.Text.StringBuilder();
            foreach (char ch in text ?? "") if (ch >= '0' && ch <= '9') s.Append(ch);
            return s.ToString();
        }
    }
}
