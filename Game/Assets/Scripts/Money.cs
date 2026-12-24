using System;
using System.Collections.Generic;
using System.Globalization;
using UnityEngine;

namespace SheruBhai
{
    public static class Money
    {
        public const long Start = 10_000_000_000_000, Limit = 100_000_000_000_000_000;
        const long Lakh = 100_000, Crore = 10_000_000;
        static readonly NumberFormatInfo Indian = new NumberFormatInfo
        {
            NumberGroupSeparator = ",", NumberGroupSizes = new[] { 3, 2 }, NumberDecimalSeparator = "."
        };

        public static string Full(long value) => Format(value, 1, "");
        public static string Short(long value)
        {
            if (value >= Crore || value <= -Crore) return Format(value, Crore, " crore");
            if (value >= Lakh || value <= -Lakh) return Format(value, Lakh, " lakh");
            return Full(value);
        }

        static string Format(long value, long unit, string suffix)
        {
            // Decimal also handles the magnitude of long.MinValue.
            decimal magnitude = Math.Abs((decimal)value);
            long hundredths = (long)(magnitude % unit * 100 / unit);
            string fraction = hundredths == 0 ? "" : "." + hundredths.ToString("D2", Indian).TrimEnd('0');
            return (value < 0 ? "−₹" : "₹") + decimal.Truncate(magnitude / unit).ToString("N0", Indian) + fraction + suffix;
        }

        public static string Change(long value) => (value > 0 ? "+" : "") + Short(value);
        public static long Repair(float condition) => Mathf.CeilToInt(Mathf.Clamp01(1 - condition) * 30) * 1_000_000L;

        [Serializable]
        public class Entry
        {
            public string what;
            public long amount, day;

            public string Date(DateTime today)
            {
                var date = new DateTime(day);
                int days = (today.Date - date).Days;
                return days == 0 ? "Today" : days == 1 ? "Yesterday" : date.ToString("d MMM yyyy", CultureInfo.InvariantCulture);
            }
        }

        [Serializable]
        class History { public List<Entry> items = new List<Entry>(); }

        // The command-line test uses its own two keys and an injected legacy
        // balance. It never needs to write to the older game's preferences.
        internal static int Legacy => PlayerPrefs.GetInt("coins", 500);

        internal sealed class Account
        {
            readonly string balanceKey, historyKey;
            History history;
            public long Balance { get; private set; }
            public IReadOnlyList<Entry> Entries => history.items;

            public Account(string prefix = "", int? legacy = null)
            {
                balanceKey = prefix + "rupees";
                historyKey = prefix + "bank";
                if (!long.TryParse(PlayerPrefs.GetString(balanceKey), NumberStyles.Integer, CultureInfo.InvariantCulture, out long value))
                    value = Start + (legacy ?? Legacy) * Lakh;
                Balance = Math.Clamp(value, 0, Limit);
                if (PlayerPrefs.GetString(balanceKey) != Balance.ToString(CultureInfo.InvariantCulture))
                    SaveBalance();
                history = ReadHistory(PlayerPrefs.GetString(historyKey));
            }

            static History ReadHistory(string json)
            {
                if (!string.IsNullOrEmpty(json))
                {
                    try
                    {
                        var h = JsonUtility.FromJson<History>(json);
                        if (h?.items != null && h.items.Count <= 30 && h.items.TrueForAll(e =>
                            e != null && !string.IsNullOrWhiteSpace(e.what) && e.amount != 0 &&
                            e.amount >= -Limit && e.amount <= Limit && e.day > 0 && e.day <= DateTime.MaxValue.Ticks))
                            return h;
                    }
                    catch (ArgumentException) { }
                }
                return new History();
            }

            void SaveBalance()
            {
                PlayerPrefs.SetString(balanceKey, Balance.ToString(CultureInfo.InvariantCulture));
                PlayerPrefs.Save();
            }

            public long Move(long requested, bool credit, string what)
            {
                if (requested < 0)
                {
                    Debug.LogError("Negative rupee amount for " + what);
                    return 0;
                }
                long change = credit ? Math.Min(requested, Limit - Balance) : -Math.Min(requested, Balance);
                if (change == 0) return 0;
                Balance += change;
                var list = history.items;
                if (list.Count == 30) list.RemoveAt(29);
                list.Insert(0, new Entry { what = string.IsNullOrWhiteSpace(what) ? "Payment" : what, amount = change, day = DateTime.Today.Ticks });
                PlayerPrefs.SetString(historyKey, JsonUtility.ToJson(history));
                SaveBalance();
                return change;
            }
        }
    }
}
