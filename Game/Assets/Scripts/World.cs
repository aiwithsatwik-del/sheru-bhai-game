using UnityEngine;

namespace SheruBhai
{
    /// <summary>Time of day, rain and fireworks. Everything here is cheap: one sun, fog, and small particle counts.</summary>
    public class World : MonoBehaviour
    {
        public const float SeaLevel = -.6f;
        const float Fill = .56f;           // light in the shade: lower gives more shape to faces and clothes

        public enum Mood { Day, Sunset, Night }

        public Light sun;
        public Material sky;
        public ParticleSystem rain;
        public Material sparkMaterial;
        public Light[] lamps;

        struct Look
        {
            public Color sun, skyTop, horizon, ground, fog;
            public float power;
            public Vector3 angle;
        }

        static readonly Look Day = new Look
        {
            sun = new Color(1, .95f, .84f), power = 2, angle = new Vector3(40, 126, 0),
            skyTop = new Color(.55f, .72f, .95f), horizon = new Color(.75f, .8f, .82f), ground = new Color(.42f, .4f, .34f), fog = new Color(.72f, .84f, .93f)
        };
        static readonly Look Sunset = new Look
        {
            sun = new Color(1, .56f, .26f), power = 1.15f, angle = new Vector3(9, 118, 0),
            skyTop = new Color(.5f, .42f, .62f), horizon = new Color(.95f, .55f, .36f), ground = new Color(.32f, .24f, .22f), fog = new Color(.95f, .62f, .43f)
        };
        static readonly Look Night = new Look
        {
            sun = new Color(.5f, .62f, 1), power = .3f, angle = new Vector3(40, 200, 0),
            skyTop = new Color(.12f, .15f, .3f), horizon = new Color(.16f, .18f, .3f), ground = new Color(.08f, .08f, .12f), fog = new Color(.06f, .08f, .17f)
        };

        Look now = Day, goal = Day;
        float rainAmount, rainGoal, fireworksUntil, nextRocket;
        ParticleSystem sparks;
        Transform eye;

        public Mood CurrentMood { get; private set; }
        /// <summary>The camera is under water. FollowCamera sets it.</summary>
        public static bool UnderWater;

        /// <summary>How far one sees, as a part of the old small map: fog and camera follow it. The city sets it for each graphics level.</summary>
        public static float Sight = 1;

        /// <summary>In the open country of the island one sees farther. The city's own models keep to Sight, only fog and camera use this too.</summary>
        public static float More = 1;
        /// <summary>Only for pictures of the whole island from the air.</summary>
        public static bool FogOff;

        void OnDestroy() => Sight = More = 1;

        public bool Raining => rainGoal > 0;

        void Start()
        {
            eye = Camera.main.transform;
            Apply();
        }

        public void SetMood(Mood mood)
        {
            CurrentMood = mood;
            goal = mood == Mood.Day ? Day : mood == Mood.Sunset ? Sunset : Night;
            foreach (var l in lamps) if (l != null) l.enabled = mood == Mood.Night;
        }

        public void SetRain(bool on) => rainGoal = on ? 1 : 0;
        public void Fireworks(float seconds) => fireworksUntil = Time.time + seconds;

        void Update()
        {
            float t = 1 - Mathf.Exp(-2.2f * Time.unscaledDeltaTime);
            now.sun = Color.Lerp(now.sun, goal.sun, t);
            now.skyTop = Color.Lerp(now.skyTop, goal.skyTop, t);
            now.horizon = Color.Lerp(now.horizon, goal.horizon, t);
            now.ground = Color.Lerp(now.ground, goal.ground, t);
            now.fog = Color.Lerp(now.fog, goal.fog, t);
            now.power = Mathf.Lerp(now.power, goal.power, t);
            now.angle = Vector3.Lerp(now.angle, goal.angle, t);
            rainAmount = Mathf.MoveTowards(rainAmount, rainGoal, Time.unscaledDeltaTime * .5f);
            Apply();

            if (rain != null)
            {
                var emission = rain.emission;
                emission.rateOverTime = (Quality.Lite ? 105 : 420) * rainAmount;
                rain.transform.position = eye.position + eye.forward * 5 + Vector3.up * 9;
            }
            if (Time.time < fireworksUntil && Time.time > nextRocket)
            {
                nextRocket = Time.time + Random.Range(.25f, .7f);
                Burst();
            }
        }

