using UnityEngine;

namespace SheruBhai
{
    // Both meshes share the existing bind poses and shape indices.
    [DisallowMultipleComponent]
    public sealed class LiteSkin : MonoBehaviour
    {
        public Mesh full, light;
        SkinnedMeshRenderer skin;
        bool applied;
        void OnEnable()
        {
            skin=GetComponent<SkinnedMeshRenderer>();
            applied=skin.sharedMesh==light;
            Refresh();
        }
        void Update(){if(applied!=Quality.Lite)Refresh();}
        void Refresh()
        {
            if(!full || !light)return;
            applied=Quality.Lite;
            if(skin.sharedMesh==(applied?light:full))return;
            int n=full.blendShapeCount;
            var old=new float[n];
            for(int i=0;i<n;i++)old[i]=skin.GetBlendShapeWeight(i);
            skin.sharedMesh=applied?light:full;
            for(int i=0;i<n;i++)skin.SetBlendShapeWeight(i,old[i]);
        }
    }
}
