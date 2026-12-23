using System;
using System.Collections.Generic;

namespace SheruBhai
{
    public class TalkLine
    {
        public string id, text;
        public bool sheru;
        public Mood mood;

        public static TalkLine Sheru(string id, string text, Mood mood = Mood.Calm) => new TalkLine { id = id, text = text, mood = mood, sheru = true };
        public static TalkLine Them(string id, string text, Mood mood = Mood.Calm) => new TalkLine { id = id, text = text, mood = mood };
    }

    public class Conversation
    {
        public string who;
        public Func<Game, bool> when;          // null: any time
        public TalkLine[] lines;
    }

    /// <summary>
    /// What people say when Sheru talks to them. To add somebody: write conversations with a new "who", and put a Talker with that name on the character.
    /// The same lines, with acting directions, are in Dialogue/English for the voice recordings.
    /// </summary>
    public static class TalkBook
    {
        static bool Open(Game g, string quest) => !g.Quests.IsDone(QuestBook.All.Find(q => q.id == quest));

        public static readonly List<Conversation> All = new List<Conversation>
        {
            new Conversation
            {
                who = "guard_gate", when = g => Open(g, "welcome"),
                lines = new[]
                {
                    TalkLine.Them("guard_001", "Boss! You are back! The gate missed you.", Mood.Happy),
                    TalkLine.Sheru("sheru_013", "The gate, or you?"),
                    TalkLine.Them("guard_002", "Okay. Me. Please roar once, so the whole coast knows.", Mood.Happy)
                }
            },
            new Conversation
            {
                who = "guard_gate",
                lines = new[]
                {
                    TalkLine.Sheru("sheru_014", "Anything strange at the gate today?"),
                    TalkLine.Them("guard_003", "One goat, boss. He looked at me. I looked at him."),
                    TalkLine.Sheru("sheru_015", "And who won?", Mood.Surprised),
                    TalkLine.Them("guard_004", "The goat, boss. Very strong eyes.", Mood.Sad)
                }
            },
            new Conversation
            {
                who = "guard_gate",
                lines = new[]
                {
                    TalkLine.Them("guard_005", "Boss, are you going out on the bike?"),
                    TalkLine.Sheru("sheru_016", "Always. The beach road is calling.", Mood.Happy),
                    TalkLine.Them("guard_006", "Helmet first, boss. Style after that. You taught us!", Mood.Happy)
                }
            },
            new Conversation
            {
                who = "guard_door", when = g => Open(g, "party"),
                lines = new[]
                {
                    TalkLine.Sheru("sheru_017", "Why are you standing like a statue?"),
                    TalkLine.Them("guard_007", "It is our job, boss. But our feet want to dance.", Mood.Sad),
                    TalkLine.Sheru("sheru_018", "Then watch my feet and learn!", Mood.Happy)
                }
            },
            new Conversation
            {
                who = "guard_door",
                lines = new[]
                {
                    TalkLine.Them("guard_008", "Boss, I smell laddus from the kitchen."),
                    TalkLine.Sheru("sheru_019", "Sherini counted them. All of them."),
                    TalkLine.Them("guard_009", "Then I did not smell anything, boss!", Mood.Surprised)
                }
            },
            new Conversation
            {
                who = "guard_door",
                lines = new[]
                {
                    TalkLine.Sheru("sheru_020", "Do you ever take off those sunglasses?"),
                    TalkLine.Them("guard_010", "Never, boss. I sleep in them."),
                    TalkLine.Sheru("sheru_021", "Good man. So do I.", Mood.Happy)
                }
            }
        };

        /// <summary>The first conversation that belongs to a quest that is still open, once. After that the others take turns.</summary>
        public static Conversation Pick(Talker t, Game game)
        {
            var fit = All.FindAll(c => c.who == t.who && (c.when == null || c.when(game)));
            return fit.Count == 0 ? null : fit[t.next++ % fit.Count];
        }
    }
}
