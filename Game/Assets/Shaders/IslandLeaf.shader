// Plants and stones of the island. They are drawn thousands at a time (instancing), which Sheru/Finish leaves out.
// Colours in the mesh: rgb is the tint, alpha says how much the wind moves that point.
Shader "Sheru/IslandLeaf"
{
    Properties
    {
        [NoScaleOffset] _MainTex ("Cards (island_leaves)", 2D) = "white" {}
        _Cutoff ("Cut-out", Range(0,1)) = .42
        _Wind ("Wind in metres", Range(0,1)) = .16
        _Through ("Sun through the leaves", Range(0,1)) = .4
    }
    SubShader
    {
        Tags { "RenderType"="TransparentCutout" "Queue"="AlphaTest" "RenderPipeline"="UniversalPipeline" }
        Cull Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        #include "../Resources/City/LiteLighting.hlsl"
        TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
        CBUFFER_START(UnityPerMaterial)
        float4 _MainTex_TexelSize;
        half _Cutoff, _Wind, _Through;
        CBUFFER_END
        half _Rain;                         // set by Surfaces.cs
        struct A { float4 p : POSITION; float3 n : NORMAL; half4 c : COLOR; float2 uv : TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };

        float3 Place(A v)
        {
            float3 w = TransformObjectToWorld(v.p.xyz);
            float t = _Time.y;
            float gust = sin(t * .7 + w.x * .021 + w.z * .017) * .5 + .75;
            float3 sway = float3(sin(t * 1.7 + w.x * .31 + w.y * .23), .35 * sin(t * 2.3 + w.z * .47), cos(t * 1.4 + w.z * .29));
            return w + sway * (v.c.a * _Wind * gust * (1 + _Rain));
        }

        /// Smaller pictures lose their thin leaves, so far away less alpha is enough.
        void Cut(float2 uv, half alpha)
        {
            float2 d = fwidth(uv) * _MainTex_TexelSize.zw;
            float level = max(0, log2(max(max(d.x, d.y), .001)));
            clip(alpha * (1 + level * .22) - _Cutoff);
        }
        ENDHLSL

        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile_fog
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            struct V { float4 p : SV_POSITION; float3 w : TEXCOORD0; half3 n : TEXCOORD1; float2 uv : TEXCOORD2; half4 c : COLOR; float fog : TEXCOORD3; };
            V vert (A v)
            {
                V o; UNITY_SETUP_INSTANCE_ID(v);
                o.w = Place(v); o.p = TransformWorldToHClip(o.w);
                o.n = TransformObjectToWorldNormal(v.n); o.uv = v.uv; o.c = v.c;
                // every plant has its own green, a little warmer or cooler than its neighbour
                float3 root = TransformObjectToWorld(float3(0, 0, 0));
                half2 own = frac(sin(float2(dot(root.xz, float2(12.99, 78.23)), dot(root.xz, float2(39.35, 11.14)))) * 4375.5);
                half much = saturate(v.c.a * 3);
                o.c.rgb *= lerp(1, half3(.84 + .36 * own.x, .88 + .2 * own.y, .8 + .3 * own.y), .35 + .65 * much);
                o.c.a = much;
                o.fog = ComputeFogFactor(o.p.z);
                return o;
            }
            half4 frag (V i) : SV_Target
            {
                half4 c = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv);
                Cut(i.uv, c.a);
                half3 paint = c.rgb * i.c.rgb * (1 - .25 * _Rain);
                half3 n = normalize(i.n), sky = SampleSH(n);
                UNITY_BRANCH if (_LiteWorld > .5) return LiteSurface(paint, n, half3(0, 1, 0), sky, 0, 0, 0, i.fog);
                Light sun = GetMainLight(TransformWorldToShadowCoord(i.w));
                half facing = dot(n, sun.direction);
                half3 view = GetWorldSpaceNormalizeViewDir(i.w);
                half front = lerp(saturate(facing), saturate(facing * .62 + .38), i.c.a);
                half behind = saturate(dot(-view, sun.direction)); 
                behind = behind * behind * behind * _Through * i.c.a;
                half3 lit = paint * (sky + sun.color * (sun.shadowAttenuation * front)) + paint * half3(1.1, 1.15, .5) * sun.color * (behind * sun.shadowAttenuation);
                return half4(MixFog(lit, i.fog), 1);
            }
            ENDHLSL
        }

        Pass
        {
            Tags { "LightMode"="ShadowCaster" }
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };
            V vert (A v)
            {
                V o; UNITY_SETUP_INSTANCE_ID(v);
                o.p = TransformWorldToHClip(ApplyShadowBias(Place(v), TransformObjectToWorldNormal(v.n), _LightDirection));
                #if UNITY_REVERSED_Z
                o.p.z = min(o.p.z, o.p.w * UNITY_NEAR_CLIP_VALUE);
                #else
                o.p.z = max(o.p.z, o.p.w * UNITY_NEAR_CLIP_VALUE);
                #endif
                o.uv = v.uv;
                return o;
            }
            half4 frag (V i) : SV_Target { clip(SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a - _Cutoff); return 0; }
            ENDHLSL
        }

        Pass
        {
            Tags { "LightMode"="DepthOnly" }
            ColorMask R
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; };
            V vert (A v) { V o; UNITY_SETUP_INSTANCE_ID(v); o.p = TransformWorldToHClip(Place(v)); o.uv = v.uv; return o; }
            half4 frag (V i) : SV_Target { Cut(i.uv, SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a); return i.p.z; }
            ENDHLSL
        }

        Pass
        {
            Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            struct V { float4 p : SV_POSITION; float2 uv : TEXCOORD0; half3 n : TEXCOORD1; };
            V vert (A v) { V o; UNITY_SETUP_INSTANCE_ID(v); o.p = TransformWorldToHClip(Place(v)); o.uv = v.uv; o.n = TransformObjectToWorldNormal(v.n); return o; }
            half4 frag (V i) : SV_Target { Cut(i.uv, SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a); return half4(normalize(i.n), 0); }
            ENDHLSL
        }
    }
}
