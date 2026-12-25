Shader "Cafe/Soft" {
 SubShader { Tags { "Queue"="Transparent" "RenderType"="Transparent" }
 Pass { ZWrite Off Cull Off Blend SrcAlpha OneMinusSrcAlpha
 CGPROGRAM
 #pragma vertex vert
 #pragma fragment frag
 #include "UnityCG.cginc"
 struct V {float4 pos:POSITION; fixed4 col:COLOR; float2 uv:TEXCOORD0;};
 struct F {float4 pos:SV_POSITION; fixed4 col:COLOR; float2 uv:TEXCOORD0;};
 F vert(V a){F o; o.pos=UnityObjectToClipPos(a.pos); o.col=a.col; o.uv=a.uv*2-1;return o;}
 fixed4 frag(F i):SV_Target{float k=saturate(1-dot(i.uv,i.uv));return fixed4(i.col.rgb,i.col.a*k*k);}
 ENDCG
 } }
}
