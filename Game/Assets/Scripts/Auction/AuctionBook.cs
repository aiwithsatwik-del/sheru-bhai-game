using System.Collections.Generic;
using SheruBhai.Tuning;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>One thing that can be bought. The player always sees all of it before he bids.</summary>
    public class AuctionLot
    {
        public string id, name, about;
        public long worth;                       // rupees, shown as "Worth about"
        public string car;                       // the name of the car's prefab, or null for an antique
        public TuneSet look;
        public bool IsCar => car != null;
    }

    /// <summary>
    /// What is for sale and what people say. An antique needs a model with the same id in AuctionPart.
    /// The car named car_roadster must never be sold here: it is for the test version only.
    /// What they say is Telugu, with English meanings in Dialogue/Telugu/auction_lines.csv.
    /// </summary>
    public static class AuctionBook
    {
        const long Crore = 10_000_000;

        public static readonly AuctionLot[] Lots =
        {
            new AuctionLot { id = "gramophone", name = "Royal Gramophone", about = "Antique. Still plays, if you ask nicely.", worth = 4 * Crore },
            new AuctionLot { id = "ruby", name = "Ruby Raja", about = "Custom car. Deep red pearl with gold trim.", worth = 60 * Crore, car = "car_white_gold", look = new TuneSet { paint = "#7A0C1E", finish = 3, trim = "#E8B84A", rims = "#E8B84A", wheel = 5, neon = "#FF3040" } },
            new AuctionLot { id = "vase", name = "Palace Vase", about = "Antique. Please do not roar near it.", worth = 9 * Crore },
            new AuctionLot { id = "solid_gold", name = "Solid Gold Shahenshah", about = "Custom car. Gold everywhere, neon below.", worth = 150 * Crore, car = "car_white_gold", look = new TuneSet { paint = "#E8B030", finish = 5, trim = "#FFFFFF", rims = "#E8B030", wheel = 2, neon = "#FFC53D" } },
            new AuctionLot { id = "clock", name = "Grandfather Clock", about = "Antique. Always five minutes late, like Sheru.", worth = 14 * Crore },
            new AuctionLot { id = "midnight", name = "Midnight Maharaja", about = "Custom car. Matte black, purple light.", worth = 90 * Crore, car = "car_black_blue", look = new TuneSet { paint = "#0C0B12", finish = 4, trim = "#9A5CFF", rims = "#2A2636", wheel = 1, neon = "#9A5CFF" } },
            new AuctionLot { id = "throne", name = "Lion Throne", about = "Antique. Made for exactly one lion.", worth = 45 * Crore },
            new AuctionLot { id = "emerald", name = "Emerald Badshah", about = "Custom car. Metallic green and gold.", worth = 75 * Crore, car = "car_black_blue", look = new TuneSet { paint = "#0B5A3A", finish = 2, trim = "#E8B84A", rims = "#E8B84A", wheel = 3, neon = "#30FFA0" } },
            new AuctionLot { id = "telescope", name = "Brass Telescope", about = "Antique. Sees Kaal Bhai coming from afar.", worth = 7 * Crore },
            new AuctionLot { id = "diamond", name = "The Lion's Eye", about = "The largest diamond in the city.", worth = 500 * Crore }
        };

        public class Said
        {
            public readonly string id, text;
            public Said(string id, string text) { this.id = id; this.text = text; }
        }

        public static readonly Said
            Welcome = new Said("auction_001", "అందరూ ఇటు చూడండి! షేరు భాయ్ వచ్చారు!"),
            Begin = new Said("auction_sheru_001", "మొదలుపెట్టండి."),
            Car = new Said("auction_002", "ఇలాంటి కారు ప్రపంచంలో ఒక్కటే ఉంది!"),
            Antique = new Said("auction_003", "ఇది రాజుల కాలం నాటిది! జాగ్రత్తగా చూడండి!"),
            Once = new Said("auction_004", "ఒకటోసారి!"),
            Twice = new Said("auction_005", "రెండోసారి!"),
            Sold = new Said("auction_006", "మూడోసారి! అమ్ముడైంది!"),
            NoBid = new Said("auction_007", "ఎవరికీ వద్దా? సరే, తర్వాతిది!"),
            Shock = new Said("auction_008", "అ... అంత డబ్బా?!"),
            End = new Said("auction_009", "వేలం ముగిసింది. షేరు భాయ్‌కి దారి ఇవ్వండి!"),
            AskPrice = new Said("auction_tiger_004", "ఇతను అసలు ధర చూశాడా?"),
            LastWord = new Said("auction_sheru_007", "ధర చూసేవాళ్లు కొనలేరు.");

        /// <summary>A line by its name in the films.</summary>
        public static Said Find(string name) => name switch
        {
            "Welcome" => Welcome, "Begin" => Begin, "Car" => Car, "Antique" => Antique, "Once" => Once, "Twice" => Twice, "Sold" => Sold,
            "NoBid" => NoBid, "Shock" => Shock, "End" => End, "AskPrice" => AskPrice, "LastWord" => LastWord, _ => null
        };

        /// <summary>After a bid that is far too high. He never says it louder than needed.</summary>
        public static readonly Said[] Aura =
        {
            new Said("auction_sheru_002", "ధర అడగలేదు. ప్యాక్ చేయండి."),
            new Said("auction_sheru_003", "చిల్లర మీరే ఉంచుకోండి."),
            new Said("auction_sheru_004", "అది నా పాకెట్ మనీ.")
        };

        public static readonly Said[] Won =
        {
            new Said("auction_sheru_005", "బాగుంది. ఇంటికి పంపండి."),
            new Said("auction_sheru_006", "అనుకున్నదే.")
        };

        /// <summary>What a rival says when he bids, when he gives up, and when he wins.</summary>
        public static readonly Dictionary<string, Said[]> Rivals = new Dictionary<string, Said[]>
        {
            ["tiger_bhai"] = new[] { new Said("auction_tiger_001", "నేను ఇంకా ఎక్కువ ఇస్తాను!"), new Said("auction_tiger_002", "అయ్యో, నా డబ్బులన్నీ అయిపోయాయి!"), new Said("auction_tiger_003", "గెలిచాను! చూశావా షేరూ?") },
            ["kaal_bhai"] = new[] { new Said("auction_kaal_001", "పక్కకు తప్పుకోండి. ఇది నాది."), new Said("auction_kaal_002", "ఈసారికి వదిలేస్తున్నాను."), new Said("auction_kaal_003", "చూశావా? రాజును నేనే.") },
            ["black_panther"] = new[] { new Said("auction_panther_001", "నాకు ఇది కావాలి."), new Said("auction_panther_002", "సరే, నువ్వే తీసుకో షేరూ."), new Said("auction_panther_003", "ఎప్పటిలాగే, నాదే.") }
        };

        /// <summary>A clean amount: 1, 2 or 5 and zeros, near a tenth of the price.</summary>
        public static long StepFor(long price)
        {
            long unit = 1;
            while (unit * 10 <= price / 10) unit *= 10;
            long times = price / 10 / unit;
            return unit * (times >= 5 ? 5 : times >= 2 ? 2 : 1);
        }

        public static long Clean(double rupees)
        {
            long unit = 1;
            while (unit * 100 <= rupees) unit *= 10;
            return (long)(rupees / unit) * unit;
        }
    }
}
