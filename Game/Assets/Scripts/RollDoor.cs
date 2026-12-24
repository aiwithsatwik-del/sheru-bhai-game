using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// A garage door made of panels that slide up and then back under the roof. It opens by itself when Sheru comes near,
    /// on foot or in a vehicle, and shuts when he has gone. While it is shut the rooms behind it are not drawn.
    /// </summary>
    public class RollDoor : MonoBehaviour
    {
        const float Curve = .3f;                 // radius of the bend from the wall to the roof

        public Transform[] panels;               // from the floor up, children of this object
        public float panelHeight, height, width;
        public float near = 17, far = 23, seconds = 1.7f;

        Vector3[] rest;
        BoxCollider block;
        bool wanted;

        /// <summary>0 is shut, 1 is open.</summary>
        public float Open { get; private set; }

        void Awake()
        {
            rest = new Vector3[panels.Length];
            for (int i = 0; i < panels.Length; i++) rest[i] = panels[i].localPosition;
            block = GetComponent<BoxCollider>();
        }

        void Update()
        {
            float d = (Game.Instance.player.transform.position - transform.position).sqrMagnitude;
            if (d < near * near) wanted = true;
            else if (d > far * far && wanted) wanted = Blocked();       // never onto the roof of a car
            float to = wanted ? 1 : 0;
            if (Open == to) return;
            Open = Mathf.MoveTowards(Open, to, Time.deltaTime / seconds);
            block.enabled = Open < .8f;
            float up = Mathf.SmoothStep(0, 1, Open) * (height + panelHeight * .5f);
            for (int i = 0; i < panels.Length; i++)
            {
                float s = panelHeight * i + up;
                Vector3 a = Track(s), b = Track(s + panelHeight), start = Vector3.up * (panelHeight * (i + .5f));
                panels[i].localPosition = rest[i] + (a + b) / 2 - start;
                panels[i].localRotation = Quaternion.FromToRotation(Vector3.up, b - a);
            }
        }

        /// <summary>The place on the rail after s metres: up the wall, round the bend, then back under the roof.</summary>
        Vector3 Track(float s)
        {
            if (s <= height) return Vector3.up * s;
            float bend = (s - height) / Curve;
            if (bend < Mathf.PI / 2) return new Vector3(0, height + Mathf.Sin(bend) * Curve, -(1 - Mathf.Cos(bend)) * Curve);
            return new Vector3(0, height + Curve, -Curve - (s - height - Curve * Mathf.PI / 2));
        }

        bool Blocked()
        {
            foreach (var c in Physics.OverlapBox(transform.position + Vector3.up * height / 2, new Vector3(width / 2, height / 2 - .3f, .5f), transform.rotation))
                if (c.attachedRigidbody != null) return true;
            return false;
        }
    }
}
