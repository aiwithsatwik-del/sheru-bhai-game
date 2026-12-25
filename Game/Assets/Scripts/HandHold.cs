using System.Collections.Generic;
using UnityEngine;

namespace SheruBhai
{
    /// <summary>
    /// Puts things in his right hand: the phone while it is open, the keys next to a car or bike, and a case to carry.
    /// Only the right arm, its fingers and, for the phone, the head are posed. The clip moves the rest, so he can walk with it.
    /// The places were found with Tools/hand_hold.py, which shows them in Blender.
    /// </summary>
    [DefaultExecutionOrder(-50)]
    public class HandHold : BodyFit
    {
        public enum Item { None, Phone, Keys, Case }

        /// <summary>Glossy material that takes its colours from the mesh.</summary>
        public Material material;

        class Grip
        {
            public Vector3 wrist, elbow, fingers, index;        // in his own space: x right, y up, z forward
            public Vector3 curl;                                // how far each of the three finger joints bends
            public Transform thing;
        }

        static readonly HumanBodyBones[] FingerNames =
        {
            HumanBodyBones.RightIndexProximal, HumanBodyBones.RightIndexIntermediate, HumanBodyBones.RightIndexDistal,
            HumanBodyBones.RightMiddleProximal, HumanBodyBones.RightMiddleIntermediate, HumanBodyBones.RightMiddleDistal,
            HumanBodyBones.RightRingProximal, HumanBodyBones.RightRingIntermediate, HumanBodyBones.RightRingDistal,
            HumanBodyBones.RightLittleProximal, HumanBodyBones.RightLittleIntermediate, HumanBodyBones.RightLittleDistal
        };
        const int Index = 0, Middle = 3, Little = 9;

        readonly Transform[] fingers = new Transform[12];
        readonly Quaternion[] fingerRest = new Quaternion[12];          // compared with the hand
        readonly Quaternion[] fingerBefore = new Quaternion[12];
        readonly Dictionary<Item, Grip> grips = new Dictionary<Item, Grip>();
        Vector3 chestRest;
        Item item, wanted;
        float amount;
        bool fingersChanged, usable;
        ClipPlayer clips;

        protected override void Awake()
        {
            base.Awake();
            if (!Ready || bones[UpperChest] == null) return;
            var animator = GetComponent<Animator>();
            clips = GetComponent<ClipPlayer>();
            leftKnuckle = animator.GetBoneTransform(HumanBodyBones.LeftMiddleProximal);
            var hand = Quaternion.Inverse(bones[Right + Hand].rotation);
            for (int i = 0; i < fingers.Length; i++)
            {
                fingers[i] = animator.GetBoneTransform(FingerNames[i]);
                if (fingers[i] == null) return;
                fingerRest[i] = hand * fingers[i].rotation;
            }
            chestRest = transform.InverseTransformPoint(bones[UpperChest].position);
            usable = true;
        }

