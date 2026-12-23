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
        public static bool TouchRun, TouchGas, TouchBrake, TouchHandbrake, TouchLeft, TouchRight, TouchWheelie, TouchLeanForward, TouchBoost;
        static bool jump, use, dance, roar, punch;

        public static void PressJump() => jump = true;
        public static void PressUse() => use = true;
        public static void PressDance() => dance = true;
        public static void PressRoar() => roar = true;
        public static void PressPunch() => punch = true;

        public static bool TakeJump() => Take(ref jump);
        public static bool TakeUse() => Take(ref use);
        public static bool TakeDance() => Take(ref dance);
        public static bool TakeRoar() => Take(ref roar);
        public static bool TakePunch() => Take(ref punch);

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
            jump = use = dance = roar = punch = false;
        }

        public static Vector2 Move
        {
            get
            {
                var v = TouchMove + new Vector2(Axis(K.A, K.D), Axis(K.S, K.W));
                return Vector2.ClampMagnitude(v, 1);
            }
        }

        public static bool Run => TouchRun || Held(K.Shift);

        public static float Steer
        {
            get
            {
                float touch = (TouchRight ? 1 : 0) - (TouchLeft ? 1 : 0);
                return Mathf.Clamp(touch + Axis(K.A, K.D), -1, 1);
            }
        }

        public static float Gas => TouchGas || Held(K.W) ? 1 : 0;
        public static float Brake => TouchBrake || Held(K.S) ? 1 : 0;
        public static bool Handbrake => TouchHandbrake || Held(K.Space);
        public static bool Wheelie => TouchWheelie || Held(K.E);
        public static bool LeanForward => TouchLeanForward || Held(K.Q);
        public static bool Boost => TouchBoost || Held(K.Shift);

        /// <summary>Degrees to turn the camera this frame.</summary>
        public static Vector2 TakeLook()
        {
            var v = TouchLook;
            TouchLook = Vector2.zero;
#if ENABLE_INPUT_SYSTEM
            var mouse = Mouse.current;
            if (mouse != null && mouse.rightButton.isPressed) v += mouse.delta.ReadValue() * .15f;
#endif
            return v;
        }

        /// <summary>Call once each frame, before anything reads the buttons.</summary>
        public static void ReadKeyboard()
        {
            if (Pressed(K.Space)) jump = true;
            if (Pressed(K.F)) use = true;
            if (Pressed(K.G)) dance = true;
            if (Pressed(K.R)) roar = true;
            if (Pressed(K.C)) punch = true;
        }

        enum K { W, A, S, D, E, Q, F, G, R, C, Space, Shift }

        static float Axis(K low, K high) => (Held(high) ? 1 : 0) - (Held(low) ? 1 : 0);

#if ENABLE_INPUT_SYSTEM
        static readonly Key[] keys =
        {
            Key.W, Key.A, Key.S, Key.D, Key.E, Key.Q, Key.F, Key.G, Key.R, Key.C, Key.Space, Key.LeftShift
        };
        static bool Held(K k) => Keyboard.current != null && Keyboard.current[keys[(int)k]].isPressed;
        static bool Pressed(K k) => Keyboard.current != null && Keyboard.current[keys[(int)k]].wasPressedThisFrame;
#else
        static bool Held(K k) => false;
        static bool Pressed(K k) => false;
#endif
    }
}
