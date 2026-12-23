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
        public int coins;
        public bool fireworks;
        public QuestStep[] steps;
    }

    /// <summary>The quests in the order they open. Each one opens when the one before it is done.</summary>
    public static class QuestBook
    {
        public static readonly List<Quest> All = new List<Quest>
        {
            new Quest
            {
                id = "welcome", name = "Boss is back", from = "Bodyguards", coins = 300,
                message = "Good morning, boss! The whole coast heard you are back. Come to the gate and let them hear you roar!",
                thanks = "Boss, even the fish jumped! Welcome home.",
                steps = new[]
                {
                    QuestStep.Go("Walk to the big gate", 0, 57),
                    QuestStep.Do("Roar so everyone hears you", "roar", 1),
                    QuestStep.Go("Go out to the beach road", 0, 78)
                }
            },
            new Quest
            {
                id = "crowns", name = "Crown hunt", from = "Chhota Sheru", coins = 800,
                message = "Bhai! I was playing king and I lost your golden crowns in the garden. Eight of them! Please find them before Sherini sees!",
                thanks = "You found all of them! You are the best, Bhai. I will only lose two next time.",
                steps = new[] { QuestStep.Collect("Find the golden crowns", 0, -20, 30, 28, 40, -40, 12, 42, 24, -14, 50, 14, 52, -44, -24, 44, -26) }
            },
            new Quest
            {
                id = "beach", name = "Beach round", from = "Tiger Bhai", coins = 1000,
                message = "Sheru, my friend! They say your new bike is only for photos. Do a round on the beach road and prove them wrong.",
                thanks = "Okay, okay! That bike is not only for photos.",
                steps = new[]
                {
                    QuestStep.Go("Get on the bike and ride to the start", 14, 80, QuestStep.By.Bike),
                    QuestStep.Race("Ride through every gold ring", QuestStep.By.Bike, 40, 70, 80, 130, 80, 180, 80, 229, 59, 250, 10, 250, -50)
                }
            },
            new Quest
            {
                id = "sweets", name = "Golden delivery", from = "Sherini", coins = 1200,
                message = "I made laddus for our neighbours. Take the gold car and deliver all three boxes while they are still warm. And no eating on the way!",
                thanks = "Everyone loved the laddus. But one box was half empty... Sheru?",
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
                id = "party", name = "Party mood", from = "Bodyguards", coins = 700,
                message = "Boss, we stand all day like statues. Please teach us some steps!",
                thanks = "Best boss in the world! Our backs hurt, but we are happy.",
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
                id = "practice", name = "Morning practice", from = "Bodyguards", coins = 900,
                message = "Boss, we heard Kaal Bhai is sending his men to the beach. Let's practise in the garden first. Don't go easy on me!",
                thanks = "Ouch. I mean... very good, boss. I will sit here for a while.",
                steps = new[]
                {
                    QuestStep.Go("Meet your bodyguard on the lawn", -26, 26, QuestStep.By.Foot),
                    QuestStep.Fight("Win the practice fight", "Bodyguard", 1, .15f, -26, 31)
                }
            },
            new Quest
            {
                id = "wheelie", name = "Front wheel up", from = "Chhota Sheru", coins = 1000,
                message = "Bhai, my friends say nobody can hold a wheelie for four seconds. I told them you can. Please don't make me look silly!",
                thanks = "FOUR SECONDS! They are all quiet now. Helmet first, right Bhai?",
                steps = new[] { QuestStep.Wheelie("Hold a wheelie on the bike", 4) }
            },
            new Quest
            {
                id = "speed", name = "Faster than the wind", from = "Tiger Bhai", coins = 1500,
                message = "My old jeep can do 150. What can that golden car of yours do?",
                thanks = "I felt the wind from here. My jeep is hiding in the garage.",
                steps = new[] { QuestStep.Speed("Reach 170 km/h in a car", 170, QuestStep.By.Car) }
            },
            new Quest
            {
                id = "beachfight", name = "Kaal Bhai's men", from = "Kaal Bhai", coins = 2000,
                message = "So you are back, white lion. My men are waiting at the beach. Let's see if you still have it.",
                thanks = "They came home with stars around their heads. This is not over, Sheru.",
                steps = new[]
                {
                    QuestStep.Go("Go to the beach", 40, 88),
                    QuestStep.Fight("Teach Kaal Bhai's men some manners", "Kaal Bhai's man", 3, .45f, 40, 92)
                }
            },
            new Quest
            {
                id = "circle", name = "Full circle", from = "Kaal Bhai", coins = 2500, fireworks = true,
                message = "You call yourself king of this coast? One full round, the whole ring road. Beat my time and I will say it too.",
                thanks = "Hmm. Fine. King of the coast. But only until the next race!",
                steps = new[]
                {
                    QuestStep.Go("Drive to the start on the beach road", 10, 80),
                    QuestStep.Race("Beat Kaal Bhai's time", QuestStep.By.Any, 85, 110, 80, 200, 77, 250, 10, 250, -110, 200, -187, 80, -190, -80, -190, -200, -187, -250, -110, -250, 10, -200, 77, -110, 80, 0, 80)
                }
            }
        };
    }
}