        void Start()
        {
            if (!usable) return;
            Color dark = new Color(.02f, .02f, .025f), gold = new Color(.83f, .6f, .2f), leather = new Color(.13f, .06f, .03f);
            grips[Item.Phone] = new Grip
            {
                wrist = new Vector3(.15f, 1.27f, .36f), elbow = new Vector3(.55f, -.8f, -.25f),
                fingers = new Vector3(-.75f, .25f, .45f), index = new Vector3(.2f, .85f, .38f), curl = new Vector3(12, 52, 38),
                thing = new Boxes()
                    .Add(Vector3.zero, new Vector3(.085f, .18f, .011f), dark)
                    .Add(new Vector3(0, 0, .0055f), new Vector3(.077f, .168f, .0014f), new Color(.45f, .75f, 1))
                    .Add(new Vector3(.021f, .066f, -.006f), new Vector3(.032f, .034f, .003f), gold)
                    .Make("Phone in hand", material, gameObject.layer)
            };
            grips[Item.Keys] = new Grip
            {
                wrist = new Vector3(.3f, 1.12f, .27f), elbow = new Vector3(.5f, -.6f, -.6f),
                fingers = new Vector3(-.12f, .25f, 1), index = new Vector3(-.35f, 1, -.2f), curl = new Vector3(55, 70, 40),
                thing = new Boxes()
                    .Add(Vector3.zero, new Vector3(.034f, .062f, .014f), dark)
                    .Add(new Vector3(0, .008f, 0), new Vector3(.02f, .02f, .016f), gold)
                    .Add(new Vector3(0, .055f, 0), new Vector3(.009f, .05f, .003f), new Color(.75f, .76f, .78f))
                    .Make("Keys in hand", material, gameObject.layer)
            };
            grips[Item.Case] = new Grip
            {
                wrist = new Vector3(.36f, .9f, .03f), elbow = new Vector3(.4f, 0, -1),
                fingers = new Vector3(.03f, -1, .06f), index = new Vector3(-.1f, .06f, 1), curl = new Vector3(68, 88, 50),
                thing = new Boxes()
                    .Add(new Vector3(0, -.2f, 0), new Vector3(.11f, .31f, .44f), leather)
                    .Add(new Vector3(0, -.13f, 0), new Vector3(.114f, .008f, .444f), gold)
                    .Add(new Vector3(0, -.09f, .16f), new Vector3(.116f, .05f, .035f), gold)
                    .Add(new Vector3(0, -.09f, -.16f), new Vector3(.116f, .05f, .035f), gold)
                    .Add(Vector3.zero, new Vector3(.02f, .018f, .13f), leather)
                    .Add(new Vector3(0, -.024f, .06f), new Vector3(.02f, .05f, .014f), gold)
                    .Add(new Vector3(0, -.024f, -.06f), new Vector3(.02f, .05f, .014f), gold)
                    .Make("Case in hand", material, gameObject.layer)
            };
        }

        // Reaching for a door: 0 is the left hand, 1 the right one
        readonly Vector3[] reachAt = new Vector3[2], reachWay = new Vector3[2];
        readonly bool[] reachGrip = new bool[2], reachAsked = new bool[2], wantsReach = new bool[2];
        readonly float[] reach = new float[2];

        /// <summary>
        /// Puts a hand on a place in the world, such as a door. Call it in every Update for as long as the hand should stay there.
        /// The way points from him into the door. With a grip he closes his hand around a handle, otherwise he pushes with a flat hand.
        /// </summary>
        public void Reach(bool rightHand, Vector3 place, Vector3 way, bool grip)
        {
            int h = rightHand ? 1 : 0;
            reachAt[h] = place;
            reachWay[h] = way.normalized;
            reachGrip[h] = grip;
            reachAsked[h] = true;
        }

        // The handle of a low car is far below his hands, so he bends his knees and his back until he gets there
        const float Knees = .42f, Back = 60, Straight = .94f;
        float bow;
        Vector3 leftShift, rightShift;
        bool shifted;

        /// <summary>Moves his feet away from where the clip has them, for a small step to the side or back. Call it in every Update.</summary>
        public void Step(Vector3 left, Vector3 right)
        {
            leftShift = left;
            rightShift = right;
            shifted = true;
        }

        Vector3 Wrist(int h) => reachAt[h] - reachWay[h] * (reachGrip[h] ? .1f : .05f) - (reachGrip[h] ? Vector3.zero : Vector3.up * .08f);

        /// <summary>How deep he has to bend down, from 0 to 1, before a hand gets to its place with a bent arm.</summary>
        float Depth()
        {
            float deep = 0, waist = transform.position.y + .98f * transform.lossyScale.y;       // only for low places, not for the doors of a house
            for (int i = 0; i < 10; i++)
            {
                bool far = false;
                for (int h = 0; h < 2; h++) far |= reach[h] > 0 && wantsReach[h] && Wrist(h).y < waist && Reach(h == 0 ? Left : Right, Wrist(h)) > Straight;
                if (!far) break;
                BendDown(.1f);
                deep += .1f;
            }
            return deep;
        }

