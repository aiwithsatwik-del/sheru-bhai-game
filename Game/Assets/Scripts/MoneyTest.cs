using System;
using System.Collections;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;

namespace SheruBhai
{
    // SheruBhai.exe -moneytest FOLDER. Only disposable, namespaced keys are
    // ever written, including during Game.Awake before this component starts.
    public sealed class MoneyTest : MonoBehaviour
    {
        static readonly string[] Args = Environment.GetCommandLineArgs();
        static readonly int Flag = Array.IndexOf(Args, "-moneytest");
        static readonly bool Enabled = Flag >= 0 && Flag + 1 < Args.Length;
        static readonly string Prefix = Enabled ? "moneytest." + Guid.NewGuid().ToString("N") + "." : "";
        readonly StringBuilder report = new StringBuilder();
        int failures;
        string folder;

        internal static Money.Account OpenAccount() => Enabled ? new Money.Account(Prefix, 500) : new Money.Account();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Wake()
        {
            if (Enabled) new GameObject("Money test").AddComponent<MoneyTest>();
        }

        void Check(bool pass, string name)
        {
            if (!pass) failures++;
            report.AppendLine((pass ? "PASS " : "FAIL ") + name);
        }

        static void Clear()
        {
            PlayerPrefs.DeleteKey(Prefix + "rupees");
            PlayerPrefs.DeleteKey(Prefix + "bank");
            PlayerPrefs.Save();
        }

        IEnumerator Start()
        {
            Application.runInBackground = true;
            folder = Args[Flag + 1];
            Directory.CreateDirectory(folder);
            var culture = CultureInfo.CurrentCulture;
            var ui = CultureInfo.CurrentUICulture;
            int legacy = Money.Legacy;
            string balance = PlayerPrefs.GetString("rupees"), bank = PlayerPrefs.GetString("bank");
            var suite = Run();
            try
            {
                while (true)
                {
                    try { if (!suite.MoveNext()) break; }
                    catch (Exception e) { Check(false, e.ToString()); break; }
                    yield return suite.Current;
                }
            }
            finally
            {
                CultureInfo.CurrentCulture = culture;
                CultureInfo.CurrentUICulture = ui;
                Clear();
                Check(legacy == Money.Legacy && balance == PlayerPrefs.GetString("rupees") &&
                    bank == PlayerPrefs.GetString("bank"), "original save unchanged");
                File.WriteAllText(Path.Combine(folder, "report.txt"), report.ToString());
                Debug.Log(report.ToString());
                Application.Quit(failures == 0 ? 0 : 1);
            }
        }

        void Formats()
        {
            foreach (string locale in new[] { "de-DE", "hi-IN", "ar-SA" })
            {
                CultureInfo.CurrentCulture = CultureInfo.CurrentUICulture = new CultureInfo(locale);
                void Pair(long value, string full, string brief) =>
                    Check(Money.Full(value) == full && Money.Short(value) == brief, locale + " " + full + " / " + brief);
                Pair(0, "₹0", "₹0");
                Pair(60, "₹60", "₹60");
                Pair(-60, "−₹60", "−₹60");
                Pair(99_999, "₹99,999", "₹99,999");
                Pair(100_000, "₹1,00,000", "₹1 lakh");
                Pair(125_000, "₹1,25,000", "₹1.25 lakh");
                Pair(14_999_999, "₹1,49,99,999", "₹1.49 crore");
                Pair(10_000_000, "₹1,00,00,000", "₹1 crore");
                Pair(Money.Start, "₹1,00,00,00,00,00,000", "₹10,00,000 crore");
                Pair(Money.Limit, "₹1,00,00,00,00,00,00,00,000", "₹10,00,00,00,000 crore");
            }
        }

