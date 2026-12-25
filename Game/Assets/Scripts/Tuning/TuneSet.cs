using System;
using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai.Tuning
{
    /// <summary>How one car or bike is made up. Empty words and 0 mean "as the maker made it". Colours are written like "#7A0C1E".</summary>
    [Serializable]
    public class TuneSet
    {
        public string paint = "", trim = "", rims = "", neon = "";
        public int finish, wheel, horn;

        public static readonly string[] Finishes = { "Stock", "Gloss", "Metallic", "Pearl", "Matte", "Chrome" };
        public static readonly string[] Wheels = { "Stock", "Star", "Turbo", "Mesh", "Dish", "Royal" };
        public static readonly string[] Horns = { "Stock", "Highway truck", "Lion roar", "Auto rickshaw", "Train", "Royal fanfare", "Ship" };

        public bool Stock => string.IsNullOrEmpty(paint) && string.IsNullOrEmpty(trim) && string.IsNullOrEmpty(rims) && string.IsNullOrEmpty(neon) && finish == 0 && wheel == 0 && horn == 0;
        public TuneSet Copy() => (TuneSet)MemberwiseClone();

        /// <summary>What it costs to go from one look to this one, in rupees. Going back to stock is free.</summary>
        public long PriceFrom(TuneSet old)
        {
            const long lakh = 100_000;
            long sum = 0;
            if (paint != old.paint && paint != "") sum += 25 * lakh;
            if (trim != old.trim && trim != "") sum += 10 * lakh;
            if (rims != old.rims && rims != "") sum += 10 * lakh;
            if (neon != old.neon && neon != "") sum += 30 * lakh;
            if (finish != old.finish && finish > 0) sum += (finish == 5 ? 50 : 10) * lakh;
            if (wheel != old.wheel && wheel > 0) sum += 40 * lakh;
            if (horn != old.horn && horn > 0) sum += 5 * lakh;
            return sum;
        }

        // ------------------------------------------------ Sheru's own looks, one for each model

        static readonly Dictionary<string, TuneSet> known = new Dictionary<string, TuneSet>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void Forget() => known.Clear();

        /// <summary>"car_white_gold" for every white and gold car, however many there are.</summary>
        public static string ModelOf(GameObject o)
        {
            string name = o.name;
            int end = name.IndexOf('(');
            return (end > 0 ? name.Substring(0, end) : name).Trim();
        }

        /// <summary>Never null. A stock look when he has not changed this model.</summary>
        public static TuneSet Of(string model)
        {
            if (known.TryGetValue(model, out var look)) return look;
            string text = PlayerPrefs.GetString("look_" + model, "");
            if (text != "")
            {
                try { look = JsonUtility.FromJson<TuneSet>(text); }
                catch (ArgumentException) { }                // a broken line is a stock look
            }
            return known[model] = look ?? new TuneSet();
        }

        /// <summary>Sheru's vehicles of this model look like this from now on, also after a restart.</summary>
        public static void Save(string model, TuneSet look)
        {
            known[model] = look.Copy();
            if (look.Stock) PlayerPrefs.DeleteKey("look_" + model);
            else PlayerPrefs.SetString("look_" + model, JsonUtility.ToJson(look));
            PlayerPrefs.Save();
            foreach (var v in Vehicle.All)
                if (v != null && ModelOf(v.gameObject) == model && Workshop.IsHis(v)) CustomLook.Put(v.gameObject, look);
        }
    }
}
