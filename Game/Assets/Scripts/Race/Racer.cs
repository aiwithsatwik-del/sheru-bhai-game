using UnityEngine;

namespace SheruBhai
{
    /// <summary>A rival who races Sheru. RacePart fills it in, and RaceBook has what he says.</summary>
    [System.Serializable]
    public class Racer
    {
        public string id, title;
        public GameObject body, car;                     // prefabs: himself, ready to sit in a car, and his car
        public string carName;
        public Talker person;                            // he stands here and can be talked to
        public Color tint = Color.white;                 // only for the stand-in, until his own model is there
        public Vector3 parkAt;
        public float parkTurn;
        public int laps = 1;
        public float topSpeed = 46, power = 14, cornerSpeed = 27;
        public float driftScore = 5000;                  // about what he gets in a contest
        public long purse = 50_000_000;
    }
}
