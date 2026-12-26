using UnityEngine;

namespace SheruBhai
{
    public static class Quality
    {
        // Saved levels are historical Unity indices. Rank is ordered from weakest to strongest.
        public const int LiteIndex=3;
        public static int Index => QualitySettings.GetQualityLevel();
        public static bool Lite => Index==LiteIndex;
        public static int Level => Lite?0:Mathf.Clamp(Index,0,2);
        public static string Name(int value) => value switch { 3=>"Lite",1=>"Medium",2=>"High",_=>"Low" };
        static readonly System.Collections.Generic.List<Texture2D> pinned=new();
        public static void LimitLoadedTextures()
        {
            foreach(var t in pinned)if(t)t.ClearRequestedMipmapLevel();
            pinned.Clear();
            if(!Lite)return;
            foreach(var t in Resources.FindObjectsOfTypeAll<Texture2D>())
            {
                if(!t.streamingMipmaps || t.ignoreMipmapLimit || t.mipmapCount<=1)continue;
                int size=Mathf.Max(t.width,t.height);
                if(size<=512)continue;
                int mip=0;
                while(size>512){mip++;size>>=1;}
                t.requestedMipmapLevel=mip;
                pinned.Add(t);
            }
        }
        public static void Apply(int value)
        {
            if(value<0 || value>3 || value>=QualitySettings.names.Length)value=0;
            QualitySettings.SetQualityLevel(value,true);
            QualitySettings.vSyncCount=0;
            LimitLoadedTextures();
            // These generated textures used to stay at full size even on Low.
            const string group="City surfaces";
            if(TextureMipmapLimitGroups.HasGroup(group))
                QualitySettings.SetTextureMipmapLimitSettings(group,new TextureMipmapLimitSettings{
                    limitBiasMode=TextureMipmapLimitBiasMode.OverrideGlobalLimit,
                    limitBias=Lite?2:0
                });
        }
    }
}
