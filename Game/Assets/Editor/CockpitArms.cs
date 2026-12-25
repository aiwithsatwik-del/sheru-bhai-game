using System;
using System.Linq;
using UnityEngine;

namespace SheruBhai.EditorTools
{
    /// <summary>Build a small first-person skin from the driver's actual sleeves and hands.</summary>
    public sealed class CockpitArms : MapPart
    {
        public override void Build(Transform map) { }

        public override void Connect(Game game)
        {
            var model = game.player.model;
            var animator = model.GetComponent<Animator>();
            var left = animator.GetBoneTransform(HumanBodyBones.LeftUpperArm);
            var right = animator.GetBoneTransform(HumanBodyBones.RightUpperArm);
            var body = model.GetComponentsInChildren<SkinnedMeshRenderer>(true)
                .OrderByDescending(r => r.sharedMesh.vertexCount).First();
            var src = body.sharedMesh;
            var arm = body.bones.Select(b => b && (b.IsChildOf(left) || b.IsChildOf(right))).ToArray();
            var skin = src.boneWeights;
            var indices = new int[src.vertexCount];
            Array.Fill(indices, -1);
            int count = 0;
            for (int i = 0; i < skin.Length; i++)
                if (arm[skin[i].boneIndex0]) indices[i] = count++;
            if (count == 0) throw new InvalidOperationException("No arm weights on " + src.name);
            T[] Arms<T>(T[] values) => values.Where((v, i) => indices[i] >= 0).ToArray();
            var mesh = new Mesh
            {
                name = "DriverHands", vertices = Arms(src.vertices), normals = Arms(src.normals),
                tangents = Arms(src.tangents), uv = Arms(src.uv), colors32 = Arms(src.colors32),
                boneWeights = Arms(skin), bindposes = src.bindposes, subMeshCount = src.subMeshCount
            };
            for (int s = 0; s < src.subMeshCount; s++)
            {
                int[] faces = src.GetTriangles(s);
                int used = 0;
                for (int i = 0; i < faces.Length; i += 3)
                {
                    int a = indices[faces[i]], b = indices[faces[i + 1]], c = indices[faces[i + 2]];
                    if (a < 0 || b < 0 || c < 0) continue;
                    faces[used++] = a;
                    faces[used++] = b;
                    faces[used++] = c;
                }
                mesh.SetTriangles(faces, 0, used, s);
            }
            var hands = game.follow.hands;
            if (hands == null)
            {
                var go = new GameObject("Driver hands");
                go.transform.SetParent(body.transform, false);
                hands = game.follow.hands = go.AddComponent<SkinnedMeshRenderer>();
            }
            hands.enabled = false;
            hands.updateWhenOffscreen = true;
            hands.bones = body.bones;
            hands.rootBone = body.rootBone;
            hands.sharedMesh = SceneBuilder.Save(mesh);
            hands.sharedMaterials = body.sharedMaterials;
            hands.localBounds = body.localBounds;
            hands.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }
}
