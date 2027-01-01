using System.Text;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    /// <summary>
    /// Test panel: FPS, triangles in the frame and draw calls. The limits for each graphics level are in DetailKeeper.
    /// Triangle counts need a development build.
    /// </summary>
    public class StatsPanel
    {
        readonly Label label;
        readonly StringBuilder text = new StringBuilder(96);
        ProfilerRecorder triangles, draws, memory;
        float next, time, slowest;
        int frames;
        long mostTriangles;
        long loggedPeak;
        Vector3 peakCamera;

        public StatsPanel(VisualElement root)
        {
            label = new Label { pickingMode = PickingMode.Ignore };
            label.AddToClassList("stats");
            root.Add(label);
            triangles = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
            draws = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
            memory = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "System Used Memory");
        }

        public bool Visible
        {
            get => label.style.display != DisplayStyle.None;
            set => label.style.display = value ? DisplayStyle.Flex : DisplayStyle.None;
        }

        public void Dispose()
        {
            triangles.Dispose();
            draws.Dispose();
            memory.Dispose();
        }

        public void Update()
        {
            float dt = Time.unscaledDeltaTime;
            frames++;
            time += dt;
            slowest = Mathf.Max(slowest, dt);
            long count = triangles.Valid ? triangles.LastValue : 0;
            if (Time.timeSinceLevelLoad > 2 && count > mostTriangles)
            {
                mostTriangles = count;
                if (count > DetailKeeper.Limit && Camera.main)
                    peakCamera = Camera.main.transform.position;
            }
            if (Time.unscaledTime < next || !Visible) return;
            next = Time.unscaledTime + .5f;
            text.Clear();
            text.Append(Quality.Name(Quality.Index)).Append("   FPS ").Append(Mathf.RoundToInt(frames / Mathf.Max(time, .001f)));
            text.Append("   slowest ").Append(Mathf.RoundToInt(slowest * 1000)).Append(" ms\n");
            if (count > 0) text.Append("Triangles ").Append(count.ToString("N0")).Append("   most ").Append(mostTriangles.ToString("N0"));
            else text.Append("Triangles: use a development build");
            text.Append("\nDraw calls ").Append(draws.Valid ? draws.LastValue : 0);
            text.Append("   left out ").Append(ViewKeeper.Hidden);
            text.Append("   memory ").Append(memory.Valid ? memory.LastValue / (1024 * 1024) : 0).Append(" MB");
            label.text = text.ToString();
            if (mostTriangles > DetailKeeper.Limit && mostTriangles > loggedPeak)
            {
                loggedPeak = mostTriangles;
                Debug.Log($"SHERU: triangle peak {loggedPeak} near camera {peakCamera}, quality {Quality.Level}");
            }
            label.EnableInClassList("stats-warn", count > DetailKeeper.Limit * .85f && count <= DetailKeeper.Limit);
            label.EnableInClassList("stats-bad", count > DetailKeeper.Limit);
            frames = 0;
            time = slowest = 0;
        }
    }
}
