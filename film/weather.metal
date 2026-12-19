// Transparent, depth-tested particles in fixed world cells. Recentring the
// cell volume only recycles distant, fully faded particles. Every lens and
// shutter sample sees the same trajectories in world space.
struct WeatherOut { float4 clip [[position]]; float2 uv; float4 tint; float4 params; };
vertex WeatherOut weatherV(uint i [[vertex_id]],uint j [[instance_id]],
                           constant View& v [[buffer(0)]],constant uint& mode [[buffer(1)]]) {
    WeatherOut o;
    o.clip=float4(0,0,-1,1);o.uv=0;o.tint=0;o.params=0;
    constant Frame& f=v.f;
    float t=f.eye.w;
    bool shower=mode==0, frost=mode==1, spring=mode==2;
    int side=shower?60:frost?52:28;
    float cell=shower?1.61f:frost?1.64f:2.f;
    int k=int(j);float3 ix=float3(k%side,(k/side)%side,k/(side*side));
    // Constant velocity defines the moving lattice. Each particle has
    // an independent phase of crosswind and fall oscillation.
    float3 vel=shower?float3(1.9,1.3,-16.7):frost?float3(1.18,.69,-1.65):float3(-1.64,-.51,-1.02);
    float3 wind=vel*(t-(shower?50.f:frost?151.f:spring?27.f:109.f));
    float3 block=floor((f.eye.xyz-wind)/cell)+ix-float(side/2);
    float3 seed=block+float3(97.88,188.75,34.17);
    float3 rnd=float3(hash31(seed),hash31(seed+18.489),hash31(seed.yzx+43.675));
    float variation=hash31(seed.zxy+8.23);
    float3 w=(block+rnd)*cell+wind;
    if(!shower) {
        float a=t*(1.45+variation)+rnd.x*31.4;
        float3 swirl=float3(sin(a),cos(a*1.61),sin(.85*a+.06*w.x));
        w+=swirl*(frost?.4f:.89f);
    }
    float3 vec=w-f.eye.xyz;
    float z=dot(vec,f.front.xyz);
    if(z<.16f || w.z<.09f)return o;
    float range=length(vec);
    float fade=(1.f-smoothstep(.54f,.97f,range/(cell*(.5f*side-1.f))))*smoothstep(.16f,.85f,range);
    if(fade<=0)return o;
    float chance=shower?f.weather.x:frost?f.weather.y:spring?f.season.x:f.season.y;
    if(!(shower||frost)){
        chance*=1.f-smoothstep(12.f,25.f,w.z);
        if(spring)chance*=1.f-smoothstep(52.f,130.f,length(w.xy-float2(331,-74)));
        else chance*=1.f-smoothstep(24.f,60.f,abs(w.y+117.f));
        chance*=1.f-smoothstep(7.f,14.f,w.z);
        if(variation<.63f)return o;
    }
    if(chance<.002f)return o;
    float2 xy=float2(dot(vec,f.right.xyz)/f.front.w,dot(vec,f.up.xyz))/f.right.w;
    if(any(abs(xy)>z*1.1+.3f))return o;
    float2 uv=float2((i==0||i==2||i==3)?-1:1,(i==0||i==1||i==4)?-1:1);
    float2 u=float2(1,0),a=float2(0,1);
    float size=(.46f+.54f*rnd.z)*(shower?.009f:frost?.026f:spring?.026f:.068f);
    // Subpixel streaks retain area by trading off opacity for width.
    float r=max(size,z*.00032f);
    if(shower){
        float2 d=float2(dot(vel,f.right.xyz),dot(vel,f.up.xyz))-xy*float2(f.front.w,1)*f.right.w/z*dot(vel,f.front.xyz);
        float h=length(d);
        a=d/max(.01f,h);u=float2(-a.y,a.x);
        a*=mix(.005f,.015f,rnd.y)*h;
    }else{
        float s=t*(1.26f+rnd.x*1.67f)+rnd.y*62.f;
        u=float2(cos(s),sin(s));a=float2(-u.y,u.x);
        a*=r*(frost?1.f:1.31f);
        if(!frost)u*=.11+.73*abs(cos(s*.64));
    }
    xy+=(u*r*uv.x+a*uv.y)/(float2(f.front.w,1)*f.right.w);
    float3 tint=shower?float3(.775,.881,.957):frost?float3(1.64,1.72,1.83):spring?float3(1.48,.655,.73):mix(float3(.82,.284,.022),float3(1.63,.98,.084),rnd.z);
    float alpha=fade*chance*(shower?.30f:frost?.88f:.86f)*min(1.f,size/r);
    if(!shower && !frost) alpha*=smoothstep(.08f,.9f,w.z);
    o.clip=float4(xy-v.pix.xy*z,NEAR,z);o.uv=uv;o.tint=float4(tint,alpha);
    o.params=float4(float(mode),variation,range,rnd.x);
    return o;
}
fragment float4 weatherF(WeatherOut i [[stage_in]]) {
    float d=dot(i.uv,i.uv);
    float mask=saturate(1.f-d);
    if(i.params.x<.5f) mask=powr(mask,.57f);
    else if(i.params.x<1.5f) mask=smoothstep(0.f,.72f,mask);
    else{
        float wave=(i.params.x>2.5f?.09f:.03f)*cos(6.f*atan2(i.uv.y,i.uv.x));
        mask=1.f-smoothstep(.63f,.87f,d+wave);
    }
    return float4(i.tint.rgb,i.tint.a*mask);
}
