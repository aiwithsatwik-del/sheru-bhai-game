using UnityEngine;

namespace SheruBhai
{
    /// <summary>Drive a damaged car or bike in and stop: it is repaired for the same price as in the garage app.</summary>
    public class RepairBay : MonoBehaviour
    {
        public Vector3 size = new Vector3(4.6f, 3, 8);

        float stood;
        Hud hud;

        void Start() => hud = FindAnyObjectByType<Hud>();

        void Update()
        {
            var game = Game.Instance;
            var v = game.player.Vehicle;
            if (v == null || v.Condition > .97f || Mathf.Abs(v.Speed) > .6f || !Inside(v.transform.position))
            {
                stood = 0;
                return;
            }
            stood += Time.deltaTime;
            if (stood < 1.2f) return;
            stood = 0;
            Charge(game, hud, v.Condition);
            v.Repair();
            game.Ding();
        }

        internal static void Charge(Game game, Hud hud, float condition)
        {
            long paid = game.Pay(Money.Repair(condition), "Garage: repair");
            hud.Toast(Texts.Get("repaired") + "  " + Money.Change(-paid));
        }

        bool Inside(Vector3 place)
        {
            var p = transform.InverseTransformPoint(place);
            return Mathf.Abs(p.x) < size.x / 2 && Mathf.Abs(p.z) < size.z / 2 && p.y > -1 && p.y < size.y;
        }
    }
}
