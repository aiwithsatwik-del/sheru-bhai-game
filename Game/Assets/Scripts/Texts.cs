using System.Collections.Generic;

namespace SheruBhai
{
    /// <summary>Every word on the screen. The game is in English. Kept in one place so another language can be added later.</summary>
    public static class Texts
    {
        static readonly Dictionary<string, string> words = new Dictionary<string, string>
        {
            ["estate"] = "The mansion",
            ["coast"] = "The coast",
            ["quests"] = "Quests",
            ["dialer"] = "Dialer",
            ["map"] = "Map",
            ["garage"] = "Garage",
            ["camera"] = "Camera",
            ["music"] = "Music",
            ["messages"] = "Messages",
            ["settings"] = "Settings",
            ["keypad"] = "Keypad",
            ["found"] = "Found",
            ["calling"] = "Calling…",
            ["on"] = "Turned on",
            ["off"] = "Turned off",
            ["done"] = "Done!",
            ["alloff"] = "All cheats are off",
            ["wrong"] = "Wrong number",
            ["soon"] = "Coming soon",
            ["none"] = "Nothing yet. Try numbers that spell SHERU.",
            ["start"] = "Start",
            ["again"] = "Play again",
            ["stop"] = "Stop quest",
            ["locked"] = "Finish the quest before this one",
            ["complete"] = "Quest complete!",
            ["newmessage"] = "New message. Open your phone",
            ["coins"] = "coins",
            ["takephoto"] = "Take photos",
            ["nophotos"] = "No photos yet. Take your first one!",
            ["saved"] = "Photo saved",
            ["volume"] = "Music volume",
            ["musicoff"] = "Music off",
            ["credits"] = "Credits",
            ["show"] = "Show",
            ["ride"] = "Get in",
            ["leave"] = "Get out",
            ["slowfirst"] = "Slow down first",
            ["counter"] = "Show FPS",
            ["quality"] = "Graphics",
            ["low"] = "Low",
            ["medium"] = "Medium",
            ["high"] = "High",
            ["lookspeed"] = "Camera speed",
            ["slow"] = "Slow",
            ["normal"] = "Normal",
            ["fast"] = "Fast",
            ["bike"] = "Sports bike",
            ["car"] = "Gold car",
            ["whitecar"] = "Vajra",
            ["bring"] = "Bring it",
            ["go"] = "Show the way",
            ["clear"] = "Clear",
            ["tapmap"] = "Tap a place on the map",
            ["arrived"] = "You are here!",
            ["yes"] = "Yes",
            ["no"] = "No",
            ["kmh"] = "Km/h",
            ["controls"] = "Show keys",
            ["quit"] = "Quit game",
        };

        public static string Get(string key) => words.TryGetValue(key, out var w) ? w : key;
    }
}
