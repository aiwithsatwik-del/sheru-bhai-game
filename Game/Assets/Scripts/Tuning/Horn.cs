using UnityEngine;

namespace SheruBhai.Tuning
{
    /// <summary>Plays the horn of a vehicle where it stands. Sounds are made by Tools/workshop/horns.py.</summary>
    public static class Horn
    {
        static readonly AudioClip[] clips = new AudioClip[TuneSet.Horns.Length];

        static AudioClip Clip(int horn)
        {
            if (horn == 2 && Game.Instance.roarClip != null) return Game.Instance.roarClip;
            if (clips[horn] == null) clips[horn] = Resources.Load<AudioClip>("Horns/horn_" + horn);
            return clips[horn];
        }

        public static void Blow(Vehicle v)
        {
            if (v == null) return;
            Blow(v.gameObject, v.TryGetComponent<CustomLook>(out var look) ? look.Look.horn : 0);
        }

        public static void Blow(GameObject from, int horn)
        {
            var clip = Clip(Mathf.Clamp(horn, 0, clips.Length - 1));
            if (clip == null) return;
            var place = from.transform.Find("Horn");
            if (place == null)
            {
                place = new GameObject("Horn").transform;
                place.SetParent(from.transform, false);
                place.localPosition = Vector3.up * .6f;
                var made = place.gameObject.AddComponent<AudioSource>();
                made.playOnAwake = false;
                made.spatialBlend = .7f;
                made.minDistance = 8;
                made.maxDistance = 120;
            }
            var sound = place.GetComponent<AudioSource>();
            if (sound.isPlaying && sound.clip == clip && sound.time < .12f) return;       // a trembling finger is one press
            sound.clip = clip;
            sound.Play();
        }
    }
}
