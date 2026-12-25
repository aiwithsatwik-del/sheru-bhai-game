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
        public static void Apply(int value)
        {
            if(value<0 || value>3 || value>=QualitySettings.names.Length)value=0;
            QualitySettings.SetQualityLevel(value,true);
            QualitySettings.vSyncCount=0;
        }
    }
}
