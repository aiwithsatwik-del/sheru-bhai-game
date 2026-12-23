using System.Collections.Generic;

namespace SheruBhai
{
    /// <summary>Menu words. Telugu first. Names stay in English letters. A native speaker still has to check these.</summary>
    public static class Texts
    {
        public static bool Telugu = true;

        static readonly Dictionary<string, (string te, string en)> words = new Dictionary<string, (string, string)>
        {
            ["phone"] = ("ఫోన్", "Phone"),
            ["estate"] = ("రాజభవనం", "The mansion"),
            ["coast"] = ("సముద్ర తీరం", "The coast"),
            ["quests"] = ("కిరీటం వేట", "Crown hunt"),
            ["dialer"] = ("డయలర్", "Dialer"),
            ["map"] = ("మ్యాప్", "Map"),
            ["garage"] = ("గ్యారేజ్", "Garage"),
            ["camera"] = ("కెమెరా", "Camera"),
            ["music"] = ("సంగీతం", "Music"),
            ["messages"] = ("సందేశాలు", "Messages"),
            ["settings"] = ("సెట్టింగ్స్", "Settings"),
            ["keypad"] = ("కీప్యాడ్", "Keypad"),
            ["found"] = ("కనుగొన్నవి", "Found"),
            ["calling"] = ("కాల్ అవుతోంది…", "Calling…"),
            ["on"] = ("ఆన్ అయింది", "Turned on"),
            ["off"] = ("ఆఫ్ అయింది", "Turned off"),
            ["done"] = ("వచ్చేసింది!", "Done!"),
            ["alloff"] = ("అన్నీ ఆఫ్ అయ్యాయి", "All cheats are off"),
            ["wrong"] = ("తప్పు నంబర్", "Wrong number"),
            ["soon"] = ("త్వరలో వస్తుంది", "Coming soon"),
            ["none"] = ("ఇంకా ఏమీ దొరకలేదు. SHERU నంబర్లు ట్రై చేయండి.", "Nothing yet. Try numbers that spell SHERU."),
            ["ride"] = ("ఎక్కు", "Get in"),
            ["leave"] = ("దిగు", "Get out"),
            ["slowfirst"] = ("ముందు స్లో చేయండి", "Slow down first"),
            ["kmh"] = ("కి.మీ/గం", "km/h"),
            ["language"] = ("భాష", "Language"),
            ["counter"] = ("FPS చూపించు", "Show FPS"),
            ["quality"] = ("గ్రాఫిక్స్", "Graphics"),
            ["low"] = ("తక్కువ", "Low"),
            ["medium"] = ("మధ్యస్థం", "Medium"),
            ["high"] = ("ఎక్కువ", "High"),
            ["lookspeed"] = ("కెమెరా వేగం", "Camera speed"),
            ["slow"] = ("నెమ్మది", "Slow"),
            ["normal"] = ("మామూలు", "Normal"),
            ["fast"] = ("వేగం", "Fast"),
            ["bike"] = ("స్పోర్ట్స్ బైక్", "Sports bike"),
            ["car"] = ("గోల్డ్ కారు", "Gold car"),
            ["whitecar"] = ("వజ్ర", "Vajra"),
            ["bring"] = ("తీసుకురా", "Bring it"),
            ["go"] = ("దారి చూపు", "Show the way"),
            ["clear"] = ("తీసేయి", "Clear"),
            ["tapmap"] = ("మ్యాప్ మీద నొక్కండి", "Tap a place on the map"),
            ["arrived"] = ("వచ్చేశాం!", "You are here!"),
            ["yes"] = ("అవును", "Yes"),
            ["no"] = ("కాదు", "No"),
        };

        public static string Get(string key) => words.TryGetValue(key, out var w) ? (Telugu ? w.te : w.en) : key;
    }
}
