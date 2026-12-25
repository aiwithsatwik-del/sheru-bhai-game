using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>Starts everything, holds rupees and cheats, and connects the player, world and screens.</summary>
    [DefaultExecutionOrder(-100)]
    public class Game : MonoBehaviour
    {
        public static Game Instance { get; private set; }

        public Player player;
        public World world;
        public FollowCamera follow;
        public ClipPlayer[] crowd;                 // bodyguards and others who can dance
        public string carName = "Vajra", carPicture = "car_white_gold";
        public GameObject bikePrefab, superBikePrefab, carPrefab, whiteCarPrefab, blueCarPrefab, fighterPrefab;
        public string superBikeCredit = "";        // from the license.txt that came with the model
        public ExtraBike[] moreBikes = new ExtraBike[0];
        public ExtraCar[] moreCars = new ExtraCar[0];
        public Material goldMaterial;
        public Transform headBone;
        public Renderer[] sheruRenderers;
        public TextAsset cheatList, clipTable;
        public AudioSource voice;
        public AudioClip roarClip;

        /// <summary>A bike the owner brought. SceneBuilder lists those whose files are there.</summary>
        [System.Serializable]
        public class ExtraBike
        {
            public GameObject prefab;
            public string name, picture, cheat, credit;
        }

        public CheatBook Cheats { get; private set; }
        Money.Account account;
        public long Rupees => account.Balance;
        public IReadOnlyList<Money.Entry> Bank => account.Entries;
        public Quests Quests { get; private set; }
        public Talks Talks { get; private set; }
        public MusicBox Music { get; private set; }
        public PhotoCamera Photos { get; private set; }
        public event System.Action<long, long> MoneyChanged;

        readonly Dictionary<Renderer, Material[]> normalLook = new Dictionary<Renderer, Material[]>();
        readonly List<GameObject> called = new List<GameObject>(), extras = new List<GameObject>();
        string wanted;                             // the extra car that is being loaded
        float headSize = 1, slow = 1;
        bool paused, everyoneDances;
        float danceUntil, momentUntil, moment = 1;
        AudioClip ding, thump, crash, door, doorHandle, doorStop, doorShut, doorHeavy, doorTin;

        void Awake()
        {
            Instance = this;
            Application.targetFrameRate = Application.isMobilePlatform ? 30 : 60;
            QualitySettings.SetQualityLevel(PlayerPrefs.GetInt("quality", GoodQuality()), true);
            QualitySettings.vSyncCount = 0;
            gameObject.AddComponent<DetailKeeper>();
            gameObject.AddComponent<ViewKeeper>();
            Screen.sleepTimeout = SleepTimeout.NeverSleep;
            GameInput.LookSpeed = PlayerPrefs.GetFloat("look", 1);
            account = MoneyTest.OpenAccount();
            if (clipTable != null)
            {
                Move.Read(clipTable.text);
            }
            Vehicle.SpeedCheat = 1;
            Vehicle.EndlessBoost = false;
            Physics.gravity = Vector3.down * 9.81f;
            MakeCheats();
            Quests = gameObject.AddComponent<Quests>();
            Quests.Begin(this);
            Talks = gameObject.AddComponent<Talks>();
            Talks.Begin(this);
            Music = gameObject.AddComponent<MusicBox>();
            Photos = gameObject.AddComponent<PhotoCamera>();
            ding = Resources.Load<AudioClip>("Music/ding");
            thump = Resources.Load<AudioClip>("Music/thump");
            crash = Resources.Load<AudioClip>("Music/crash");
            door = Resources.Load<AudioClip>("Music/door");
            doorHandle = Resources.Load<AudioClip>("Music/car_door_handle");
            doorStop = Resources.Load<AudioClip>("Music/car_door_stop");
            doorShut = Resources.Load<AudioClip>("Music/car_door_shut");
            doorHeavy = Resources.Load<AudioClip>("Music/car_door_heavy");
            doorTin = Resources.Load<AudioClip>("Music/car_door_tin");
        }

        /// <summary>First choice of graphics from the phone's memory. The player can change it in Settings.</summary>
        static int GoodQuality() => SystemInfo.systemMemorySize < 3600 ? 0 : SystemInfo.systemMemorySize < 6500 ? 1 : 2;

        void Start()
        {
            foreach (var c in crowd) if (c != null) c.Play(0, "idle", "breathing");
        }

        void Update()
        {
            GameInput.ReadKeyboard();
            if (extras.Count > 1 && Time.frameCount % 90 == 0) LetGoOfExtras(30);
            if (momentUntil > 0 && Time.unscaledTime > momentUntil)
            {
                momentUntil = 0;
                moment = 1;
                SetTime();
            }
            if (danceUntil <= 0 || Time.time < danceUntil) return;
            danceUntil = 0;
            if (!everyoneDances) foreach (var c in crowd) if (c != null) c.Play(.3f, "idle", "breathing");
        }

        /// <summary>The bodyguards join in for a while.</summary>
        public void CrowdDances(float seconds)
        {
            danceUntil = Time.time + seconds;
            foreach (var c in crowd) if (c != null) c.Play(.3f, "dance_1", "wave", "idle_look_around");
        }

        /// <summary>Time runs slowly for a moment, in real seconds. Used for hits that should be felt.</summary>
        public void SlowMoment(float speed, float seconds)
        {
            if (momentUntil > 0 && moment < speed) return;
            moment = speed;
            momentUntil = Time.unscaledTime + seconds;
            SetTime();
        }

        public void Thump(float loud) => Sound(thump, loud);
        public void Door(float loud) => Sound(door, loud);
        public void Crash(float loud) => Sound(crash, loud);

        // The three sounds of a car door. A heavy door sounds softer, a light one like tin.
        public void DoorHandle() => Sound(doorHandle, .5f);
        public void DoorStop() => Sound(doorStop, .4f);
        public void DoorShut(float weight) => Sound(weight > 1.2f ? doorHeavy : weight < .9f ? doorTin : doorShut, .85f);

        void Sound(AudioClip clip, float loud)
        {
            if (voice != null && clip != null) voice.PlayOneShot(clip, loud);
        }

        /// <summary>The small sound for a ring, a crown or a finished step.</summary>
        public void Ding()
        {
            if (voice != null && ding != null) voice.PlayOneShot(ding, .6f);
        }

        void LateUpdate()
        {
            // Runs after the animation, so the big head is not undone each frame
            if (headBone != null && !Mathf.Approximately(headSize, 1)) headBone.localScale = Vector3.one * headSize;
        }

        public void Pause(bool on)
        {
            paused = on;
            GameInput.Clear();
            SetTime();
        }

        void SetTime()
        {
            float now = slow * moment;
            Time.timeScale = paused ? 0 : now;
            Time.fixedDeltaTime = .02f * Mathf.Max(now, .1f);
        }

        public void Earn(long rupees, string what)
        {
            long change = account.Move(rupees, true, what);
            if (change != 0) MoneyChanged?.Invoke(Rupees, change);
        }

        public long Pay(long rupees, string what)
        {
            long change = account.Move(rupees, false, what);
            if (change != 0) MoneyChanged?.Invoke(Rupees, change);
            return -change;
        }

        public void Roar(Vector3 from)
        {
            follow.Shake(1.6f);
            Talks.Roar();
            if (voice != null && roarClip != null) voice.PlayOneShot(roarClip);
        }

        void MakeCheats()
        {
            var c = Cheats = new CheatBook();
            c.Add("001", "Sports bike", _ => Call(bikePrefab), once: true);
            c.Add("002", "Sports car", _ => Call(carPrefab), once: true);
            c.Add("021", "White and gold supercar", _ => Call(whiteCarPrefab), once: true);
            if (superBikePrefab != null) c.Add("022", "Super bike", _ => Call(superBikePrefab), once: true);
            foreach (var b in moreBikes) c.Add(b.cheat, b.name, _ => Call(b.prefab), once: true);
            c.Add("023", "Black and blue supercar", _ => Call(blueCarPrefab), once: true);
            foreach (var car in moreCars) c.Add(car.cheat, car.title, _ => BringCar(car), once: true);
            c.Add("101", "Super speed", on => Vehicle.SpeedCheat = on ? 1.8f : 1);
            c.Add("102", "Unlimited boost", on => Vehicle.EndlessBoost = on);
            c.Add("201", "Super jump", on => player.jumpBoost = on ? 6 : 1);
            c.Add("202", "Super run", on => player.runBoost = on ? 2.6f : 1);
            c.Add("204", "Full health", _ => player.Heal(), once: true);
            c.Add("301", "Giant Sheru", on => player.SetSize(on ? 3 : 1), "size");
            c.Add("302", "Tiny Sheru", on => player.SetSize(on ? .35f : 1), "size");
            c.Add("303", "Big head", on =>
            {
                headSize = on ? 2.1f : 1;
                if (!on && headBone != null) headBone.localScale = Vector3.one;
            });
            c.Add("304", "Solid gold Sheru", Gold);
            c.Add("503", "Sunset", on => world.SetMood(on ? World.Mood.Sunset : World.Mood.Day), "time");
            c.Add("504", "Night", on => world.SetMood(on ? World.Mood.Night : World.Mood.Day), "time");
            c.Add("508", "Low gravity", on => Physics.gravity = Vector3.down * (on ? 2.6f : 9.81f));
            c.Add("511", "Slow motion", on =>
            {
                slow = on ? .35f : 1;
                SetTime();
            });
            c.Add("603", "Heavy rain", world.SetRain);
            c.Add("701", "Everyone dances", Dance);
            c.Add("801", "Add ₹100 crore", _ => Earn(1_000_000_000, "Cheat 801"), once: true);
            c.Add("912", "Fireworks show", _ => world.Fireworks(25), once: true);
            if (cheatList == null) return;
            foreach (var line in cheatList.text.Split('\n'))
            {
                var cells = line.Split('|');               // | number | name | build |
                if (cells.Length > 3 && CheatBook.Digits(cells[1]).Length == 8) c.AddLater(CheatBook.Digits(cells[1]), cells[2].Trim());
            }
        }

        /// <summary>What he drives now, or drove last.</summary>
        public Vehicle LastVehicle { get; set; }

        public void BringBike() => Call(bikePrefab);
        public void BringSuperBike() => Call(superBikePrefab);
        public void BringBike(ExtraBike b) => Call(b.prefab);
        public void BringCar() => Call(carPrefab);
        public void BringWhiteCar() => Call(whiteCarPrefab);
        public void BringBlueCar() => Call(blueCarPrefab);

        /// <summary>Any other vehicle, such as a car he won. It stands next to him.</summary>
        public Vehicle Bring(GameObject prefab)
        {
            var called = Call(prefab);
            return called != null ? called.GetComponent<Vehicle>() : null;
        }

        /// <summary>Loads one of the owner's cars and then brings it. Only one of them is kept, so they do not fill the memory.</summary>
        public void BringCar(ExtraCar car)
        {
            if (wanted == null) StartCoroutine(Fetch(car));
            wanted = car.file;
        }

        System.Collections.IEnumerator Fetch(ExtraCar car)
        {
            yield return null;
            string file;
            GameObject prefab;
            do
            {
                file = wanted;                                              // he may have picked another one in the meantime
                var loading = Resources.LoadAsync<GameObject>("Cars/" + file);
                yield return loading;
                prefab = loading.asset as GameObject;
            }
            while (file != wanted);
            wanted = null;
            if (prefab == null) yield break;
            LetGoOfExtras(0);
            extras.Add(Call(prefab));
        }

        /// <summary>The older extra cars go away and their pictures leave the memory. The one he sits in stays until he has walked off.</summary>
        void LetGoOfExtras(float away)
        {
            bool gone = false;
            for (int i = extras.Count - 1; i >= 0; i--)
            {
                var old = extras[i];
                if (old != null)
                {
                    if (player.Vehicle != null && player.Vehicle.gameObject == old || player.Climbing) continue;
                    if (away > 0 && (i == extras.Count - 1 || Vector3.Distance(old.transform.position, player.transform.position) < away)) continue;
                    Destroy(old);
                }
                extras.RemoveAt(i);
                gone = true;
            }
            if (gone) StartCoroutine(Tidy());
        }

        static System.Collections.IEnumerator Tidy()
        {
            yield return null;                                              // Destroy works at the end of the frame
            Resources.UnloadUnusedAssets();
        }

        GameObject Call(GameObject prefab)
        {
            if (prefab == null) return null;
            // A budget phone should not fill up with bikes, so the oldest one goes away
            called.RemoveAll(o => o == null);
            for (int i = 0; called.Count >= 3 && i < called.Count; i++)
            {
                if (player.Vehicle != null && player.Vehicle.gameObject == called[i]) continue;
                Destroy(called[i]);
                called.RemoveAt(i);
                break;
            }
            var from = player.Vehicle != null ? player.Vehicle.transform : player.transform;
            var place = from.position + from.right * 3.2f + from.forward * 1.5f;
            if (Physics.Raycast(place + Vector3.up * 6, Vector3.down, out var hit, 20, ~0, QueryTriggerInteraction.Ignore)) place = hit.point;
            if (player.Swim.InWater) place = player.LastDry;             // not into the sea
            var made = Instantiate(prefab, place + Vector3.up * .4f, Quaternion.Euler(0, from.eulerAngles.y, 0));
            called.Add(made);
            return made;
        }

        /// <summary>Morning after sleep, for example. The rain stops, and the cheats for time and rain count as off.</summary>
        public void SetTimeOfDay(World.Mood mood)
        {
            foreach (var c in Cheats.All) if (c.group == "time" || c.name == "Heavy rain") c.on = false;
            world.SetRain(false);
            world.SetMood(mood);
        }

        void Gold(bool on)
        {
            foreach (var r in sheruRenderers)
            {
                if (r == null) continue;
                if (!normalLook.ContainsKey(r)) normalLook[r] = r.sharedMaterials;
                var look = new Material[normalLook[r].Length];
                for (int i = 0; i < look.Length; i++) look[i] = on ? goldMaterial : normalLook[r][i];
                r.sharedMaterials = look;
            }
        }

        void Dance(bool on)
        {
            everyoneDances = on;
            foreach (var c in crowd)
            {
                if (c == null) continue;
                if (on) c.Play(.3f, "dance_1", "dance_2", "dance", "wave", "idle_look_around");
                else c.Play(.3f, "idle", "breathing");
            }
            if (on) player.Act(12, "dance_1", "dance_2", "dance", "wave", "idle_look_around");
        }

        public bool EveryoneDances => everyoneDances;
    }
}
