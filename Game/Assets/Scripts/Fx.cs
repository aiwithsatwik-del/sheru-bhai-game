using UnityEngine;

namespace SheruBhai
{
    /// <summary>Stars for a hit, sparks for a crash, steam from a broken engine. One particle system does all of it.</summary>
    public static class Fx
    {
        static ParticleSystem dots;
        static int ordinal;

        static ParticleSystem Dots
        {
            get
            {
                if (dots != null) return dots;
                var o = new GameObject("Effects");
                o.SetActive(false);
                dots = o.AddComponent<ParticleSystem>();
                var main = dots.main;
                main.playOnAwake = false;
                main.loop = false;
                main.maxParticles = 160;
                main.simulationSpace = ParticleSystemSimulationSpace.World;
                main.gravityModifier = 0;
                var emission = dots.emission;
                emission.enabled = false;
                var shape = dots.shape;
                shape.enabled = false;
                var size = dots.sizeOverLifetime;
                size.enabled = true;
                size.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.Linear(0, 1, 1, .2f));
                o.GetComponent<ParticleSystemRenderer>().sharedMaterial = Game.Instance.world.sparkMaterial;
                o.SetActive(true);
                return dots;
            }
        }

        static void Emit(Vector3 at, Vector3 speed, Color color, float size, float life)
        {
            if (Quality.Lite && (++ordinal & 3) != 0) return;
            var p = new ParticleSystem.EmitParams { position = at, velocity = speed, startColor = color, startSize = size, startLifetime = life };
            Dots.Emit(p, 1);
        }

        public static void Hit(Vector3 at, bool heavy)
        {
            int n = heavy ? 14 : 7;
            for (int i = 0; i < n; i++) Emit(at, Random.onUnitSphere * (heavy ? 4.5f : 3), Color.Lerp(new Color(1, .85f, .3f), Color.white, Random.value), heavy ? .2f : .13f, .35f);
            Emit(at, Vector3.zero, new Color(1, .95f, .75f, .9f), heavy ? 1.1f : .7f, .12f);
        }

        public static void Crash(Vector3 at, float strength)
        {
            int n = Mathf.RoundToInt(Mathf.Lerp(6, 26, strength));
            for (int i = 0; i < n; i++) Emit(at, Random.onUnitSphere * Random.Range(2, 7f) + Vector3.up * 2, new Color(1, .7f, .3f), .08f, Random.Range(.25f, .6f));
        }

        public static void Steam(Vector3 at, float amount) => Emit(at + Random.insideUnitSphere * .15f, Vector3.up * 1.4f + Random.insideUnitSphere * .4f, new Color(.75f, .78f, .82f, .1f + .2f * amount), Random.Range(.5f, .95f), 1.1f);

        /// <summary>Stars that circle over the head of somebody dizzy. Call it every frame.</summary>
        public static void Dizzy(Vector3 head)
        {
            if (Time.frameCount % 4 != 0) return;
            float a = Time.time * 5;
            for (int i = 0; i < 3; i++) Emit(head + new Vector3(Mathf.Cos(a + i * 2.1f), .25f, Mathf.Sin(a + i * 2.1f)) * .35f, Vector3.zero, new Color(1, .85f, .25f), .14f, .16f);
        }
    }
}
