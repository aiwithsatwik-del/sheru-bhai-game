Shader "Sheru/RailExterior"
{
 Properties { _BaseMap("Baked colour",2D)="white"{} _Office("Office",Float)=0 }
 SubShader
 {
  Tags {"RenderPipeline"="UniversalPipeline" "RenderType"="Opaque"}
  Pass
  {
   Cull Off
   HLSLPROGRAM
   #pragma vertex vert
   #pragma fragment frag
   #pragma multi_compile_fog
   #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
   #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
   #include "Office.hlsl"
   TEXTURE2D(_BaseMap);SAMPLER(sampler_BaseMap);
   CBUFFER_START(UnityPerMaterial)
   half _Office;
   CBUFFER_END
   struct A {float4 pos:POSITION;half3 n:NORMAL;half4 color:COLOR;float2 uv:TEXCOORD0;};
   struct V {float4 p:SV_POSITION;float3 w:TEXCOORD0;float2 uv:TEXCOORD1;half3 n:TEXCOORD2;half4 color:COLOR;half fog:TEXCOORD3;};
   V vert(A i){
    V o;
    o.w=TransformObjectToWorld(i.pos.xyz);
    o.p=TransformWorldToHClip(o.w);
    o.n=TransformObjectToWorldNormal(i.n);
    o.color=i.color;
    o.fog=ComputeFogFactor(o.p.z);
    o.uv=i.uv;
    return o;
   }
   half4 frag(V i):SV_Target
   {
    half3 n=normalize(i.n);
    if(_Office>.5 && abs(n.y)<.68 && _OfficeReady>.5)
       return OfficeGlass(i.uv,i.w,n,i.fog,floor(GetObjectToWorldMatrix()[0].w*.19));
    half3 b=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,i.uv).rgb*i.color.rgb;
    Light sun=GetMainLight();
    half3 l=max(SampleSH(n),half3(.15,.17,.22))+sun.color*(.63*saturate(dot(n,sun.direction)));
    return half4(MixFog(b*(l+i.color.a*_OfficeDusk),i.fog),1);
   }
   ENDHLSL
  }
 }
}
