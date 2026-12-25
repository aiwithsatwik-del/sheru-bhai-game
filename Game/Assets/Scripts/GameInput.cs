using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace SheruBhai
{
    /// <summary>All controls in one place. The touch screen writes here, and a keyboard works too for testing on a PC.</summary>
    public static class GameInput
    {
        // Written by the touch controls
        public static Vector2 TouchMove;
        public static Vector2 TouchLook;
        public static bool TouchRun, TouchGas, TouchBrake, TouchHandbrake, TouchLeft, TouchRight, TouchWheelie, TouchLeanForward, TouchBoost, TouchBlock, TouchDown, TouchUp;
        static bool viewHeld;
        static bool jump, use, dance, talk, roar, punch, kick, dodge, phone, view;
        /// <summary>He types in a text field of the phone, so letters are not for the game.</summary>
        public static bool Writing;
        public static float LookSpeed = 1;          // camera speed from Settings

        public static void PressJump() => jump = true;
        public static void PressUse() => use = true;
        public static void PressDance() => dance = true;
        public static void PressTalk() => talk = true;
        public static void PressRoar() => roar = true;
        public static void PressPunch() => punch = true;
        public static void PressKick() => kick = true;
        public static void PressDodge() => dodge = true;

        public static bool TakeJump() => Take(ref jump);
        public static bool TakeUse() => Take(ref use);
        public static bool TakeDance() => Take(ref dance);
        public static bool TakeTalk() => Take(ref talk);
        public static bool TakeRoar() => Take(ref roar);
        public static bool TakePunch() => Take(ref punch);
        public static bool TakeKick() => Take(ref kick);
        public static bool TakeDodge() => Take(ref dodge);
        public static bool Block => TouchBlock || Held(K.Q) || Pad.Brake > .5f;

        /// <summary>In the water: go down, and come up.</summary>
        public static bool SwimDown => TouchDown || Held(K.C) || Pad.Down;
        public static bool SwimUp => TouchUp || Held(K.Space) || Pad.Handbrake;

        public static bool TakePhone() => Take(ref phone);
        public static bool TakeView() => Take(ref view);

        static bool Take(ref bool pressed)
        {
            bool was = pressed;
            pressed = false;
            return was;
        }

        /// <summary>Lets go of every button, for example when the phone opens.</summary>
        public static void Clear()
        {
            TouchMove = TouchLook = Vector2.zero;
            TouchRun = TouchGas = TouchBrake = TouchHandbrake = TouchLeft = TouchRight = false;
            TouchWheelie = TouchLeanForward = TouchBoost = false;
            TouchBlock = TouchDown = TouchUp = false;
            jump = use = talk = dance = roar = punch = kick = dodge = view = false;
        }

        public static Vector2 Move
        {
            get
            {
                var v = TouchMove + new Vector2(Axis(K.A, K.D), Axis(K.S, K.W)) + Pad.Move;
                return Vector2.ClampMagnitude(v, 1);
            }
        }

        public static bool Run => TouchRun || Held(K.Shift) || Pad.Run;

        public static float Steer
        {
            get
            {
                float touch = (TouchRight ? 1 : 0) - (TouchLeft ? 1 : 0);
                return Mathf.Clamp(touch + Axis(K.A, K.D) + Pad.Move.x, -1, 1);
            }
        }

        public static float Gas => TouchGas || Held(K.W) ? 1 : Pad.Gas;
        public static float Brake => TouchBrake || Held(K.S) ? 1 : Pad.Brake;
        public static bool Handbrake => TouchHandbrake || Held(K.Space) || Pad.Handbrake;
        public static bool Wheelie => TouchWheelie || Held(K.E) || Pad.Wheelie;
        public static bool LeanForward => TouchLeanForward || Held(K.Q);
        public static bool Boost => TouchBoost || Held(K.Shift) || Pad.Boost;

        /// <summary>Degrees to turn the camera this frame.</summary>
        public static Vector2 TakeLook()
        {
            var v = TouchLook;
            TouchLook = Vector2.zero;
#if ENABLE_INPUT_SYSTEM
            var mouse = Mouse.current;
            if (mouse != null && mouse.rightButton.isPressed) v += mouse.delta.ReadValue() * .15f * LookSpeed;
#endif
            return v + Pad.Look * (150 * LookSpeed * Time.unscaledDeltaTime);
        }

        /// <summary>Call once each frame, before anything reads the buttons.</summary>
        public static void ReadKeyboard()
        {
            if (Pressed(K.Space)) jump = true;
            if (Pressed(K.F)) use = true;
            if (Pressed(K.G)) dance = true;
            if (Pressed(K.T)) talk = true;
            if (Pressed(K.R)) roar = true;
            if (Pressed(K.C)) punch = true;
            if (Pressed(K.E)) kick = true;
            if (Pressed(K.X)) dodge = true;
            kick |= Pad.Kick;
            dodge |= Pad.Dodge;
            if (Pressed(K.Tab)) phone = true;
            // A press can land between input updates without wasPressedThisFrame.
            // Track the physical buttons even while typing, so closing a menu cannot replay a held V.
#if ENABLE_INPUT_SYSTEM
            var key = Keyboard.current?.vKey;
            var stick = Gamepad.current?.rightStickButton;
            bool down = key?.isPressed == true || stick?.isPressed == true;
            view = !Writing && !viewHeld && (down || key?.wasPressedThisFrame == true || stick?.wasPressedThisFrame == true);
            viewHeld = down;
#else
            view = false;
#endif
            Pad.Read(ref jump, ref use, ref dance, ref roar, ref punch, ref phone);
        }

        /// <summary>A game controller, on a PC or connected to a phone.</summary>
        static class Pad
        {
#if ENABLE_INPUT_SYSTEM
            static Gamepad G => Gamepad.current;
            public static Vector2 Move => G == null ? Vector2.zero : G.leftStick.ReadValue();
            public static bool Run => G != null && G.leftStickButton.isPressed;
            public static float Gas => G == null ? 0 : G.rightTrigger.ReadValue();
            public static float Brake => G == null ? 0 : G.leftTrigger.ReadValue();
            public static bool Handbrake => G != null && G.buttonSouth.isPressed;
            public static bool Down => G != null && G.buttonWest.isPressed;
            public static bool Wheelie => G != null && G.leftShoulder.isPressed;
            public static bool Kick => G != null && G.rightShoulder.wasPressedThisFrame;
            public static bool Dodge => G != null && G.dpad.down.wasPressedThisFrame;
            public static bool Boost => G != null && G.rightShoulder.isPressed;
            public static Vector2 Look
            {
                get
                {
                    if (G == null) return Vector2.zero;
                    var v = G.rightStick.ReadValue();
                    return v * v.magnitude;                 // small moves stay exact
                }
            }

            public static void Read(ref bool jump, ref bool use, ref bool dance, ref bool roar, ref bool punch, ref bool phone)
            {
                if (G == null) return;
                jump |= G.buttonSouth.wasPressedThisFrame;
                punch |= G.buttonWest.wasPressedThisFrame;
                roar |= G.buttonEast.wasPressedThisFrame;
                use |= G.buttonNorth.wasPressedThisFrame;
                dance |= G.dpad.up.wasPressedThisFrame;
                phone |= G.startButton.wasPressedThisFrame;
            }
#else
            public static Vector2 Move => Vector2.zero;
            public static Vector2 Look => Vector2.zero;
            public static bool Run => false;
            public static float Gas => 0;
            public static float Brake => 0;
            public static bool Handbrake => false;
            public static bool Down => false;
            public static bool Wheelie => false;
            public static bool Boost => false;
            public static bool Kick => false;
            public static bool Dodge => false;
            public static void Read(ref bool jump, ref bool use, ref bool dance, ref bool roar, ref bool punch, ref bool phone) { }
#endif
        }

        enum K { W, A, S, D, E, Q, F, G, R, C, V, X, T, Tab, Space, Shift }

        static float Axis(K low, K high) => (Held(high) ? 1 : 0) - (Held(low) ? 1 : 0);

#if ENABLE_INPUT_SYSTEM
        static readonly Key[] keys =
        {
            Key.W, Key.A, Key.S, Key.D, Key.E, Key.Q, Key.F, Key.G, Key.R, Key.C, Key.V, Key.X, Key.T, Key.Tab, Key.Space, Key.LeftShift
        };
        static bool Held(K k) => !Writing && Keyboard.current != null && Keyboard.current[keys[(int)k]].isPressed;
        static bool Pressed(K k) => (!Writing || k == K.Tab) && Keyboard.current != null && Keyboard.current[keys[(int)k]].wasPressedThisFrame;
#else
        static bool Held(K k) => false;
        static bool Pressed(K k) => false;
#endif
    }
}
