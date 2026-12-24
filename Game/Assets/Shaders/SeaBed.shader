// The sand under the sea. It turns blue and dark with depth, so the water surface can stay thin and cheap.
Shader "Sheru/SeaBed"
{
    Properties
    {
        _BaseMap ("Sand", 2D) = "white" {}
        _Deep ("Deep", Color) = (.02,.2,.32,1)
        _Level ("Surface height", Float) = -.6
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST, _Deep;
            float _Level;
            CBUFFER_END
            float4 _WaterSun;
            struct A { float4 p : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; };
            struct V { float4 p : SV_POSITION; float3 w : TEXCOORD0; half3 light : TEXCOORD1; float3 uv : TEXCOORD2; };
            V vert (A v)
            {
                V o; o.w = TransformObjectToWorld(v.p.xyz); o.p = TransformWorldToHClip(o.w);
                float3 n = TransformObjectToWorldNormal(v.n);
                Light sun = GetMainLight();
                o.light = sun.color * saturate(dot(n, sun.direction)) + SampleSH(n);
                o.uv = float3(TRANSFORM_TEX(v.uv, _BaseMap), ComputeFogFactor(o.p.z));
                return o;
            }
            half4 frag (V i) : SV_Target
            {
                float3 c = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv.xy).rgb * i.light;
                float deep = max(0, _Level - i.w.y);
                float day = .25 + .75 * saturate(dot(_WaterSun.rgb, .35));
                c = lerp(_Deep.rgb * day, c, exp(-deep * float3(.75, .4, .33)));
                return half4(MixFog(c, i.uv.z), 1);
            }
            ENDHLSL
        }
    }
}
