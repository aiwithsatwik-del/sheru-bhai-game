// Cheap sea: two moving wave patterns, sun glitter, foam at the beach. One draw call, no reflection camera.
Shader "Sheru/Water"
{
    Properties
    {
        _Deep ("Deep", Color) = (.02,.2,.32,1)
        _Shallow ("Shallow", Color) = (.12,.55,.6,1)
        _Sky ("Sky", Color) = (.7,.84,.93,1)
        _SunColor ("Sun colour", Color) = (1,.95,.84,1)
        _SunDirection ("Sun direction", Vector) = (0,.7,.7,0)
        _ShoreZ ("Beach line", Float) = 104
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry+10" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _Deep, _Shallow, _Sky, _SunColor, _SunDirection;
            float _ShoreZ;
            CBUFFER_END
            struct A { float4 p : POSITION; };
            struct V { float4 p : SV_POSITION; float3 w : TEXCOORD0; float fog : TEXCOORD1; };
            V vert (A v)
            {
                V o; o.w = TransformObjectToWorld(v.p.xyz); o.p = TransformWorldToHClip(o.w); o.fog = ComputeFogFactor(o.p.z); return o;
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
            half4 frag (V i) : SV_Target
            {
                float t = _Time.y;
                float3 view = _WorldSpaceCameraPos - i.w; float far = length(view); view /= far;
                float2 g = wave(i.w.xz, t) * .13 / (1 + far * .012);
                float3 n = normalize(float3(-g.x, 1, -g.y));
                float fresnel = .03 + .97 * pow(1 - saturate(dot(n, view)), 5);
                float out_ = saturate((i.w.z - _ShoreZ) / 26);
                float3 c = lerp(_Shallow.rgb, _Deep.rgb, out_) * (.25 + .75 * saturate(dot(_SunColor.rgb, .35)));
                c = lerp(c, _Sky.rgb, fresnel * .8);
                float3 h = normalize(normalize(_SunDirection.xyz) + view);
                c += _SunColor.rgb * pow(saturate(dot(n, h)), 220) * 1.5;
                float edge = i.w.z - _ShoreZ - sin(t * .7 + i.w.x * .05) * 1.6 - sin(i.w.x * .31 + t) * .35;
                float foam = smoothstep(2.2, 0, abs(edge - 1.2)) * (.55 + .45 * sin(i.w.x * 1.7 + g.x * 20));
                c = lerp(c, 1 * saturate(_SunColor.rgb + .25), saturate(foam) * .75);
                return half4(MixFog(c, i.fog), 1);
            }
            ENDHLSL
        }
    }
}
