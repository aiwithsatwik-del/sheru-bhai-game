// Glowing dots for fireworks and thin streaks for rain
Shader "Sheru/Spark"
{
    Properties { _Color ("Colour", Color) = (1,1,1,1) }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "RenderPipeline"="UniversalPipeline" }
        Blend SrcAlpha One ZWrite Off Cull Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            float4 _Color;
            CBUFFER_END
            struct A { float4 p : POSITION; float4 c : COLOR; float2 u : TEXCOORD0; };
            struct V { float4 p : SV_POSITION; half4 c : COLOR; float2 u : TEXCOORD0; };
            V vert (A v) { V o; o.p = TransformObjectToHClip(v.p.xyz); o.c = v.c * _Color; o.u = v.u * 2 - 1; return o; }
            half4 frag (V i) : SV_Target
            {
                half g = saturate(1 - dot(i.u, i.u));
                return half4(i.c.rgb * (1 + g), i.c.a * g * g);
            }
            ENDHLSL
        }
    }
}
