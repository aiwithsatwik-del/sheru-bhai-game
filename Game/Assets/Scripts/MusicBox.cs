using UnityEngine;

namespace SheruBhai
{
    /// <summary>The music on Sheru's phone. It keeps playing while he walks and drives.</summary>
    public class MusicBox : MonoBehaviour
    {
        public static readonly (string file, string name, string mood)[] Songs =
        {
            ("king_of_the_coast", "King of the Coast", "Walking with style"),
            ("beach_road", "Beach Road", "For long rides"),
            ("laddu_dance", "Laddu Dance", "Party beat")
        };

        AudioSource source;

        public int Playing { get; private set; } = -1;
        public float Volume { get; private set; }
        /// <summary>Silent for a while, for example in a film with its own music.</summary>
        public bool Hush { set => source.mute = value; }

        /// <summary>The car radio plays instead. The song goes on without sound.</summary>
        public bool Hushed { set => source.mute = value; }

        void Awake()
        {
            source = gameObject.AddComponent<AudioSource>();
            source.loop = true;
            source.playOnAwake = false;
            source.spatialBlend = 0;
            Volume = PlayerPrefs.GetFloat("music_volume", .5f);
            source.volume = Volume;
            int last = PlayerPrefs.GetInt("song", -1);
            if (last >= 0) Play(last);
        }

        public void Play(int song)
        {
            var clip = song >= 0 && song < Songs.Length ? Resources.Load<AudioClip>("Music/" + Songs[song].file) : null;
            Playing = clip != null ? song : -1;
            PlayerPrefs.SetInt("song", Playing);
            if (clip == null) source.Stop();
            else
            {
                source.clip = clip;
                source.Play();
            }
        }

        public void SetVolume(float volume)
        {
            Volume = Mathf.Clamp01(volume);
            source.volume = Volume;
            PlayerPrefs.SetFloat("music_volume", Volume);
        }
    }
}
