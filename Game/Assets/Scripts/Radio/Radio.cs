using UnityEngine;
using UnityEngine.UIElements;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace SheruBhai
{
    /// <summary>
    /// The radio in the cars: three stations with our own music, and RJ Kiraak Kaaki, a crow who talks about how Sheru drives.
    /// It starts by itself. His recordings are Resources/Voices/kaaki_001 and so on. Until they exist he caws and his words are only text.
    /// </summary>
    public class Radio : MonoBehaviour
    {
        const string Saved = "radio_station";

        Game game;
        RadioBook.Station[] stations;
        AudioSource music, mouth, sounds;
        AudioClip dial, caw;
        Car car;
        int on;                                          // the number of stations means off
        int phoneSong;
        float songEnds, tryAgain, loud, now;

        // The host
        string wish;                                     // what he wants to talk about next
        float wishAt, talksUntil, quietUntil, fastFor, stillFor, nextFast, nextSlow, nextCrash, condition;
        World.Mood mood;
        bool raining;

        // On the screen
        RoundButton button;
        VisualElement panel, speech;
        Label panelTitle, panelSong, words;
        float panelUntil;

        bool Playing => car != null && on < stations.Length;
        RadioBook.Station Now => stations[on];

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Begin()
        {
            if (Game.Instance != null && Game.Instance.GetComponent<Radio>() == null) Game.Instance.gameObject.AddComponent<Radio>();
        }

        void Start()
        {
            game = Game.Instance;
            stations = RadioBook.MakeStations();
            on = Mathf.Clamp(PlayerPrefs.GetInt(Saved, 0), 0, stations.Length);
            music = Source();
            mouth = Source();
            sounds = Source();
            music.loop = true;
            dial = Resources.Load<AudioClip>("Radio/dial");
            caw = Resources.Load<AudioClip>("Radio/caw");
            if (Hud.Now == null) return;
            Hud.Now.Built += Show;
            if (Hud.Now.Extra != null) Show(Hud.Now.Extra);
        }

        AudioSource Source()
        {
            var s = gameObject.AddComponent<AudioSource>();
            s.playOnAwake = false;
            s.spatialBlend = 0;
            return s;
        }

        void OnDestroy()
        {
            if (Hud.Now != null) Hud.Now.Built -= Show;
        }

        void Update()
        {
            now = Time.unscaledTime;
            var sits = game.player.Vehicle as Car;
            if (sits != car)
            {
                bool was = car != null;
                car = sits;
                if (car == null) GetOut();
                else GetIn(was);
            }
            if (car != null) ReadKeys();
            if (Playing)
            {
                if (game.Music.Playing != phoneSong && game.Music.Playing >= 0) Tune(stations.Length, false);        // he picked a song on his phone
                phoneSong = game.Music.Playing;
            }
            if (Playing)
            {
                if (now > songEnds) NextSong();
                else if (!music.isPlaying && music.clip != null && now > tryAgain)       // the sound of a phone stops when headphones come out
                {
                    tryAgain = now + 2;
                    music.Play();
                }
                Watch();
                Talk();
            }
            Mix();
            Draw();
        }

        // ------------------------------------------------------------ stations and songs

        void GetIn(bool fromAnotherCar)
        {
            condition = car.Condition;
            mood = game.world.CurrentMood;
            raining = game.world.Raining;
            fastFor = stillFor = 0;
            phoneSong = game.Music.Playing;
            if (on < stations.Length && !fromAnotherCar) Resume();
            ShowPanel();
        }

        void GetOut()
        {
            if (on < stations.Length) Leave();
            on = Mathf.Clamp(PlayerPrefs.GetInt(Saved, 0), 0, stations.Length);          // a phone song replaced the radio only for this ride
            game.Music.Hushed = false;
        }

        /// <summary>The next station. After the last one it is off.</summary>
        void Turn(int way)
        {
            int count = stations.Length + 1;
            Tune((on + way + count) % count, true);
        }

        void Tune(int to, bool keep)
        {
            if (on < stations.Length) Leave();
            on = to;
            if (keep)
            {
                PlayerPrefs.SetInt(Saved, on);
                Sound(dial, .8f);
            }
            if (on < stations.Length) Resume();
            else game.Music.Hushed = false;
            phoneSong = game.Music.Playing;
            ShowPanel();
        }

        void Leave()
        {
            Now.place = Now.song < 0 || music.clip == null ? 0 : Length(Now.songs[Now.song], music.clip) - (songEnds - now);
            Now.leftAt = now;
            mouth.Stop();
            talksUntil = 0;
            wish = null;
        }

        static float Length(RadioBook.Song song, AudioClip clip) => clip.length * song.plays;

        /// <summary>The station went on while he was away, so he comes back in the middle of a song.</summary>
        void Resume()
        {
            game.Music.Hushed = true;
            loud = 0;
            var s = Now;
            if (s.song < 0) s.song = Random.Range(0, s.songs.Length);
            else
            {
                s.place += now - s.leftAt;
                var clip = Resources.Load<AudioClip>(s.songs[s.song].file);
                if (clip != null && s.place > Length(s.songs[s.song], clip) - 8)
                {
                    s.song = (s.song + 1) % s.songs.Length;
                    s.place = 0;
                }
            }
            Play(s.place);
            if (now - s.saidHello < 90) return;
            s.saidHello = now;
            Wish("hello", 1.4f);
        }

        void NextSong()
        {
            Now.song = (Now.song + 1) % Now.songs.Length;
            Play(0);
            Sound(Resources.Load<AudioClip>("Radio/sign_" + Now.id), .7f);
            ShowPanel();
            string sky = raining ? "rain" : mood == World.Mood.Night ? "night" : mood == World.Mood.Sunset ? "sunset" : "song";
            float r = Random.value;
            Wish(r < .25f ? "ad" : r < .5f ? sky : "song", 2);
        }

        void Play(float from)
        {
            var song = Now.songs[Now.song];
            var clip = Resources.Load<AudioClip>(song.file);
            music.clip = clip;
            if (clip == null)
            {
                songEnds = now + 5;                      // a missing file must not be asked for in every frame
                return;
            }
            music.time = Mathf.Repeat(from, clip.length - .1f);
            music.Play();
            songEnds = now + Length(song, clip) - from;
        }

        // ------------------------------------------------------------ the host

        void Wish(string about, float wait)
        {
            wish = about;
            wishAt = now + wait;
        }

        /// <summary>What happens on the road and in the sky, so that he can talk about it.</summary>
        void Watch()
        {
            float hurt = condition - car.Condition;
            condition = car.Condition;
            if (hurt > .06f && now > nextCrash)
            {
                nextCrash = now + 25;
                mouth.Stop();                            // he stops in the middle of a word
                talksUntil = 0;
                Wish("crash", .9f);
            }
            float speed = Mathf.Abs(car.Speed);
            fastFor = speed > car.topSpeed * .85f ? fastFor + Time.deltaTime : 0;
            stillFor = speed < 1 ? stillFor + Time.deltaTime : 0;
            if (fastFor > 3 && now > nextFast && now > quietUntil && wish == null)
            {
                nextFast = now + 75;
                Wish("fast", 0);
            }
            if (stillFor > 25 && now > nextSlow && now > quietUntil && wish == null)
            {
                nextSlow = now + 180;
                Wish("slow", 0);
            }
            if (game.world.Raining && !raining) Wish("rain", 3);
            else if (game.world.CurrentMood != mood && game.world.CurrentMood != World.Mood.Day) Wish(game.world.CurrentMood == World.Mood.Night ? "night" : "sunset", 3);
            raining = game.world.Raining;
            mood = game.world.CurrentMood;
        }

        void Talk()
        {
            if (talksUntil > 0 && now > talksUntil)
            {
                talksUntil = 0;
                quietUntil = now + 15;
            }
            if (wish == null || now < wishAt || talksUntil > 0) return;
            if (game.Talks.Line != "")                   // somebody in the car is talking
            {
                wish = null;
                return;
            }
            var line = RadioBook.Pick(Now.id, wish);
            wish = null;
            if (line == null) return;
            var clip = Resources.Load<AudioClip>("Voices/" + line.id);
            float seconds = 1.5f + Letters(line.text) * .07f;
            if (clip != null)
            {
                mouth.clip = clip;
                mouth.Play();
                seconds = clip.length;
            }
            else Sound(caw, .55f);
            talksUntil = now + seconds + .4f;
            if (words != null) words.text = line.text;
        }

        /// <summary>Letters without the Telugu signs attached to them, which add no width to read.</summary>
        static int Letters(string text)
        {
            int count = 0;
            foreach (char c in text) if (char.IsLetterOrDigit(c)) count++;
            return count;
        }

        // ------------------------------------------------------------ sound

        void Sound(AudioClip clip, float volume)
        {
            if (clip != null) sounds.PlayOneShot(clip, volume);
        }

        /// <summary>The music gets quiet while he talks. The volume is the one in the phone's music app.</summary>
        void Mix()
        {
            bool others = game.Talks.Line != "";
            float goal = !Playing ? 0 : talksUntil > 0 || others ? .3f : now > songEnds - 1.2f ? 0 : 1;
            loud = Mathf.MoveTowards(loud, goal, Time.unscaledDeltaTime * 1.8f);
            if (loud <= 0 && !Playing && music.isPlaying) music.Stop();
            music.volume = game.Music.Volume * loud;
            mouth.volume = sounds.volume = Mathf.Sqrt(game.Music.Volume);
        }

        // ------------------------------------------------------------ keys and screen

        void ReadKeys()
        {
#if ENABLE_INPUT_SYSTEM
            if (Time.timeScale <= 0) return;             // the phone is open
            var keys = Keyboard.current;
            var pad = Gamepad.current;
            if (keys != null && keys[Key.N].wasPressedThisFrame || pad != null && pad.dpad.right.wasPressedThisFrame) Turn(1);
            else if (pad != null && pad.dpad.left.wasPressedThisFrame) Turn(-1);
#endif
        }

        void Show(VisualElement layer)
        {
            button = new RoundButton("radio", "RADIO", () => Turn(1)).At(166, 330, 86).Key("N");
            layer.Add(button);
            panel = Hud.Box("radio-panel", layer).Wear(Skin.Panel);
            var p = panel.style;
            p.position = Position.Absolute;
            p.left = 222;
            p.top = 288;
            p.paddingLeft = p.paddingRight = 26;
            p.paddingTop = p.paddingBottom = 8;
            p.borderTopLeftRadius = p.borderTopRightRadius = p.borderBottomLeftRadius = p.borderBottomRightRadius = 24;
            panelTitle = Hud.Words("", "speech-name", panel);
            panelSong = Hud.Words("", "row-text", panel);
            speech = Hud.Box("speech", layer);
            var box = Hud.Box("speech-box", speech).Wear(Skin.Panel);
            Hud.Words(RadioBook.Host, "speech-name", box);
            words = Hud.Words("", "speech-text spoken", box);
            ShowPanel();
        }

        void ShowPanel()
        {
            if (panel == null || car == null) return;
            bool off = on >= stations.Length;
            panelTitle.text = off ? "RADIO OFF" : Now.number + "  " + Now.name;
            panelSong.text = off ? "Press for " + stations[0].name : Now.song >= 0 ? Now.songs[Now.song].name : "";
            panelUntil = now + 4;
        }

        void Draw()
        {
            if (button == null) return;
            Visible(button, car != null);
            Visible(panel, car != null && now < panelUntil);
            speech.EnableInClassList("show", Playing && talksUntil > 0 && game.Talks.Line == "");
        }

        static void Visible(VisualElement e, bool yes)
        {
            var want = yes ? DisplayStyle.Flex : DisplayStyle.None;
            if (e.style.display != want) e.style.display = want;
        }
    }
}
