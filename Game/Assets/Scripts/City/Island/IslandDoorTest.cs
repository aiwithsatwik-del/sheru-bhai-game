using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>Exercise the real door button and physics in the island test player.</summary>
    public static class IslandDoorTest
    {
        sealed class Leaf
        {
            public SwingDoor door;
            public HingeJoint joint;
            public Vector3 anchor, from;
            public float start, opened, drift;

            public void Sample()
            {
                var point = joint.transform.TransformPoint(joint.anchor);
                drift = Mathf.Max(drift, Vector3.Distance(point, anchor));
            }
        }

        public static IEnumerator Run(LODGroup group, System.Action<string> say, System.Action<string> fault)
        {
            var panels = group.GetComponentsInChildren<SlideDoor>(true);
            foreach (var panel in panels) panel.testTarget = 0;
            if (panels.Length > 0)
            {
                try
                {
                    int panelsPassed = 0;
                    var moved = new bool[panels.Length];
                    // Bring the shop shutters and any doors opened on approach back to rest.
                    for (int i = 0; i < 3; i++)
                    {
                        int target = i == 1 ? 1 : 0;
                        foreach (var p in panels) p.testTarget = target;
                        float until = Time.realtimeSinceStartup + 7;
                        while (Time.realtimeSinceStartup < until && System.Array.Exists(panels, p => p.Open != target))
                            yield return null;
                        for (int k = 0; k < panels.Length; k++)
                        {
                            var p = panels[k];
                            var t = p.transform;
                            float offset = Vector3.Distance(t.localPosition, p.closed);
                            float angle = Quaternion.Angle(t.localRotation, p.rest);
                            float height = t.localScale.y / p.scale.y;
                            bool correct = p.Open == target && p.GetComponent<BoxCollider>().enabled &&
                                Mathf.Abs(offset - target * p.travel.magnitude) < .02f &&
                                Mathf.Abs(angle - target * p.swing.magnitude) < 1 &&
                                (p.lift <= 0 || Mathf.Abs(height - (target == 1 ? .035f : p.lift)) < .01f);
                            if (i == 1) moved[k] = correct && (angle > 20 || offset > .1f || (p.lift > 0 && height < .1f));
                            if (i == 2 && moved[k] && correct) panelsPassed++;
                            if (!correct || (i == 1 && !moved[k]))
                                fault($"{group.name}/{p.name}: panel phase {i}, travel {offset:F2} m, turn {angle:F1}, height {height:F3}");
                        }
                    }
                    say($"{group.name} panel cycle {panelsPassed}/{panels.Length}");
                }
                finally
                {
                    foreach (var p in panels) p.testTarget = -1;
                }
            }
            var leaves = new List<Leaf>();
            foreach (var joint in group.GetComponentsInChildren<HingeJoint>(true))
            {
                if (!joint.TryGetComponent<SwingDoor>(out var door) || !door.isActiveAndEnabled ||
                    !joint.TryGetComponent<BoxCollider>(out var box) || !box.enabled || joint.connectedBody)
                {
                    fault($"{group.name}/{joint.name}: inactive or incomplete door");
                    continue;
                }
                // Approach paired leaves from the same side, as a person walking out would.
                var t = door.transform;
                var direction = Mathf.Abs(Vector3.Dot(t.forward, group.transform.forward)) > .5f
                    ? group.transform.forward : group.transform.right;
                var leaf = new Leaf { door = door, joint = joint, anchor = joint.connectedAnchor,
                    from = t.position - direction, start = Mathf.Abs(door.Angle) };
                leaf.Sample();
                leaves.Add(leaf);
            }
            if (leaves.Count == 0) yield break;

            // Buildings() parks the player outside. Keep real scenery collisions enabled.
            // Test all leaves together so a double door can also catch on its other half.
            for (int phase = 0; phase < 2; phase++)
            {
                bool open = phase == 0;
                foreach (var leaf in leaves) leaf.door.Use(open, leaf.from);
                float deadline = Time.realtimeSinceStartup + 2;
                bool moving;
                do
                {
                    yield return null;
                    moving = false;
                    foreach (var leaf in leaves)
                    {
                        leaf.Sample();
                        moving |= leaf.door.Moving;
                    }
                } while (moving && Time.realtimeSinceStartup < deadline);
                if (open)
                    foreach (var leaf in leaves) leaf.opened = Mathf.Abs(leaf.door.Angle);
            }

            // Allow interpolation and the return spring to settle before measuring closure.
            yield return new WaitForSecondsRealtime(.15f);
            float leastOpen = 180, worstClose = 0, worstDrift = 0;
            int passed = 0;
            foreach (var leaf in leaves)
            {
                leaf.Sample();
                float closed = Mathf.Abs(leaf.door.Angle);
                leastOpen = Mathf.Min(leastOpen, leaf.opened);
                worstClose = Mathf.Max(worstClose, closed);
                worstDrift = Mathf.Max(worstDrift, leaf.drift);
                if (leaf.start <= 5 && leaf.opened >= 75 && leaf.opened <= 100 &&
                    closed <= 5 && !leaf.door.Moving && leaf.drift <= .03f) passed++;
                else fault($"{group.name}/{leaf.door.name}: start {leaf.start:F1}, open {leaf.opened:F1}, " +
                    $"closed {closed:F1} degrees, moving {leaf.door.Moving}, drift {leaf.drift * 1000:F1} mm");
            }
            say($"{group.name} door cycle {passed}/{leaves.Count}, min open {leastOpen:F1}, " +
                $"max closed {worstClose:F1} degrees, max anchor drift {worstDrift * 1000:F1} mm");
        }
    }
}