        void BendDown(float part)
        {
            float size = transform.lossyScale.y;
            bones[Hips].position -= (Vector3.up * Knees + transform.forward * .12f) * (part * size);
            var side = transform.right;
            bones[Spine].rotation = Quaternion.AngleAxis(Back * .45f * part, side) * bones[Spine].rotation;
            bones[Chest].rotation = Quaternion.AngleAxis(Back * .35f * part, side) * bones[Chest].rotation;
            bones[UpperChest].rotation = Quaternion.AngleAxis(Back * .2f * part, side) * bones[UpperChest].rotation;
            bones[Head].rotation = Quaternion.AngleAxis(-Back * .45f * part, side) * bones[Head].rotation;      // his eyes stay up
        }

        /// <summary>Bends him down to his hands' places. His feet stay on the ground where they were.</summary>
        void Bow(float dt)
        {
            if (bones[Chest] == null) return;
            float need = Depth();
            if (need > 0)
            {
                PutBack();
                Remember();
            }
            bow = Mathf.Lerp(bow, need, 1 - Mathf.Exp(-14 * dt));
            if (bow < .01f && !shifted)
            {
                bones[Spine].rotation = Quaternion.AngleAxis(12 * Mathf.SmoothStep(0, 1, Mathf.Max(reach[0], reach[1])), transform.right) * bones[Spine].rotation;
                return;
            }
            Vector3 left = bones[Left + Foot].position, right = bones[Right + Foot].position;
            Quaternion leftTurn = bones[Left + Foot].rotation, rightTurn = bones[Right + Foot].rotation;
            BendDown(bow);
            if (shifted)
            {
                left += leftShift;
                right += rightShift;
            }
            Bend(Left + UpperLeg, Left + LowerLeg, Left + Foot, left, transform.forward);
            Bend(Right + UpperLeg, Right + LowerLeg, Right + Foot, right, transform.forward);
            bones[Left + Foot].rotation = leftTurn;
            bones[Right + Foot].rotation = rightTurn;
        }

        void ReachOut(int h)
        {
            int s = h == 0 ? Left : Right;
            float x = h == 0 ? -1 : 1;
            var before = new[] { bones[s + UpperArm].localRotation, bones[s + LowerArm].localRotation, bones[s + Hand].localRotation };
            var way = reachWay[h];
            var inward = Vector3.Cross(way, Vector3.up) * x;
            // The wrist stays behind the palm when he grips, and below it when he pushes
            Bend(s + UpperArm, s + LowerArm, s + Hand, Wrist(h), transform.rotation * new Vector3(x * .5f, -.8f, -.3f));
            if (reachGrip[h]) TurnHand(s, way * .85f + inward * .4f, Vector3.up);
            else TurnHand(s, Vector3.up * .95f + way * .3f, inward);
            float w = Mathf.SmoothStep(0, 1, reach[h]);
            for (int i = 0; i < 3; i++) bones[s + UpperArm + i].localRotation = Quaternion.Slerp(before[i], bones[s + UpperArm + i].localRotation, w);
        }

        /// <summary>Takes this in his hand, or puts it away with None. Call it as often as you like.</summary>
        public void Hold(Item what) => wanted = what;

        /// <summary>Puts it away at once, for when he gets on a bike or into a car.</summary>
        public void Drop()
        {
            PutBack();
            wanted = Item.None;
            reach[0] = reach[1] = bow = 0;
            shifted = false;
            reachAsked[0] = reachAsked[1] = false;
            Swap();
        }

        protected override void OnDisable()
        {
            base.OnDisable();
            Swap();
        }

        void OnDestroy()
        {
            foreach (var g in grips.Values)
            {
                if (g.thing == null) continue;
                Destroy(g.thing.GetComponent<MeshFilter>().sharedMesh);
                Destroy(g.thing.gameObject);
            }
        }

