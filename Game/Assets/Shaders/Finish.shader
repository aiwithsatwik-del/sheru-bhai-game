// For ChatGPT's bike, car, fountain and palm. Their colours are stored in the mesh, so one material covers
// many finishes without big pictures. The leaf, bark and lotus pictures use the second UV set. Fine detail
// (panel gaps, dirt, worn edges) uses the first set and is multiplied with the colours.
// Buildings use it the other way round: the repeating picture is on the first UVs, and the second set carries
// ChatGPT's baked picture. Rooms have their baked light there instead: red is daylight, green is lamp light.
// Red is soft shadow, green is worn edges, blue is dirt in corners.
Shader "Sheru/Finish"
{
    Properties
    {
        _BaseMap ("Picture (second UVs)", 2D) = "white" {}
        [Toggle(_DETAIL)] _UseDetail ("Use detail pictures", Float) = 0
        [Toggle(_BUILDING)] _UseBake ("The picture is a building bake", Float) = 0
        [Toggle(_ROOM)] _UseRoom ("The picture is baked room light", Float) = 0
        _MeshPaint ("Rooms: use the colours in the mesh", Range(0,1)) = 1
        _UseMask ("Rooms: use the metal picture", Range(0,1)) = 1
        _Tint ("Tint for buildings", Color) = (1,1,1,1)
        _Polish ("Least smoothness for buildings", Range(0,1)) = 0
        _DetailMap ("Detail colour (first UVs)", 2D) = "white" {}
        [Normal] _BumpMap ("Detail normal (first UVs)", 2D) = "bump" {}
        _BumpPower ("Detail normal strength", Range(0,3)) = 1
        _MaskMap ("Metal, shadow, smoothness (first UVs)", 2D) = "white" {}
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
        TEXTURE2D(_DetailMap); SAMPLER(sampler_DetailMap); TEXTURE2D(_BumpMap); SAMPLER(sampler_BumpMap); TEXTURE2D(_MaskMap);
        CBUFFER_START(UnityPerMaterial)
        float4 _BaseMap_ST;
        half4 _Tint;
        half _Metallic, _Smoothness, _Cutoff, _Polish, _BumpPower, _MeshPaint, _UseMask;
        CBUFFER_END
        half4 _RoomDay, _RoomLamp;          // set by World.cs, so rooms follow the time of day
        struct A { float4 p : POSITION; float3 n : NORMAL; half4 c : COLOR; float4 t : TANGENT; float2 uv0 : TEXCOORD0; float2 uv : TEXCOORD1; UNITY_VERTEX_INPUT_INSTANCE_ID };
        ENDHLSL

        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma shader_feature_local _DETAIL
            #pragma shader_feature_local_fragment _ _BUILDING _ROOM
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            struct V { float4 p : SV_POSITION; float3 w : TEXCOORD0; half3 n : TEXCOORD1; float2 uv : TEXCOORD2; half4 fog : TEXCOORD3; half4 c : COLOR;
                #if defined(_DETAIL)
                float2 uv0 : TEXCOORD4; half4 t : TEXCOORD5;
                #endif
                UNITY_VERTEX_INPUT_INSTANCE_ID };
            V vert (A v)
            {
                V o; UNITY_SETUP_INSTANCE_ID(v); UNITY_TRANSFER_INSTANCE_ID(v, o);
                o.w = TransformObjectToWorld(v.p.xyz); o.p = TransformWorldToHClip(o.w); o.n = TransformObjectToWorldNormal(v.n);
                o.uv = TRANSFORM_TEX(v.uv, _BaseMap); o.c = v.c;
                #if defined(_DETAIL)
                o.uv0 = v.uv0; o.t = half4(TransformObjectToWorldDir(v.t.xyz), v.t.w * GetOddNegativeScale());
                #endif
                o.fog = half4(ComputeFogFactor(o.p.z), VertexLighting(o.w, o.n));
                return o;
            }
            half4 frag (V i, FRONT_FACE_TYPE side : FRONT_FACE_SEMANTIC) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half4 c = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv);
                clip(c.a - _Cutoff);
                half metallic = _Metallic, smoothness = _Smoothness, shadow = 1;
                half3 n = normalize(i.n);
                half3 paint = i.c.rgb;
                #if defined(_BUILDING)
                half3 bake = c.rgb;
                c = half4(_Tint.rgb, 1);
                paint = 1;
                #elif defined(_ROOM)
                half2 baked = c.rg * c.rg * 4;
                c = half4(_Tint.rgb, 1);
                paint = lerp(1, paint, _MeshPaint);
                #endif
                #if defined(_DETAIL)
                c.rgb *= SAMPLE_TEXTURE2D(_DetailMap, sampler_DetailMap, i.uv0).rgb;
                half4 mask = SAMPLE_TEXTURE2D(_MaskMap, sampler_DetailMap, i.uv0);
                #if defined(_ROOM)
                metallic = lerp(metallic, mask.r, _UseMask); smoothness = lerp(smoothness, mask.a, _UseMask); shadow = lerp(1, mask.g, _UseMask);
                #else
                metallic = mask.r; shadow = mask.g; smoothness = mask.a;
                #endif
                half3 bump = UnpackNormalScale(SAMPLE_TEXTURE2D(_BumpMap, sampler_BumpMap, i.uv0), _BumpPower);
                n = normalize(TransformTangentToWorld(bump, half3x3(i.t.xyz, cross(n, i.t.xyz) * i.t.w, n)));
                #endif
                #if defined(_BUILDING)
                c.rgb = lerp(c.rgb, c.rgb * half3(.62, .55, .47), bake.b * .55);
                c.rgb = lerp(c.rgb, c.rgb * 1.18 + .03, bake.g * .6);
                c.rgb *= lerp(.72, 1, bake.r);              // the sun is bright here, so contact shadows need a little help
                shadow *= bake.r;
                smoothness = max(smoothness, _Polish) * (1 - .4 * bake.b);
                #endif
                n *= IS_FRONT_VFACE(side, 1, -1);
                InputData d = (InputData)0;
                d.positionWS = i.w; d.normalWS = n; d.viewDirectionWS = GetWorldSpaceNormalizeViewDir(i.w);
                d.shadowCoord = TransformWorldToShadowCoord(i.w);
                d.fogCoord = i.fog.x; d.vertexLighting = i.fog.yzw; d.bakedGI = SampleSH(n);
                d.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.p); d.shadowMask = 1;
                #if defined(_ROOM)
                d.bakedGI = baked.r * _RoomDay.rgb + baked.g * _RoomLamp.rgb;
                #endif
                SurfaceData s = (SurfaceData)0;
                s.albedo = c.rgb * paint; s.metallic = metallic; s.smoothness = smoothness; s.occlusion = shadow; s.alpha = 1;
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
