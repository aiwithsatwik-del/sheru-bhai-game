// Sea and pools: moving ripples, sun glitter, foam at the beach, dancing light on the floor. See-through close by,
// so the swimmer shows under the surface. It needs no picture, no copy of the screen and no depth, so it is cheap.
// Depth comes from the ground itself, which SceneBuilder makes darker the deeper it lies.
Shader "Sheru/Water"
{
    Properties
    {
        _Deep ("Deep", Color) = (.02,.2,.32,1)
        _Shallow ("Shallow", Color) = (.12,.55,.6,1)
        _Clear ("See-through close by", Range(0,1)) = .5
        _FarFrom ("Not see-through from (m)", Float) = 70
        _Ripple ("Ripple strength", Float) = .13
        _Size ("Ripple size", Float) = 1
        _Bright ("Dancing light on the floor", Range(0,1)) = .25
        _Floor ("Depth of the floor (m)", Float) = 1.9
        [Toggle] _Sea ("Sea: foam and growing depth", Float) = 0
        [Toggle] _Indoor ("Inside a house: room light", Float) = 0
        _ShoreZ ("Beach line", Float) = 104
        _Dry ("No water here: from x, z to x, z", Vector) = (0,0,0,0)
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent-20" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _Deep, _Shallow;
            float _Clear, _FarFrom, _Ripple, _Size, _Bright, _Floor, _Sea, _Indoor, _ShoreZ;
            float4 _Dry;
            CBUFFER_END
            float4 _WaterSky, _WaterSun, _WaterSunWay;       // set by World.cs
            float4 _RoomDay, _RoomLamp;
            struct A { float4 p : POSITION; float3 n : NORMAL; };
            struct V { float4 p : SV_POSITION; float3 w : TEXCOORD0; float3 n : TEXCOORD1; float fog : TEXCOORD2; };
            V vert (A v)
            {
                V o; o.w = TransformObjectToWorld(v.p.xyz); o.p = TransformWorldToHClip(o.w); o.n = TransformObjectToWorldNormal(v.n);
                o.fog = ComputeFogFactor(o.p.z); return o;
            }
            float2 wave (float2 p, float t)
            {
                float2 g = 0;
                g += float2(.8,.6)  * cos(dot(p, float2(.8,.6)) * .55 + t * 1.1) * .5;
                g += float2(-.5,.86) * cos(dot(p, float2(-.5,.86)) * 1.1 + t * 1.6) * .35;
                g += float2(.2,-.98) * cos(dot(p, float2(.2,-.98)) * 2.3 + t * 2.3) * .3;
                g += float2(-.9,-.4) * cos(dot(p, float2(-.9,-.4)) * 4.1 + t * 3.1) * .22;
                return g;
            }
            // Small, broken ripples for the water close to the camera. They split the sun into many sparks.
            float2 fine (float2 p, float t)
            {
                p += .5 * float2(sin(p.y * .9 + t * .7), cos(p.x * .8 - t * .6));
                float2 g = 0;
                g += float2(.9,.44) * cos(dot(p, float2(.9,.44)) * 7.3 + t * 3.7);
                g += float2(-.6,.8) * cos(dot(p, float2(-.6,.8)) * 9.7 + t * 4.4) * .9;
                g += float2(.25,-.97) * cos(dot(p, float2(.25,-.97)) * 14.1 + t * 5.6) * .8;
                return g;
            }
            // Bright soft lines that move like sunlight on the floor of a pool
            float web (float2 p, float t)
            {
                p += .45 * float2(sin(p.y * 1.3 + t), cos(p.x * 1.5 - t * .8));
                p += .25 * float2(sin(p.y * 2.9 - t * 1.3), cos(p.x * 2.4 + t));
                float k = 1 - min(abs(sin(p.x * 1.6 + t * .4)), abs(sin(p.y * 1.8 - t * .5)));
                return k * k * k;
            }
            float lines (float2 p, float t)
            {
                // Two webs together: light is only strong where they meet, so no line has the same strength everywhere
                float a = web(p, t), b = web(p.yx * 1.23 + 4.7, t * 1.2);
                return a * b * 1.7 + a * a * a * .25;
            }
            half4 frag (V i, FRONT_FACE_TYPE side : FRONT_FACE_SEMANTIC) : SV_Target
            {
                if (all(i.w.xz > _Dry.xy) && all(i.w.xz < _Dry.zw)) discard;       // the sea lies under the city too, but nobody may see it in a pool
                float t = _Time.y;
                float3 view = _WorldSpaceCameraPos - i.w; float far = length(view); view /= max(far, .001);
                float3 sun = lerp(_WaterSun.rgb, 0, _Indoor);
                float3 sky = lerp(_WaterSky.rgb, _RoomDay.rgb * .5 + _RoomLamp.rgb * .35, _Indoor);
                float day = lerp(.25 + .75 * saturate(dot(_WaterSun.rgb, .35)), saturate(dot(_RoomDay.rgb * .25 + _RoomLamp.rgb * .3, 1)), _Indoor);
                float2 g = wave(i.w.xz * _Size, t) * _Ripple / (1 + far * .012);
                float2 small = fine(i.w.xz * lerp(1, _Size * .5, .5), t) * saturate(1.15 - far / 28);
                g += small * _Ripple * .28;
                float3 n = normalize(normalize(i.n) + float3(-g.x, 0, -g.y));
                bool below = _WorldSpaceCameraPos.y < i.w.y && abs(i.n.y) > .7;
                if (below)
                {
                    // Seen from under water: bright straight above, a dim mirror to the sides
                    float up = saturate(-view.y + g.x * .6);
                    float window = smoothstep(.55, .8, up);
                    float3 c = lerp(lerp(_Deep.rgb, _Shallow.rgb, .3) * day * (.85 + .5 * web(i.w.xz * .8, t)), sky + sun * .25, window);
                    return half4(MixFog(c, i.fog), lerp(1, .6, window));
                }
                if (dot(n, view) < 0) n = -n;
                float fresnel = .03 + .97 * pow(1 - saturate(dot(n, view)), 5);
                float out_ = _Sea * saturate((i.w.z - _ShoreZ) / 40);
                float3 c = lerp(_Shallow.rgb, _Deep.rgb, out_) * day;
                float alpha = lerp(_Clear, 1, smoothstep(6, _FarFrom, far));

                float deep = lerp(_Floor, min(_Floor, max(0, (i.w.z - _ShoreZ) * .115)), _Sea);
                float2 floor_ = i.w.xz - view.xz * deep / max(view.y, .25);
                float close = saturate(1 - far / 30) * saturate(deep * 2);
                if (close > 0)
                {
                    float light = lines(floor_ * 1.3, t * .9) * _Bright * close * (1 - out_ * .8);
                    c += light * (sun * .5 + _Indoor * day * .7) / max(alpha, .2);
                }
                c = lerp(c, sky, fresnel * .85);
                alpha = saturate(alpha + fresnel * .8);
                float3 h = normalize(normalize(_WaterSunWay.xyz + float3(0, .0001, 0)) + view);
                float glint = pow(saturate(dot(normalize(n - float3(small.x, 0, small.y) * .11), h)), 900);
                c += sun * glint * 1.5;
                alpha = saturate(alpha + glint);

                float edge = i.w.z - _ShoreZ - sin(t * .7 + i.w.x * .05) * 1.6 - sin(i.w.x * .31 + t) * .35;
                float broken = .5 + .5 * sin(i.w.x * .83 + 1.7 * sin(i.w.z * 1.1 + t * .6) + 1.3 * sin(i.w.x * .37)) * sin(i.w.z * 2.3 - i.w.x * .6 + g.y * 9);
                float foam = _Sea * saturate(smoothstep(2.2, 0, abs(edge - 1.2)) * (.35 + .65 * broken)) * .8;
                c = lerp(c, saturate(sun + .25), foam);
                alpha = max(alpha, foam);
                // The last centimetres of the sea fade out on the wet sand
                alpha *= lerp(1, smoothstep(-2.2, .6, edge), _Sea);
                return half4(MixFog(c, i.fog), alpha);
            }
            ENDHLSL
        }
    }
}
