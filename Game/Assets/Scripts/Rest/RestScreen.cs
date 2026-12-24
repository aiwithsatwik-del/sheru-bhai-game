using UnityEngine.UIElements;

namespace SheruBhai
{
    public sealed class RestScreen
    {
        RoundButton sit, sleep, up;
        int state = -1;

        public void Build(VisualElement layer)
        {
            sit = new RoundButton("sit", "SIT", GameInput.PressKick).At(-160, 348, 130).Key("E");
            sleep = new RoundButton("sleep", "REST", GameInput.PressKick).At(-160, 348, 130).Key("E");
            up = new RoundButton("get_up", "GET UP", GameInput.PressKick).At(-163, 605, 182).Key("E");
            layer.Add(sit);
            layer.Add(sleep);
            layer.Add(up);
            state = -1;
            Show(null, false);
        }

        public void Show(Seat offer, bool seated)
        {
            if (sit == null) return;
            bool bed = offer != null && offer.type == "bed";
            int next = seated ? 3 : bed ? 2 : offer != null ? 1 : 0;
            if (state == next) return;
            state = next;
            sit.style.display = offer != null && !bed ? DisplayStyle.Flex : DisplayStyle.None;
            sleep.style.display = bed ? DisplayStyle.Flex : DisplayStyle.None;
            up.style.display = seated ? DisplayStyle.Flex : DisplayStyle.None;
        }
    }
}
