using System.Globalization;
using UnityEngine;

namespace SheruBhai.Tuning
{
    /// <summary>
    /// The workshop's prices are in rupees. This works with the coins of today and with Sheru's bank (branch chatgpt/money): a method
    /// that Game has itself always wins over the one here with the same name. When the bank is on main, Earn, Pay and AddCoins can go.
    /// </summary>
    static class Purse
    {
        const long Lakh = 100_000, Crore = 10_000_000;           // one old coin is one lakh, as in Money.cs

        /// <summary>The bank writes this key as soon as it opens.</summary>
        static bool Bank => PlayerPrefs.HasKey("rupees");

        public static long Balance(Game game)
        {
            if (Bank && long.TryParse(PlayerPrefs.GetString("rupees"), NumberStyles.Integer, CultureInfo.InvariantCulture, out long rupees)) return rupees;
            return PlayerPrefs.GetInt("coins", 500) * Lakh;
        }

        public static string Price(long rupees)
        {
            if (!Bank) return (rupees / Lakh).ToString("N0", CultureInfo.InvariantCulture) + " coins";
            return rupees >= Crore ? "₹" + (rupees / (double)Crore).ToString("0.##", CultureInfo.InvariantCulture) + " crore" : "₹" + rupees / Lakh + " lakh";
        }

        public static bool Buy(Game game, long rupees, string what)
        {
            if (Balance(game) < rupees) return false;
            if (rupees > 0) game.Pay(rupees, what);
            return true;
        }

        static long Pay(this Game game, long rupees, string what)
        {
            game.AddCoins(-(int)(rupees / Lakh));
            return rupees;
        }

        static void Earn(this Game game, long rupees, string what) => game.AddCoins((int)(rupees / Lakh));
        static void AddCoins(this Game game, int coins) => game.Earn(coins * Lakh, "Workshop");
    }
}
