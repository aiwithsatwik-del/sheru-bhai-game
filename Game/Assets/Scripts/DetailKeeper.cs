using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Keeps the game smooth. When frames get slow, models switch to their lighter versions sooner, and the
    /// detail comes back slowly when there is time to spare. The owner's limits are 600,000 triangles in a frame
    /// on strong phones and about 300,000 on budget phones.
    /// </summary>
    public class DetailKeeper : MonoBehaviour
    {
        const float Least = .45f;          // never less than this part of the normal detail

        /// <summary>Triangle limits for low, medium and high graphics.</summary>
        public static readonly int[] Limits = { 300000, 450000, 600000 };
        public static int Limit => Limits[Mathf.Clamp(QualitySettings.GetQualityLevel(), 0, 2)];

        float normal, share = 1, time;
        int frames, level = -1, slow, fast;

        void Update()
        {
            if (level != QualitySettings.GetQualityLevel())
            {
                level = QualitySettings.GetQualityLevel();
                normal = QualitySettings.lodBias;
                share = 1;
                time = frames = slow = fast = 0;
            }
            if (Time.timeSinceLevelLoad < 4) return;     // loading is always slow
            time += Time.unscaledDeltaTime;
            frames++;
            if (time < 1) return;
            float fps = frames / time, goal = Application.targetFrameRate;
            time = frames = 0;
            slow = fps < goal * .87f ? slow + 1 : 0;
            fast = fps > goal * .97f ? fast + 1 : 0;
            if (slow >= 2) Change(.85f);
            else if (fast >= 12) Change(1.08f);
        }

        void Change(float by)
        {
            slow = fast = 0;
            float next = Mathf.Clamp(share * by, Least, 1);
            if (Mathf.Approximately(next, share)) return;
            share = next;
            QualitySettings.lodBias = normal * share;
        }

        // The editor would keep the lowered value after playing
        void OnDestroy()
        {
            if (level >= 0) QualitySettings.lodBias = normal;
        }
    }
}
