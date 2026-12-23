// For ChatGPT's bike, car, fountain and palm. Their colours are stored in the mesh, so one material covers
// many finishes without big pictures. The picture, where there is one, uses the second UV set.
Shader "Sheru/Finish"
{
    Properties
    {
        _BaseMap ("Picture (second UVs)", 2D) = "white" {}
        _Metallic ("Metallic", Range(0,1)) = 0
        _Smoothness ("Smoothness", Range(0,1)) = .5
        _Cutoff ("Cut-out", Range(0,1)) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull ("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "Queue"="Geometry" "RenderPipeline"="UniversalPipeline" }
        Cull [_Cull]

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
        CBUFFER_START(UnityPerMaterial)
        float4 _BaseMap_ST;
        half _Metallic, _Smoothness, _Cutoff;
        CBUFFER_END
        struct A { float4 p : POSITION; float3 n : NORMAL; half4 c : COLOR; float2 uv : TEXCOORD1; UNITY_VERTEX_INPUT_INSTANCE_ID };
        ENDHLSL

        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _FORWARD_PLUS _CLUSTER_LIGHT_LOOP
            struct V { float4 p : SV_POSITION; float3 w : TEXCOORD0; half3 n : TEXCOORD1; float2 uv : TEXCOORD2; half4 fog : TEXCOORD3; half4 c : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            V vert (A v)
            {
                V o; UNITY_SETUP_INSTANCE_ID(v); UNITY_TRANSFER_INSTANCE_ID(v, o);
                o.w = TransformObjectToWorld(v.p.xyz); o.p = TransformWorldToHClip(o.w); o.n = TransformObjectToWorldNormal(v.n);
                o.uv = TRANSFORM_TEX(v.uv, _BaseMap); o.c = v.c;
                o.fog = half4(ComputeFogFactor(o.p.z), VertexLighting(o.w, o.n));
                return o;
            }
            half4 frag (V i, FRONT_FACE_TYPE side : FRONT_FACE_SEMANTIC) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half4 c = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv);
                clip(c.a - _Cutoff);
                half3 n = normalize(i.n) * IS_FRONT_VFACE(side, 1, -1);
                InputData d = (InputData)0;
                d.positionWS = i.w; d.normalWS = n; d.viewDirectionWS = GetWorldSpaceNormalizeViewDir(i.w);
                d.shadowCoord = TransformWorldToShadowCoord(i.w);
                d.fogCoord = i.fog.x; d.vertexLighting = i.fog.yzw; d.bakedGI = SampleSH(n);
                d.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.p); d.shadowMask = 1;
                SurfaceData s = (SurfaceData)0;
                s.albedo = c.rgb * i.c.rgb; s.metallic = _Metallic; s.smoothness = _Smoothness; s.occlusion = 1; s.alpha = 1;
                half4 lit = UniversalFragmentPBR(d, s);
                return half4(MixFog(lit.rgb, i.fog.x), 1);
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
                o.p = TransformWorldToHClip(ApplyShadowBias(TransformObjectToWorld(v.p.xyz), TransformObjectToWorldNormal(v.n), _LightDirection));
                #if UNITY_REVERSED_Z
                o.p.z = min(o.p.z, o.p.w * UNITY_NEAR_CLIP_VALUE);
                #else
                o.p.z = max(o.p.z, o.p.w * UNITY_NEAR_CLIP_VALUE);
                #endif
                o.uv = TRANSFORM_TEX(v.uv, _BaseMap);
                return o;
            }
            half4 frag (V i) : SV_Target { clip(SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).a - _Cutoff); return 0; }
            ENDHLSL
        }
    }
}
