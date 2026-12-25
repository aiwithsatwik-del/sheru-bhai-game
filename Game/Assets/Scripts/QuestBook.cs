using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>One thing to do in a quest.</summary>
    public class QuestStep
    {
        public enum Kind { Go, Race, Collect, Do, Wheelie, Speed, Fight }
        public enum By { Any, Foot, Bike, Car }

        public Kind kind;
        public By by;
        public string words, action;
        public Vector3[] places;
        public float skill;
        public float amount, seconds;         // seconds: 0 means there is no hurry

        static Vector3[] On(params float[] xz)
        {
            var p = new Vector3[xz.Length / 2];
            for (int i = 0; i < p.Length; i++) p[i] = new Vector3(xz[i * 2], 0, xz[i * 2 + 1]);
            return p;
        }

        public static QuestStep Go(string words, float x, float z, By by = By.Any, float seconds = 0) => new QuestStep { kind = Kind.Go, words = words, places = On(x, z), by = by, seconds = seconds };
        public static QuestStep Race(string words, By by, float seconds, params float[] xz) => new QuestStep { kind = Kind.Race, words = words, places = On(xz), by = by, seconds = seconds };
        public static QuestStep Collect(string words, float seconds, params float[] xz) => new QuestStep { kind = Kind.Collect, words = words, places = On(xz), seconds = seconds };
        public static QuestStep Do(string words, string action, int times) => new QuestStep { kind = Kind.Do, words = words, action = action, amount = times };
        public static QuestStep Wheelie(string words, float seconds) => new QuestStep { kind = Kind.Wheelie, words = words, amount = seconds, by = By.Bike };
        /// <summary>amount is how many, skill from 0 (easy) to 1 (hard).</summary>
        public static QuestStep Fight(string words, string who, int many, float skill, float x, float z) => new QuestStep { kind = Kind.Fight, words = words, action = who, amount = many, skill = skill, places = On(x, z), by = By.Foot };
        public static QuestStep Speed(string words, float kmh, By by) => new QuestStep { kind = Kind.Speed, words = words, amount = kmh, by = by };
    }

    public class Quest
    {
        public string id, name, from, message, thanks;
        public string after;                   // the quest that opens this one. Null: the one before it in the list. "": open from the start
        public long rupees;
        public bool fireworks;
        public QuestStep[] steps;
    }

    /// <summary>What people write is in Telugu, with the English meaning beside it. Names and goals are in English. The quests in the order they open. Each one opens when the one before it is done.</summary>
    public static class QuestBook
    {
        public static readonly List<Quest> All = new List<Quest>
        {
            new Quest
            {
                id = "welcome", name = "Boss is back", from = "Bodyguards", rupees = 30_000_000,
                message = "గుడ్ మార్నింగ్ బాస్! మీరు వచ్చేశారని తీరమంతా తెలిసిపోయింది. గేట్ దగ్గరికి రండి, మీ గర్జన అందరికీ వినిపించండి!",    // Good morning, boss! The whole coast heard you are back. Come to the gate and let them hear you roar!
                thanks = "బాస్, మీ గర్జనకి సముద్రంలో చేపలు కూడా ఎగిరిపడ్డాయి! వెల్‌కమ్ హోమ్.",    // Boss, even the fish jumped! Welcome home.
                steps = new[]
                {
                    QuestStep.Go("Walk to the big gate", 0, 57),
                    QuestStep.Do("Roar so everyone hears you", "roar", 1),
                    QuestStep.Go("Go out to the beach road", 0, 78)
                }
            },
            new Quest
            {
                id = "crowns", name = "Crown hunt", from = "Chhota Sheru", rupees = 80_000_000,
                message = "నాన్నా! నేను రాజు ఆట ఆడుతూ నీ బంగారు కిరీటాలు తోటలో పోగొట్టేశా. మొత్తం ఎనిమిది! అమ్మ చూసేలోపు వెతికిపెట్టు, ప్లీజ్!",    // Bhai! I was playing king and I lost your golden crowns in the garden. Eight of them! Please find them before Sherini sees!
                thanks = "అన్నీ దొరికేశాయి! నువ్వు సూపర్ నాన్నా. ఈసారి రెండే పోగొడతా, ప్రామిస్!",    // You found all of them! You are the best, Bhai. I will only lose two next time.
                steps = new[] { QuestStep.Collect("Find the golden crowns", 0, -20, 30, 28, 40, -40, 12, 42, 24, -14, 50, 14, 52, -44, -24, 44, -26) }
            },
            new Quest
            {
                id = "beach", name = "Beach round", from = "Tiger Bhai", rupees = 100_000_000,
                message = "షేరూ, మిత్రమా! నీ కొత్త బైక్ ఫోటోల కోసమే అంటున్నారు అందరూ. బీచ్ రోడ్డు మీద ఒక రౌండ్ వేసి వాళ్ల నోళ్లు మూయించు.",    // Sheru, my friend! They say your new bike is only for photos. Do a round on the beach road and prove them wrong.
                thanks = "సరే సరే, ఒప్పుకున్నా! ఆ బైక్ ఫోటోల కోసం మాత్రమే కాదు.",    // Okay, okay! That bike is not only for photos.
                steps = new[]
                {
                    QuestStep.Go("Get on the bike and ride to the start", 14, 80, QuestStep.By.Bike),
                    QuestStep.Race("Ride through every gold ring", QuestStep.By.Bike, 40, 70, 80, 130, 80, 180, 80, 229, 59, 250, 10, 250, -50)
                }
            },
            new Quest
            {
                id = "sweets", name = "Golden delivery", from = "Sherini", rupees = 120_000_000,
                message = "పక్కింటి వాళ్ల కోసం లడ్డూలు చేశాను. కారు తీసుకెళ్లి, వేడి తగ్గకముందే మూడు డబ్బాలూ ఇచ్చేసి రా. దారిలో తినకూడదు, చెప్తున్నా!",    // I made laddus for our neighbours. Take your car and deliver all three boxes while they are still warm. And no eating on the way!
                thanks = "లడ్డూలు అందరికీ తెగ నచ్చాయి. కానీ ఒక డబ్బా సగం ఖాళీగా ఉందట... షేరూ?",    // Everyone loved the laddus. But one box was half empty... Sheru?
                steps = new[]
                {
                    QuestStep.Go("Take a car to the mansion steps and pick up the sweets", 9, 13, QuestStep.By.Car),
                    QuestStep.Go("Deliver the first box", -120, 80, QuestStep.By.Car, 60),
                    QuestStep.Go("Deliver the second box", -250, -20, QuestStep.By.Car, 45),
                    QuestStep.Go("Deliver the last box", -100, -190, QuestStep.By.Car, 45)
                }
            },
            new Quest
            {
                id = "party", name = "Party mood", from = "Bodyguards", rupees = 70_000_000,
                message = "బాస్, రోజంతా బొమ్మల్లా నిలబడే ఉంటున్నాం. మాకూ రెండు స్టెప్పులు నేర్పించండి, ప్లీజ్!",    // Boss, we stand all day like statues. Please teach us some steps!
                thanks = "ప్రపంచంలోనే బెస్ట్ బాస్ మీరు! నడుం పట్టేసింది కానీ, మనసు హ్యాపీ.",    // Best boss in the world! Our backs hurt, but we are happy.
                steps = new[]
                {
                    QuestStep.Go("Meet the guards at the mansion steps", 0, 12, QuestStep.By.Foot),
                    QuestStep.Do("Show them your dance", "dance", 1),
                    QuestStep.Go("Now go to the guards at the gate", 0, 60, QuestStep.By.Foot),
                    QuestStep.Do("Dance for them too", "dance", 1)
                }
            },
            new Quest
            {
                id = "practice", name = "Morning practice", from = "Bodyguards", rupees = 90_000_000,
                message = "బాస్, కాల్ భాయ్ తన మనుషుల్ని బీచ్‌కి పంపిస్తున్నాడట. ముందు మనం తోటలో ప్రాక్టీస్ చేద్దాం. నా మీద జాలి చూపించొద్దు!",    // Boss, we heard Kaal Bhai is sending his men to the beach. Let's practise in the garden first. Don't go easy on me!
                thanks = "అబ్బా... అంటే, అదిరింది బాస్! నేను కాసేపు ఇక్కడే కూర్చుంటా.",    // Ouch. I mean... very good, boss. I will sit here for a while.
                steps = new[]
                {
                    QuestStep.Go("Meet your bodyguard on the lawn", -26, 26, QuestStep.By.Foot),
                    QuestStep.Fight("Win the practice fight", "Bodyguard", 1, .15f, -26, 31)
                }
            },
            new Quest
            {
                id = "wheelie", name = "Front wheel up", from = "Chhota Sheru", rupees = 100_000_000,
                message = "నాన్నా, నాలుగు సెకన్లు వీలీ ఎవరూ చేయలేరని నా ఫ్రెండ్స్ అంటున్నారు. మా నాన్న చేస్తాడని చెప్పేశా. నా పరువు కాపాడు, ప్లీజ్!",    // Bhai, my friends say nobody can hold a wheelie for four seconds. I told them you can. Please don't make me look silly!
                thanks = "నాలుగు సెకన్లు! ఇప్పుడు అందరూ సైలెంట్. కానీ ముందు హెల్మెట్, అంతే కదా నాన్నా?",    // FOUR SECONDS! They are all quiet now. Helmet first, right Bhai?
                steps = new[] { QuestStep.Wheelie("Hold a wheelie on the bike", 4) }
            },
            new Quest
            {
                id = "speed", name = "Faster than the wind", from = "Tiger Bhai", rupees = 150_000_000,
                message = "నా పాత జీపే నూట యాభైలో వెళ్తుంది. మరి నీ స్టైలిష్ కారు ఎంతలో వెళ్తుంది?",    // My old jeep can do 150. What can that fancy car of yours do?
                thanks = "ఆ గాలి ఇక్కడిదాకా తగిలింది. నా జీప్ సిగ్గుతో గ్యారేజ్‌లో దాక్కుంది.",    // I felt the wind from here. My jeep is hiding in the garage.
                steps = new[] { QuestStep.Speed("Reach 170 km/h in a car", 170, QuestStep.By.Car) }
            },
            new Quest
            {
                id = "beachfight", name = "Kaal Bhai's men", from = "Kaal Bhai", rupees = 200_000_000,
                message = "అయితే తిరిగొచ్చావన్నమాట, తెల్ల సింహం. నా మనుషులు బీచ్‌లో ఎదురుచూస్తున్నారు. నీలో ఇంకా ఆ దమ్ము ఉందో లేదో చూద్దాం.",    // So you are back, white lion. My men are waiting at the beach. Let's see if you still have it.
                thanks = "మావాళ్లు తల చుట్టూ నక్షత్రాలతో ఇంటికొచ్చారు. ఇది ఇక్కడితో అయిపోలేదు, షేరూ.",    // They came home with stars around their heads. This is not over, Sheru.
                steps = new[]
                {
                    QuestStep.Go("Go to the beach", 40, 88),
                    QuestStep.Fight("Teach Kaal Bhai's men some manners", "Kaal Bhai's man", 3, .45f, 40, 92)
                }
            },
            new Quest
            {
                id = "circle", name = "Full circle", from = "Kaal Bhai", rupees = 250_000_000, fireworks = true,
                message = "ఈ తీరానికి రాజునని చెప్పుకుంటున్నావా? రింగ్ రోడ్డు మొత్తం ఒక్క రౌండ్. నా టైమ్‌ని దాటు, అప్పుడు నేనే నిన్ను రాజా అంటా.",    // You call yourself king of this coast? One full round, the whole ring road. Beat my time and I will say it too.
                thanks = "హ్మ్. సరే. ఈ తీరానికి రాజువి నువ్వే. కానీ వచ్చే రేస్ వరకే!",    // Hmm. Fine. King of the coast. But only until the next race!
                steps = new[]
                {
                    QuestStep.Go("Drive to the start on the beach road", 10, 80),
                    QuestStep.Race("Beat Kaal Bhai's time", QuestStep.By.Any, 85, 110, 80, 200, 77, 250, 10, 250, -110, 200, -187, 80, -190, -80, -190, -200, -187, -250, -110, -250, 10, -200, 77, -110, 80, 0, 80)
                }
            }
        };
    }
}
