using UnityEngine;

namespace SheruBhai
{
    /// <summary>Drops that fly, and rings that spread flat on the water. Two particle systems do all of it.</summary>
    public static class Splash
    {
        static ParticleSystem drops, rings;
        static AudioClip big, small, stroke;
        static float quietUntil;

        static bool Ready()
        {
            if (drops != null) return true;
            var w = Waters.Instance;
            if (w == null || w.drops == null || w.rings == null) return false;
            drops = Make("Water drops", w.drops, 260, 1.1f, false);
            rings = Make("Water rings", w.rings, 60, 0, true);
            big = Resources.Load<AudioClip>("Music/splash_big");
            small = Resources.Load<AudioClip>("Music/splash_small");
            stroke = Resources.Load<AudioClip>("Music/swim_stroke");
            return true;
        }

        static ParticleSystem Make(string name, Material material, int most, float gravity, bool flat)
        {
            var o = new GameObject(name);
            o.SetActive(false);
            var p = o.AddComponent<ParticleSystem>();
            var main = p.main;
            main.playOnAwake = false;
            main.loop = false;
            main.maxParticles = most;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.gravityModifier = gravity;
            var emission = p.emission;
            emission.enabled = false;
            var shape = p.shape;
            shape.enabled = false;
            var size = p.sizeOverLifetime;
            size.enabled = true;
            size.size = new ParticleSystem.MinMaxCurve(1, flat ? AnimationCurve.EaseInOut(0, .15f, 1, 1) : AnimationCurve.Linear(0, 1, 1, .5f));
            var color = p.colorOverLifetime;
            color.enabled = true;
            var fade = new Gradient();
            fade.SetKeys(new[] { new GradientColorKey(Color.white, 0), new GradientColorKey(Color.white, 1) },
                new[] { new GradientAlphaKey(flat ? .75f : 1, 0), new GradientAlphaKey(flat ? .3f : .9f, .6f), new GradientAlphaKey(0, 1) });
            color.color = fade;
            var r = o.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = material;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.renderMode = flat ? ParticleSystemRenderMode.HorizontalBillboard : ParticleSystemRenderMode.Stretch;
            if (!flat)
            {
                r.velocityScale = .035f;
                r.lengthScale = 1;
            }
            o.SetActive(true);
            return p;
        }

        static void Drop(Vector3 at, Vector3 speed, float size, float life) =>
            drops.Emit(new ParticleSystem.EmitParams { position = at, velocity = speed, startSize = size, startLifetime = life, startColor = new Color(1, 1, 1, Random.Range(.55f, .95f)) }, 1);

        /// <summary>A ring on the water. The place is on the surface.</summary>
        public static void Ring(Vector3 at, float size, float strength = 1)
        {
            if (!Ready()) return;
            rings.Emit(new ParticleSystem.EmitParams { position = at + Vector3.up * .025f, startSize = size, startLifetime = .9f + size * .25f, startColor = new Color(1, 1, 1, strength), rotation = Random.Range(0, 360f) }, 1);
        }

        /// <summary>He falls or dives in. Strength 1 is a jump from a wall.</summary>
        public static void In(Vector3 at, float strength, float size)
        {
            if (!Ready()) return;
            int n = Mathf.RoundToInt(Mathf.Lerp(16, 70, strength));
            for (int i = 0; i < n; i++)
            {
                // A crown: most drops go up in a circle around him, a few straight up in the middle
                var around = Quaternion.Euler(0, Random.Range(0, 360f), 0) * Vector3.forward;
                bool middle = i % 5 == 0;
                float up = Random.Range(1.8f, 3.4f + 3 * strength) * (middle ? 1.25f : 1);
                Drop(at + around * (middle ? .1f : .4f) * size, (around * (middle ? .4f : Random.Range(.8f, 2.4f)) + Vector3.up * up) * Mathf.Sqrt(size), Random.Range(.05f, .13f) * size, Random.Range(.5f, 1.1f));
            }
            for (int i = 0; i < 3; i++) Ring(at, (1.6f + i * 1.3f) * (.7f + strength * .6f) * size);
            Play(big, .35f + .65f * strength, 0);
        }

        /// <summary>A hand or a foot goes through the surface.</summary>
        public static void Touch(Vector3 at, Vector3 speed, float strength, bool sound)
        {
            if (!Ready()) return;
            int n = Mathf.RoundToInt(Mathf.Lerp(2, 9, strength));
            for (int i = 0; i < n; i++)
                Drop(at + Random.insideUnitSphere * .07f, speed * .25f + new Vector3(Random.Range(-.7f, .7f), Random.Range(.7f, 1.4f + 1.6f * strength), Random.Range(-.7f, .7f)), Random.Range(.03f, .075f), Random.Range(.25f, .55f));
            Ring(at, .5f + .7f * strength, .7f);
            if (sound) Play(stroke, .18f + .3f * strength, .12f);
        }

        /// <summary>Water runs out of his mane and jacket.</summary>
        public static void Drip(Vector3 at, float wild)
        {
            if (!Ready()) return;
            Drop(at + Random.insideUnitSphere * .16f, wild > 0 ? Random.onUnitSphere * Random.Range(1.5f, 4.5f) * wild + Vector3.up : Vector3.zero, Random.Range(.025f, .05f), wild > 0 ? .5f : .6f);
        }

        public static void Out() => Sound(small, .6f);

        static void Sound(AudioClip clip, float loud) { if (Ready()) Play(clip, loud, 0); }

        static void Play(AudioClip clip, float loud, float pause)
        {
            if (clip == null || Game.Instance.voice == null || pause > 0 && Time.time < quietUntil) return;
            quietUntil = Time.time + pause;
            Game.Instance.voice.PlayOneShot(clip, loud);
        }
    }
}