        IEnumerator Run()
        {
            yield return new WaitForSecondsRealtime(1);
            var g = Game.Instance;
            var hud = Hud.Now;
            var culture = CultureInfo.CurrentCulture;
            var ui = CultureInfo.CurrentUICulture;
            Formats();
            CultureInfo.CurrentCulture = culture;
            CultureInfo.CurrentUICulture = ui;
            long initial = Money.Start + 50_000_000;
            Check(g.Rupees == initial && g.Bank.Count == 0, "new account");
            foreach (int old in new[] { 500, 12345 })
            {
                Clear();
                long expected = Money.Start + old * 100_000L;
                Check(new Money.Account(Prefix, old).Balance == expected, "legacy " + old);
                Check(new Money.Account(Prefix, 1).Balance == expected, "load twice");
            }
            PlayerPrefs.SetString(Prefix + "rupees", "bad");
            PlayerPrefs.SetString(Prefix + "bank", "{");
            var account = new Money.Account(Prefix, 500);
            Check(account.Balance == initial && account.Entries.Count == 0, "bad balance and history");
            for (int i = 1; i <= 32; i++) account.Move(i, true, "Test");
            var saved = new Money.Account(Prefix);
            Check(saved.Entries.Count == 30 && saved.Entries[0].amount == 32 && saved.Entries[29].amount == 3, "last 30 newest first");
            Check(Money.Repair(0) == 30_000_000 && Money.Repair(.5f) == 15_000_000, "repair prices");
            Clear();
            Check(OpenAccount().Balance == initial, "restored fixture");
            yield return new WaitForSecondsRealtime(2.1f);
            Capture("hud");
            yield return new WaitForSecondsRealtime(.2f);
            var q = QuestBook.All[0];
            g.Quests.Reward(q, true);
            Check(g.Rupees == initial + q.rupees, "quest payout");
            yield return new WaitForSecondsRealtime(.9f);
            Capture("reward");
            yield return new WaitForSecondsRealtime(3.6f);
            RepairBay.Charge(g, hud, .5f);
            Check(g.Rupees == initial + q.rupees - 15_000_000, "garage payment");
            yield return new WaitForSecondsRealtime(.9f);
            Capture("repair");
            yield return new WaitForSecondsRealtime(1.6f);
            g.Pay(60, "Coast Cafe");
            yield return new WaitForSecondsRealtime(.8f);
            Capture("payment");
            yield return new WaitForSecondsRealtime(.2f);
            hud.OpenPhone();
            yield return new WaitForSecondsRealtime(.7f);
            Capture("phone");
            yield return new WaitForSecondsRealtime(.2f);
            hud.Phone.Bank();
            yield return new WaitForSecondsRealtime(.7f);
            Capture("bank");
            yield return new WaitForSecondsRealtime(.8f);
            Check(new Money.Account(Prefix).Balance == g.Rupees, "saved balance");
            long before = g.Rupees;
            g.Quests.Reward(q, false);
            Check(g.Rupees == before + q.rupees/4, "replay pays a quarter");
            before = g.Rupees;
            long last = 0, delta = 0;
            void Changed(long total, long change) { last = total; delta = change; }
            g.MoneyChanged += Changed;
            g.Earn(long.MaxValue, "Limit");
            Check(g.Rupees == Money.Limit && last == Money.Limit && delta == Money.Limit - before, "ceiling and credit event");
            Check(g.Pay(long.MaxValue, "Overdraft") == Money.Limit && last == 0 && delta == -Money.Limit, "partial debit and event");
            Check(g.Pay(1, "Empty") == 0 && g.Rupees == 0, "zero floor");
            g.MoneyChanged -= Changed;
        }

        void Capture(string name)
        {
            ScreenCapture.CaptureScreenshot(Path.Combine(folder, name + ".png"));
        }

#if UNITY_EDITOR
        // Private test player, separate from both release builds and saves.
        public static void Build()
        {
            var setup = Type.GetType("SheruBhai.EditorTools.ProjectSetup, SheruBhai.Editor", true);
            setup.GetMethod("All").Invoke(null, null);
            Rebuild();
        }

        public static void Rebuild()
        {
            UnityEditor.PlayerSettings.productName = "Sheru Cafe Tests";
            var output = Path.Combine(Path.GetTempPath(), "SheruCafeTests", "SheruBhai.exe");
            Directory.CreateDirectory(Path.GetDirectoryName(output));
            var result = UnityEditor.BuildPipeline.BuildPlayer(new[] { "Assets/Scenes/Estate.unity" },
                output, UnityEditor.BuildTarget.StandaloneWindows64, UnityEditor.BuildOptions.CompressWithLz4);
            Debug.Log("Money test build " + result.summary.result);
            if (result.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded) UnityEditor.EditorApplication.Exit(1);
        }
#endif
    }
}
