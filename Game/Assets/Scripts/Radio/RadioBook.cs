using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>The stations of the car radio, their songs, and what the host says. His words come from Resources/Radio/lines.txt, made by Tools/radio/lines.py.</summary>
    public static class RadioBook
    {
        public const string Host = "RJ Kiraak Kaaki";

        public class Song
        {
            public string file, name;
            public int plays = 1;                        // the short songs of the phone come more than once
            public Song(string file, string name, int plays = 1)
            {
                this.file = file;
                this.name = name;
                this.plays = plays;
            }
        }

        public class Station
        {
            public string id, number, name;
            public Song[] songs;

            // Where the station is, so that it seems to go on while nobody listens
            public int song = -1;
            public float place, leftAt, saidHello = -1000;
        }

        public class Line
        {
            public string id, station, when, text;
        }

        public static Station[] MakeStations() => new[]
        {
            new Station
            {
                id = "lion", number = "98.3", name = "LION FM",
                songs = new[]
                {
                    new Song("Radio/golden_mane", "Golden Mane"), new Song("Radio/crore_walk", "Crore Walk"),
                    new Song("Radio/toofan_drive", "Toofan Drive"), new Song("Music/king_of_the_coast", "King of the Coast", 2)
                }
            },
            new Station
            {
                id = "coast", number = "91.1", name = "COAST FM",
                songs = new[]
                {
                    new Song("Radio/moon_over_the_bay", "Moon over the Bay"), new Song("Radio/coconut_breeze", "Coconut Breeze"),
                    new Song("Music/beach_road", "Beach Road", 2)
                }
            },
            new Station
            {
                id = "dhol", number = "104.0", name = "DHOL FM",
                songs = new[]
                {
                    new Song("Radio/teenmaar_time", "Teenmaar Time"), new Song("Radio/biryani_bounce", "Biryani Bounce"),
                    new Song("Music/laddu_dance", "Laddu Dance", 2)
                }
            }
        };

        static List<Line> lines;
        static readonly Dictionary<string, List<Line>> bags = new Dictionary<string, List<Line>>();

        static List<Line> Lines
        {
            get
            {
                if (lines != null) return lines;
                lines = new List<Line>();
                var file = Resources.Load<TextAsset>("Radio/lines");
                if (file == null) return lines;
                foreach (var row in file.text.Split('\n'))
                {
                    var c = row.Trim().Split('|');
                    if (c.Length == 4) lines.Add(new Line { id = c[0], station = c[1], when = c[2], text = c[3] });
                }
                return lines;
            }
        }

        /// <summary>A line for this moment, or null. Every line has its turn before one comes again.</summary>
        public static Line Pick(string station, string when)
        {
            string key = station + when;
            if (!bags.TryGetValue(key, out var bag)) bags[key] = bag = new List<Line>();
            if (bag.Count == 0) bag.AddRange(Lines.FindAll(l => l.station == station && l.when == when));
            if (bag.Count == 0) return null;
            int i = Random.Range(0, bag.Count);
            var line = bag[i];
            bag.RemoveAt(i);
            return line;
        }
    }
}
