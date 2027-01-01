using UnityEngine;

namespace SheruBhai
{
    // A distance shell has painted doors and no rooms. Use the interactive
    // model at the entrance even on devices that skip LOD0 for scenery.
    [DefaultExecutionOrder(850)]
    public sealed class PlaceProximity : MonoBehaviour
    {
        public LODGroup group;
        public Transform frame;
        public Bounds bounds;
        Camera eye;
        bool close, hangar;
        SlideDoor[] rails;

        void Awake()
        {
            // Both hangars were exported with their six panels stacked by the
            // jambs. The distance meshes contain an open bay. Keep the actual
            // moving leaves visible at every level and use the complete inner
            // vault whenever the doors are open or the camera is approaching.
            hangar = name == "airport_private_hangar" || name == "base_rescue";
            if (!hangar || !group) return;
            rails = GetComponentsInChildren<SlideDoor>(true);
            var lods = group.GetLODs();
            for (int i = 1; i < lods.Length; i++)
            {
                var renderers = new System.Collections.Generic.List<Renderer>(lods[i].renderers);
                foreach (var rail in rails)
                {
                    var leaf = rail.GetComponent<Renderer>();
                    if (leaf && !renderers.Contains(leaf)) renderers.Add(leaf);
                }
                lods[i].renderers = renderers.ToArray();
            }
            group.SetLODs(lods);
        }

        void LateUpdate()
        {
            if (!frame || !group) return;
            if (!eye) eye = Camera.main;
            if (!eye) return;
            var p = eye.transform.position;
            var nearest = frame.TransformPoint(bounds.ClosestPoint(frame.InverseTransformPoint(p)));
            float reach = (hangar ? 160 : 30) + (close ? 6 : 0);
            if (hangar)
                foreach (var rail in rails)
                    if (rail && rail.Open > 0) { reach = 450; break; }
            bool want = (nearest - p).sqrMagnitude < reach * reach;
            if (want == close) return;
            close = want;
            group.ForceLOD(close ? 0 : -1);
        }

        void OnDisable()
        {
            if (close && group) group.ForceLOD(-1);
            close = false;
        }
    }
}