        void Swap()
        {
            if (grips.TryGetValue(item, out var old) && old.thing != null) old.thing.gameObject.SetActive(false);
            item = wanted;
            amount = 0;
        }

        protected override void PutBack()
        {
            base.PutBack();
            if (!fingersChanged) return;
            fingersChanged = false;
            for (int i = 0; i < fingers.Length; i++) fingers[i].localRotation = fingerBefore[i];
        }

        void LateUpdate()
        {
            if (!usable) return;
            // The phone stops the game's clock, so this uses the real one
            float dt = Mathf.Min(Time.unscaledDeltaTime, .05f);
            amount = Mathf.MoveTowards(amount, item == wanted ? 1 : 0, dt / .28f);
            if (item != wanted && amount <= 0) Swap();
            for (int h = 0; h < 2; h++)
            {
                // A place he cannot get to with a straight arm is let go
                bool can = reachAsked[h] && Reach(h == 0 ? Left : Right, reachAt[h]) < (reachGrip[h] ? 2 : 1.7f);
                reach[h] = Mathf.MoveTowards(reach[h], can ? 1 : 0, dt / .2f);
                wantsReach[h] = can;
                reachAsked[h] = false;
            }
            bool holds = item != Item.None && amount > 0;
            if (!holds && reach[0] <= 0 && reach[1] <= 0 && bow < .01f && !shifted) return;

            Remember();
            if (!holds)
            {
                Bow(dt);
                shifted = false;
                for (int h = 0; h < 2; h++) if (reach[h] > 0) ReachOut(h);
                return;
            }
            shifted = false;
            var g = grips[item];
            for (int i = 0; i < fingers.Length; i++) fingerBefore[i] = fingers[i].localRotation;
            fingersChanged = true;
            Pose(g);
            // In the phone clips both hands already hold it
            float inClip = item == Item.Phone && clips != null ? Mathf.SmoothStep(0, 1, clips.PhoneWeight) : 0;
            float w = Mathf.SmoothStep(0, 1, amount) * (1 - inClip);
            Mix(w);
            for (int i = 0; i < fingers.Length; i++) fingers[i].localRotation = Quaternion.Slerp(fingerBefore[i], fingers[i].localRotation, w);
            for (int h = 0; h < 2; h++) if (reach[h] > 0) ReachOut(h);
            Place(g);
            if (inClip > 0) BetweenHands(g, inClip);
            if (g.thing.gameObject.activeSelf != amount > .45f) g.thing.gameObject.SetActive(amount > .45f);
        }

        void Pose(Grip g)
        {
            var space = transform.rotation;
            if (item == Item.Phone)
            {
                Turn(Neck, space, 8, 5, 0);
                Turn(Head, space, 20, 8, 0);
            }
            // The hand moves along with the chest, so it stays in place on his body when he walks
            var chest = transform.InverseTransformPoint(bones[UpperChest].position) - chestRest;
            Bend(Right + UpperArm, Right + LowerArm, Right + Hand, transform.TransformPoint(g.wrist + chest), space * g.elbow);
            TurnHand(Right, space * g.fingers, space * g.index);

            Directions(out var along, out _, out var palm);
            var axis = Vector3.Cross(along, palm);
            var hand = bones[Right + Hand].rotation;
            for (int finger = 0; finger < 4; finger++)
            {
                float bend = 0;
                for (int joint = 0; joint < 3; joint++)
                {
                    bend += g.curl[joint];
                    fingers[finger * 3 + joint].rotation = Quaternion.AngleAxis(bend, axis) * hand * fingerRest[finger * 3 + joint];
                }
            }
        }

        /// <summary>Where the fingers point, the side of the index finger, and the way the palm looks.</summary>
        void Directions(out Vector3 along, out Vector3 index, out Vector3 palm)
        {
            along = (fingers[Middle].position - bones[Right + Hand].position).normalized;
            index = Vector3.ProjectOnPlane(fingers[Index].position - fingers[Little].position, along).normalized;
            palm = Vector3.Cross(along, index);
        }

