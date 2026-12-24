using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Tells Finish.shader two things: skip the wear picture on low graphics, and how wet the ground is. Rain wets it
    /// within seconds and it dries slowly. Starts by itself, so nothing has to be put into the scene.
    /// </summary>
    public class Surfaces : MonoBehaviour
    {
        static readonly int Plain = Shader.PropertyToID("_PlainSurfaces"), Rain = Shader.PropertyToID("_Rain");
        World world;
        float wet;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Begin()
        {
            var o = new GameObject("Surfaces");
            DontDestroyOnLoad(o);
            o.AddComponent<Surfaces>();
        }

        void Update()
        {
            if (world == null) world = Game.Instance != null ? Game.Instance.world : null;
            bool rain = world != null && world.Raining;
            wet = Mathf.MoveTowards(wet, rain ? 1 : 0, Time.deltaTime / (rain ? 6 : 40));
            Shader.SetGlobalFloat(Rain, wet);
            Shader.SetGlobalFloat(Plain, QualitySettings.GetQualityLevel() == 0 ? 1 : 0);
        }
    }
}
