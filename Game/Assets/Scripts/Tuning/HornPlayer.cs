using System.Collections;
using UnityEngine;

namespace SheruBhai.Tuning
{
    /// <summary>One reusable horn per vehicle. Only active while a note or a response is playing.</summary>
    public sealed class HornPlayer : MonoBehaviour
    {
        AudioSource attack, loop, tail;
        AudioLowPassFilter low;
        AudioEchoFilter echo;
        double start, stop, fade, finish;
        float nextCheck;
        static float nextReaction;
        const float Fade = .045f;

        void Awake()
        {
            var sound = new GameObject("Horn");
            sound.transform.SetParent(transform, false);
            sound.transform.localPosition = Vector3.up * .8f;
            AudioSource Channel()
            {
                var s = sound.AddComponent<AudioSource>();
                s.playOnAwake = false;
                s.spatialBlend = 1;
                s.dopplerLevel = 0;
                s.rolloffMode = AudioRolloffMode.Logarithmic;
                s.minDistance = 8;
                s.maxDistance = 125;
                return s;
            }
            attack = Channel();
            loop = Channel();
            loop.loop = true;
            tail = Channel();
            low = sound.AddComponent<AudioLowPassFilter>();
            echo = sound.AddComponent<AudioEchoFilter>();
            echo.delay = 125;
            echo.decayRatio = .27f;
            echo.wetMix = .28f;
            low.enabled = echo.enabled = false;
        }

        internal void Begin(AudioClip head, AudioClip steady, AudioClip release, float pitch, bool held, bool react)
        {
            enabled = true;
            attack.Stop();
            loop.Stop();
            tail.Stop();
            attack.clip = head;
            loop.clip = steady;
            tail.clip = release;
            attack.pitch = loop.pitch = tail.pitch = pitch;
            attack.volume = loop.volume = 1;
            start = AudioSettings.dspTime + .025;
            stop = held ? double.PositiveInfinity : start + head.length / pitch + .24;
            fade = finish = double.PositiveInfinity;
            EnvironmentSound();
            attack.PlayScheduled(start);
            loop.PlayScheduled(start + (double)head.samples / head.frequency / pitch);
            if (react && Time.time >= nextReaction)
            {
                nextReaction = Time.time + 3;
                NotifyRoad();
            }
        }

        internal void Release() => stop = System.Math.Min(stop, System.Math.Max(start + .105, AudioSettings.dspTime));

        void Update()
        {
            double now = AudioSettings.dspTime;
            if (Time.unscaledTime >= nextCheck) EnvironmentSound();
            if (now < stop) return;
            if (double.IsInfinity(fade))
            {
                fade = now;
                // A tap should not play the end of a whole fanfare.
                bool tap = now - start < .23;
                if (!tap) tail.Play();
                finish = now + (tap ? Fade : tail.clip.length / tail.pitch) + (echo.enabled ? .55 : .04);
            }
            attack.volume = loop.volume = Mathf.Clamp01(1 - (float)(now - fade) / Fade);
            if (now >= fade + Fade && loop.isPlaying) loop.Stop();
            if (now >= finish) enabled = false;
        }

        void EnvironmentSound()
        {
            nextCheck = Time.unscaledTime + .15f;
            var game = Game.Instance;
            var car = game != null && game.player != null ? game.player.Vehicle as Car : null;
            bool cabin = car && car.DoorOpen < .1f && game.follow != null &&
                car.transform.InverseTransformPoint(game.follow.transform.position).sqrMagnitude < 2.6f;
            low.cutoffFrequency = 1750;
            low.enabled = cabin;
            echo.enabled = Physics.Raycast(attack.transform.position, Vector3.up, 12, ~(1 << 2), QueryTriggerInteraction.Ignore);
        }

        void OnDisable()
        {
            if (!attack) return;
            attack.Stop();
            loop.Stop();
            tail.Stop();
            low.enabled = echo.enabled = false;
        }

        void NotifyRoad()
        {
            foreach (var t in Talker.All)
            {
                if (t == null || t.clips == null || (t.transform.position - transform.position).sqrMagnitude > 64 ||
                    Game.Instance?.Talks?.With == t || t.face != null && t.face.Talking) continue;
                if (t.clips.Playing == "idle" || t.clips.Playing == "breathing")
                    t.clips.StartCoroutine(Startle(t.clips));
            }
            foreach (var v in Vehicle.All)
            {
                if (!v || v.gameObject == gameObject || v.pilot == null ||
                    (v.transform.position - transform.position).sqrMagnitude > 400) continue;
                v.StartCoroutine(Reply(v));
                break;
            }
        }

        static IEnumerator Reply(Vehicle other)
        {
            yield return new WaitForSeconds(.45f);
            if (other && other.pilot != null) Horn.Blow(other);
        }

        static IEnumerator Startle(ClipPlayer person)
        {
            string idle = person.Playing;
            if (!person.Play(.065f, "jump_start")) yield break;
            yield return new WaitForSeconds(.21f);
            if (!person || person.Playing != "jump_start") yield break;
            person.Play(.08f, "jump_land");
            yield return new WaitForSeconds(.32f);
            if (person && (person.Playing == "jump_land" || person.Playing == "jump_start")) person.Play(.2f, idle);
        }
    }
}
