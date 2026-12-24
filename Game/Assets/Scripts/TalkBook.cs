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
        public Action heard;                   // after the last line, but not if Sheru walked away before it
    }

    /// <summary>
    /// What people say when Sheru talks to them. To add somebody: write conversations with a new "who", and put a Talker with that name on the character.
    /// All speech is Telugu. The same lines, with acting directions and English meanings, are in Dialogue/Telugu for the voice recordings.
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
                    TalkLine.Them("guard_001", "బాస్! వచ్చేశారా! మీరు లేక గేటు బోసిపోయింది.", Mood.Happy),
                    TalkLine.Sheru("sheru_013", "బోసిపోయింది గేటా, నువ్వా?"),
                    TalkLine.Them("guard_002", "సరే బాస్, నేనే. ఒక్కసారి గర్జించండి, మీరొచ్చారని ఊరంతా తెలియాలి!", Mood.Happy)
                }
            },
            new Conversation
            {
                who = "guard_gate",
                lines = new[]
                {
                    TalkLine.Sheru("sheru_014", "ఈ రోజు గేటు దగ్గర ఏమైనా వింత జరిగిందా?"),
                    TalkLine.Them("guard_003", "ఒక మేక వచ్చింది బాస్. అది నన్ను చూసింది. నేను దాన్ని చూశాను."),
                    TalkLine.Sheru("sheru_015", "మరి ఎవరు గెలిచారు?", Mood.Surprised),
                    TalkLine.Them("guard_004", "మేకే బాస్. దాని చూపులో ఏదో పవర్ ఉంది.", Mood.Sad)
                }
            },
            new Conversation
            {
                who = "guard_gate",
                lines = new[]
                {
                    TalkLine.Them("guard_005", "బాస్, బండి మీద బయటికి వెళ్తున్నారా?"),
                    TalkLine.Sheru("sheru_016", "ఎప్పుడూ అంతేగా! బీచ్ రోడ్డు పిలుస్తోంది.", Mood.Happy),
                    TalkLine.Them("guard_006", "ముందు హెల్మెట్ బాస్. తర్వాతే స్టైల్. మీరు నేర్పిందే కదా!", Mood.Happy)
                }
            },
            new Conversation
            {
                who = "guard_door", when = g => Open(g, "party"),
                lines = new[]
                {
                    TalkLine.Sheru("sheru_017", "ఏంటి, విగ్రహాల్లా నిలబడ్డారు?"),
                    TalkLine.Them("guard_007", "అదే కదా బాస్ మా డ్యూటీ. కానీ కాళ్లు మాత్రం డాన్స్ చేయమంటున్నాయి.", Mood.Sad),
                    TalkLine.Sheru("sheru_018", "అయితే నా స్టెప్పులు చూసి నేర్చుకోండి!", Mood.Happy)
                }
            },
            new Conversation
            {
                who = "guard_door",
                lines = new[]
                {
                    TalkLine.Them("guard_008", "బాస్, వంటగదిలోంచి లడ్డూల వాసన వస్తోంది."),
                    TalkLine.Sheru("sheru_019", "షెరిని అన్నీ లెక్కపెట్టింది. ఒక్కొక్కటీ!"),
                    TalkLine.Them("guard_009", "అయితే నాకు ఏ వాసనా రాలేదు బాస్!", Mood.Surprised)
                }
            },
            new Conversation
            {
                who = "guard_door",
                lines = new[]
                {
                    TalkLine.Sheru("sheru_020", "నువ్వు ఆ కళ్లజోడు ఎప్పుడైనా తీస్తావా?"),
                    TalkLine.Them("guard_010", "అస్సలు తీయను బాస్. పడుకునేటప్పుడు కూడా పెట్టుకునే ఉంటాను."),
                    TalkLine.Sheru("sheru_021", "శభాష్! నేనూ అంతే.", Mood.Happy)
                }
            },
            new Conversation
            {
                who = "sherini", when = g => Open(g, "sweets"),
                lines = new[]
                {
                    TalkLine.Them("sherini_013", "షేరూ, ఎక్కడికి వెళ్తున్నావు? భోజనం చేశావా?", Mood.Happy),
                    TalkLine.Sheru("sheru_022", "ఒక్క రౌండ్ వేసి వచ్చేస్తా, షెరినీ."),
                    TalkLine.Them("sherini_014", "నీ ఒక్క రౌండ్ సంగతి నాకు తెలుసు. త్వరగా రా!", Mood.Happy)
                }
            },
            new Conversation
            {
                who = "sherini",
                lines = new[]
                {
                    TalkLine.Them("sherini_003", "షేరూ, మళ్లీ కొత్త కారు కొన్నావా?", Mood.Surprised),
                    TalkLine.Sheru("sheru_023", "కొత్తది కాదు... బాగా కడిగానంతే!"),
                    TalkLine.Them("sherini_004", "పార్కింగ్‌లో చోటు లేదు, కానీ ఇంకో కారు కావాలట!", Mood.Sad)
                }
            },
            new Conversation
            {
                who = "sherini",
                lines = new[]
                {
                    TalkLine.Sheru("sheru_011", "షెరినీ, నువ్వు నవ్వితే ఈ ఇల్లంతా వెలిగిపోతుంది.", Mood.Happy),
                    TalkLine.Them("sherini_015", "పొగడ్తలు చాలు. లడ్డూలు ఎవరు తిన్నారో చెప్పు!", Mood.Happy),
                    TalkLine.Sheru("sheru_024", "అది... మేక అయ్యుంటుంది!", Mood.Surprised)
                }
            },
            new Conversation
            {
                who = "sherini",
                lines = new[]
                {
                    TalkLine.Them("sherini_007", "చోటా షేరు ఎక్కడ? చాలాసేపటి నుంచి కనిపించడం లేదు."),
                    TalkLine.Sheru("sheru_025", "గాలిపటం వెనకాల పరుగెడుతుంటాడు.", Mood.Happy),
                    TalkLine.Them("sherini_016", "హోంవర్క్ చేయమంటే మాత్రం పరుగే పరుగు!", Mood.Sad)
                }
            },
            new Conversation
            {
                who = "sherini",
                lines = new[]
                {
                    TalkLine.Them("sherini_005", "జాగ్రత్తగా నడుపు. తొందరేం లేదు."),
                    TalkLine.Sheru("sheru_026", "హెల్మెట్ ఉంది, బ్రేకులు ఉన్నాయి, నువ్వు ఉన్నావు. ఇంకేం కావాలి?", Mood.Happy),
                    TalkLine.Them("sherini_012", "మన కుటుంబమే మన అసలైన బంగారం.", Mood.Happy)
                }
            }
        };

        /// <summary>Asked before all others, for example for somebody with a mission. Null, or an answer of null, means an ordinary conversation.</summary>
        public static Func<Talker, Conversation> Special;

        /// <summary>The first conversation that belongs to a quest that is still open, once. After that the others take turns.</summary>
        public static Conversation Pick(Talker t, Game game)
        {
            var special = Special?.Invoke(t);
            if (special != null) return special;
            var fit = All.FindAll(c => c.who == t.who && (c.when == null || c.when(game)));
            return fit.Count == 0 ? null : fit[t.next++ % fit.Count];
        }
    }
}
