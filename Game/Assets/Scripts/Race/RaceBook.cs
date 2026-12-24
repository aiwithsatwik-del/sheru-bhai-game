using System.Collections.Generic;

namespace SheruBhai
{
    /// <summary>What the racers say, in Telugu. The same lines with their English meanings are in Dialogue/Telugu/race_lines.csv for the voice recordings.</summary>
    public static class RaceBook
    {
        public enum When { LostCar, LostMoney, Won, Passes }

        static bool added;

        /// <summary>Gives the conversations to TalkBook. The last line of each one opens the race card.</summary>
        public static void Begin()
        {
            if (added) return;
            added = true;
            Add("tiger", TalkLine.Them("race_tiger_001", "షేరూ! నా కారు చూశావా? పులిలా మెరుస్తోంది!", Mood.Happy),
                TalkLine.Sheru("race_sheru_001", "మెరిస్తే సరిపోదు మిత్రమా, పరుగెత్తాలి."),
                TalkLine.Them("race_tiger_002", "అయితే పందెం! గెలిచినవాడిదే కారు.", Mood.Happy));
            Add("tiger", TalkLine.Them("race_tiger_003", "మళ్లీ వచ్చావా? ఈసారి నిన్ను వదిలేది లేదు!", Mood.Happy),
                TalkLine.Sheru("race_sheru_002", "పోయినసారి కూడా అదే అన్నావు.", Mood.Happy),
                TalkLine.Them("race_tiger_004", "సరే, రోడ్డు మీదే తేల్చుకుందాం!", Mood.Happy));
            Add("kaal", TalkLine.Them("race_kaal_001", "తెల్ల సింహమా... దారి తప్పి వచ్చావా?", Mood.Angry),
                TalkLine.Sheru("race_sheru_003", "నీ కారు కోసమే వచ్చాను, కాల్ భాయ్."),
                TalkLine.Them("race_kaal_002", "హా! ముందు నా టైర్ల పొగ చూడు. గెలిచినవాడిదే కారు!", Mood.Angry));
            Add("kaal", TalkLine.Them("race_kaal_003", "ఓడిపోతే ఏడవకూడదు, షేరూ.", Mood.Angry),
                TalkLine.Sheru("race_sheru_004", "ఏడుపు నీకు, తాళాలు నాకు!", Mood.Happy),
                TalkLine.Them("race_kaal_004", "మాటలు చాలు. ఇంజిన్ స్టార్ట్ చెయ్!", Mood.Angry));
        }

        static void Add(string id, params TalkLine[] lines) => TalkBook.All.Add(new Conversation { who = "race_" + id, lines = lines, heard = () => Races.Now?.Offer(id) });

        public static string Shout(string id, When when) => (id, when) switch
        {
            ("tiger", When.LostCar) => "అబ్బా, నా కారు! జాగ్రత్తగా చూసుకో, షేరూ!",
            ("tiger", When.LostMoney) => "ఈసారి గెలుపు నీదే. డబ్బు తీసుకో!",
            ("tiger", When.Won) => "చూశావా! పులి దూకితే అంతే!",
            ("tiger", When.Passes) => "టాటా షేరూ! వెనకాలే రా!",
            ("kaal", When.LostCar) => "అసాధ్యం! ఆ కారు మళ్లీ నాదే అవుతుంది!",
            ("kaal", When.LostMoney) => "ఇది ఇక్కడితో అయిపోలేదు, షేరూ!",
            ("kaal", When.Won) => "హహహ! ఇక ఇంటికి నడిచి వెళ్లు, షేరూ!",
            ("kaal", When.Passes) => "పక్కకు జరుగు!",
            _ => ""
        };
    }
}