        void Place(Grip g)
        {
            Directions(out var along, out var index, out var palm);
            float size = transform.lossyScale.y;
            Vector3 at, up;
            var face = palm;
            if (item == Item.Phone)
            {
                up = (index * .97f + along * .2f).normalized;
                at = along * .085f + palm * .036f + up * .035f;
            }
            else if (item == Item.Keys)
            {
                up = (along * .75f + index * .65f).normalized;
                at = along * .105f + palm * .045f + index * .045f;
            }
            else
            {
                up = Vector3.up;                        // it hangs
                face = transform.forward;
                at = along * .1f + palm * .035f;
            }
            face = Vector3.ProjectOnPlane(face, up);
            g.thing.SetPositionAndRotation(bones[Right + Hand].position + at * size, Quaternion.LookRotation(face, up));
            g.thing.localScale = Vector3.one * size;
        }

        Transform leftKnuckle;

        /// <summary>The phone clips hold it with both hands. The same rule as in Tools/retarget_walk.py: a little ahead of the wrists.</summary>
        void BetweenHands(Grip g, float w)
        {
            if (leftKnuckle == null) return;
            Vector3 l = bones[Left + Hand].position, r = bones[Right + Hand].position;
            var across = (r - l).normalized;
            var up = Vector3.ProjectOnPlane((leftKnuckle.position - l).normalized + (fingers[Middle].position - r).normalized, across).normalized;
            var face = Vector3.Cross(across, up);
            if (face.y < 0) face = -face;
            float size = transform.lossyScale.y;
            var at = (l + r) / 2 + (up * PhoneAhead + face * PhoneAbove) * size;
            g.thing.SetPositionAndRotation(Vector3.Lerp(g.thing.position, at, w), Quaternion.Slerp(g.thing.rotation, Quaternion.LookRotation(face, up), w));
        }

        const float PhoneAhead = .098f, PhoneAbove = .02f;

        /// <summary>The phone itself, for a driver who holds it in his left hand.</summary>
        public Transform PhoneThing => grips.TryGetValue(Item.Phone, out var g) ? g.thing : null;

        /// <summary>Makes one small mesh out of coloured boxes.</summary>
        class Boxes
        {
            readonly List<Vector3> points = new List<Vector3>(), normals = new List<Vector3>();
            readonly List<Color> colours = new List<Color>();
            readonly List<int> triangles = new List<int>();

            public Boxes Add(Vector3 middle, Vector3 size, Color colour)
            {
                foreach (var facing in new[] { Vector3.right, Vector3.left, Vector3.up, Vector3.down, Vector3.forward, Vector3.back })
                {
                    var side = Mathf.Abs(facing.y) > .5f ? Vector3.right : Vector3.up;
                    var other = Vector3.Cross(facing, side);
                    int first = points.Count;
                    for (int i = 0; i < 4; i++)
                    {
                        var corner = facing + side * (i == 0 || i == 3 ? -1 : 1) + other * (i < 2 ? -1 : 1);
                        points.Add(middle + Vector3.Scale(corner, size) / 2);
                        normals.Add(facing);
                        colours.Add(colour);
                    }
                    triangles.AddRange(new[] { first, first + 1, first + 2, first, first + 2, first + 3 });
                }
                return this;
            }

            public Transform Make(string name, Material material, int layer)
            {
                var mesh = new Mesh { name = name };
                mesh.SetVertices(points);
                mesh.SetNormals(normals);
                mesh.SetColors(colours);
                mesh.SetTriangles(triangles, 0);
                mesh.RecalculateBounds();
                var o = new GameObject(name) { layer = layer };
                o.AddComponent<MeshFilter>().sharedMesh = mesh;
                o.AddComponent<MeshRenderer>().sharedMaterial = material;
                o.SetActive(false);
                return o.transform;
            }
        }
    }
}