        void Apply()
        {
            float wet = 1 - rainAmount * .45f;
            sun.color = now.sun;
            sun.intensity = now.power * wet;
            sun.transform.rotation = Quaternion.Euler(now.angle);
            RenderSettings.ambientSkyColor = now.skyTop * wet * Fill;
            RenderSettings.ambientEquatorColor = now.horizon * wet * .8f * Fill;
            RenderSettings.ambientGroundColor = now.ground * wet * Fill;
            // Baked light inside the mansion: the windows follow the sky, the lamps always burn
            Shader.SetGlobalColor("_RoomDay", Color.Lerp(now.skyTop, now.sun, .45f) * Mathf.Min(now.power, 1.3f) * wet);
            Shader.SetGlobalColor("_RoomLamp", new Color(1, .78f, .52f) * 1.1f);
            var fog = Color.Lerp(now.fog, new Color(.42f, .47f, .52f) * Mathf.Clamp01(now.power), rainAmount * .7f);
            RenderSettings.fogColor = fog;
            RenderSettings.fogStartDistance = Mathf.Lerp(120, 40, rainAmount) * Mathf.Sqrt(Sight * More);
            RenderSettings.fogEndDistance = Mathf.Lerp(430, 260, rainAmount) * Sight * More;
            if (FogOff) RenderSettings.fogStartDistance = (RenderSettings.fogEndDistance = 1e5f) - 1;
            if (UnderWater)
            {
                var deep = new Color(.05f, .34f, .42f) * Mathf.Lerp(.25f, 1, Mathf.Clamp01(now.power));
                RenderSettings.fogColor = deep;
                RenderSettings.fogStartDistance = -2;
                RenderSettings.fogEndDistance = 24;
            }
            if (sky != null)
            {
                sky.SetColor("_Top", now.skyTop * wet);
                sky.SetColor("_Horizon", fog);
                sky.SetColor("_SunColor", now.sun * now.power);
                sky.SetVector("_SunDirection", -sun.transform.forward);
                sky.SetFloat("_Stars", Mathf.Clamp01(.6f - now.power) * 2 * (1 - rainAmount));
                sky.SetFloat("_Clouds", Mathf.Lerp(.45f, 1, rainAmount));
            }
            // For the sea, the pools and the drops
            Shader.SetGlobalColor("_WaterSky", fog);
            Shader.SetGlobalColor("_WaterSun", now.sun * now.power * wet);
            Shader.SetGlobalVector("_WaterSunWay", -sun.transform.forward);
        }

        void Burst()
        {
            if (sparks == null) sparks = MakeSparks();
            var ahead = Vector3.ProjectOnPlane(eye.forward, Vector3.up).normalized;
            var centre = eye.position + ahead * Random.Range(45, 75) + Vector3.Cross(Vector3.up, ahead) * Random.Range(-28, 28) + Vector3.up * Random.Range(22, 38);
            var color = Color.HSVToRGB(Random.value < .4f ? .12f : Random.value, .75f, 1);
            for (int i = 0; i < (Quality.Lite ? 17 : 70); i++)
                sparks.Emit(new ParticleSystem.EmitParams
                {
                    position = centre,
                    velocity = Random.onUnitSphere * Random.Range(9, 13),
                    startColor = Color.Lerp(color, Color.white, Random.value * .3f),
                    startLifetime = Random.Range(1, 1.8f),
                    startSize = Random.Range(.35f, .7f)
                }, 1);
        }

        ParticleSystem MakeSparks()
        {
            var o = new GameObject("Fireworks");
            o.transform.SetParent(transform);
            var p = o.AddComponent<ParticleSystem>();
            p.Stop();
            var main = p.main;
            main.maxParticles = 600;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.gravityModifier = .35f;
            var emission = p.emission;
            emission.enabled = false;
            var limit = p.limitVelocityOverLifetime;
            limit.enabled = true;
            limit.limit = 3;
            limit.dampen = .08f;
            var size = p.sizeOverLifetime;
            size.enabled = true;
            size.size = new ParticleSystem.MinMaxCurve(1, AnimationCurve.Linear(0, 1, 1, 0));
            var r = o.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = sparkMaterial;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            p.Play();
            return p;
        }
    }
}
