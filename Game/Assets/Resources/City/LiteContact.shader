Shader "Sheru/LiteContact"
{
    SubShader
    {
        Tags {"Queue"="Transparent-80" "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline"}
        Pass
        {
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off
            Offset -1,-1
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct V {float4 p:SV_POSITION; half2 uv:TEXCOORD0;};
            V vert(float4 p:POSITION, half2 uv:TEXCOORD0)
            {
                V o;
                o.p=TransformObjectToHClip(p.xyz);
                o.uv=uv;
                return o;
            }
            half4 frag(V i):SV_Target
            {
                half shade=saturate(1-dot(i.uv,i.uv));
                return half4(.027,.017,.013,.54*shade*shade);
            }
            ENDHLSL
        }
    }
}
