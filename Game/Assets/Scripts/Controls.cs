using System;
using UnityEngine;
using UnityEngine.UIElements;

namespace SheruBhai
{
    /// <summary>A see-through round button. Each finger is followed separately, so several can be held together.</summary>
    public class RoundButton : VisualElement
    {
        readonly Action<bool> held;
        readonly Action pressed;
        VisualElement image;
        int finger = -1;

        public RoundButton(string icon, string words, Action onPress, Action<bool> onHold = null, string extraClass = null)
        {
            name = icon;                                 // Hud.Button finds it by this
            pressed = onPress;
            held = onHold;
            AddToClassList("round");
            this.Wear(() => finger >= 0 ? Skin.Pressed : Skin.Button);
            if (extraClass != null) AddToClassList(extraClass);
            var picture = Icons.Find(icon);
            if (picture != null)
            {
                image = new VisualElement { pickingMode = PickingMode.Ignore };
                image.AddToClassList("round-icon");
                image.style.backgroundImage = picture;
                Add(image);
            }
            else
            {
                var label = new Label(words) { pickingMode = PickingMode.Ignore };
                label.AddToClassList("round-text");
                Add(label);
            }
            RegisterCallback<PointerDownEvent>(Down);
            RegisterCallback<PointerUpEvent>(e => Up(e.pointerId));
            RegisterCallback<PointerCancelEvent>(e => Up(e.pointerId));
            RegisterCallback<PointerCaptureOutEvent>(e => Up(finger));
            RegisterCallback<DetachFromPanelEvent>(e => Up(finger));
        }

        /// <summary>
        /// Puts the middle of the button at a place on the owner's 1920 x 1080 reference picture. A minus x counts from the right side.
        /// Heights count from the bottom for controls, so thumbs find them on every screen shape.
        /// </summary>
        public RoundButton At(float x, float y, float size)
        {
            style.width = style.height = size;
            style.borderTopLeftRadius = style.borderTopRightRadius = style.borderBottomLeftRadius = style.borderBottomRightRadius = size / 2;
            if (x < 0) style.right = -x - size / 2;
            else style.left = x - size / 2;
            if (y < 450) style.top = y - size / 2;
            else style.bottom = 1080 - y - size / 2;
            return this;
        }

        public void ShowIcon(string icon)
        {
            if (image != null) image.style.backgroundImage = Icons.Find(icon);
        }

        /// <summary>Key names are only for a PC, and Settings can hide them.</summary>
        public static bool ShowKeys => !Application.isMobilePlatform && PlayerPrefs.GetInt("keys", 1) == 1;

        /// <summary>Shows which key does the same on a PC.</summary>
        public RoundButton Key(string key)
        {
            if (!ShowKeys) return this;
            var hint = new Label(key) { pickingMode = PickingMode.Ignore };
            hint.AddToClassList("key-hint");
            Add(hint);
            return this;
        }

        void Down(PointerDownEvent e)
        {
            if (finger >= 0) return;
            finger = e.pointerId;
            this.CapturePointer(finger);
            AddToClassList("pressed");
            MarkDirtyRepaint();
            pressed?.Invoke();
            held?.Invoke(true);
            e.StopPropagation();
        }

        void Up(int id)
        {
            if (finger < 0 || id != finger) return;
            finger = -1;
            RemoveFromClassList("pressed");
            MarkDirtyRepaint();
            held?.Invoke(false);
            if (this.HasPointerCapture(id)) this.ReleasePointer(id);
        }
    }

    /// <summary>Joystick that appears where the thumb lands.</summary>
    public class Joystick : VisualElement
    {
        const float Reach = 100, Half = 142;
        readonly VisualElement ring = new VisualElement(), knob = new VisualElement();
        int finger = -1;
        Vector2 start;

        public Joystick()
        {
            AddToClassList("stick-area");
            ring.AddToClassList("stick-ring");
            knob.AddToClassList("stick-knob");
            ring.Wear(Skin.Stick);
            knob.Wear(() => finger >= 0 ? Skin.Pressed : Skin.Knob);
            ring.pickingMode = knob.pickingMode = PickingMode.Ignore;
            ring.Add(knob);
            Add(ring);
            RegisterCallback<PointerDownEvent>(e =>
            {
                if (finger >= 0) return;
                finger = e.pointerId;
                this.CapturePointer(finger);
                start = e.localPosition;
                ring.style.left = start.x - Half;
                ring.style.top = start.y - Half;
                ring.style.bottom = StyleKeyword.Auto;
                ring.AddToClassList("active");
                knob.MarkDirtyRepaint();
                e.StopPropagation();
            });
            RegisterCallback<PointerMoveEvent>(e =>
            {
                if (e.pointerId != finger) return;
                var d = Vector2.ClampMagnitude((Vector2)e.localPosition - start, Reach);
                knob.style.translate = new Translate(d.x, d.y, 0);
                GameInput.TouchMove = new Vector2(d.x, -d.y) / Reach;
            });
            RegisterCallback<PointerUpEvent>(e => Release(e.pointerId));
            RegisterCallback<PointerCancelEvent>(e => Release(e.pointerId));
            RegisterCallback<PointerCaptureOutEvent>(e => Release(finger));
        }

        void Release(int id)
        {
            if (finger < 0 || id != finger) return;
            finger = -1;
            GameInput.TouchMove = Vector2.zero;
            knob.style.translate = new Translate(0, 0, 0);
            ring.RemoveFromClassList("active");
            knob.MarkDirtyRepaint();
            ring.style.left = StyleKeyword.Null;
            ring.style.top = StyleKeyword.Null;
            ring.style.bottom = StyleKeyword.Null;
            if (this.HasPointerCapture(id)) this.ReleasePointer(id);
        }
    }

    /// <summary>The empty part of the screen: drag to look around.</summary>
    public class LookArea : VisualElement
    {
        int finger = -1;

        public LookArea()
        {
            AddToClassList("look-area");
            RegisterCallback<PointerDownEvent>(e =>
            {
                if (finger >= 0) return;
                finger = e.pointerId;
                this.CapturePointer(finger);
            });
            RegisterCallback<PointerMoveEvent>(e =>
            {
                if (e.pointerId == finger) GameInput.TouchLook += new Vector2(e.deltaPosition.x, -e.deltaPosition.y) * .16f * GameInput.LookSpeed;
            });
            RegisterCallback<PointerUpEvent>(e => Release(e.pointerId));
            RegisterCallback<PointerCancelEvent>(e => Release(e.pointerId));
            RegisterCallback<PointerCaptureOutEvent>(e => Release(finger));
        }

        void Release(int id)
        {
            if (finger < 0 || id != finger) return;
            finger = -1;
            if (this.HasPointerCapture(id)) this.ReleasePointer(id);
        }
    }

    /// <summary>Solid white icons made by Tools/hud_icons. A missing one is looked for in ChatGPT's set, then shows a word instead.</summary>
    public static class Icons
    {
        public static Texture2D Find(string name) => string.IsNullOrEmpty(name) ? null : 
            Resources.Load<Texture2D>("Hud/hud_" + name) ?? Resources.Load<Texture2D>("Icons/icon_" + name);
    }
}
