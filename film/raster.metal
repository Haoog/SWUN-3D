enum Surface { Stone,Grass,Path,Road,Brick,Glass,Water,Leaf,Wood,Metal,Luminous,Paint,Roof,Trunk,Figure,Sport,Bark,City,Cityroof,Field,Lamp,Foliage,Marking,Panel,Curtain,Runway,Car,Bird,Blossom,Tile,Board,Deck,Track,Flag,Lightdot,Cloud };
struct Vert { packed_float3 p; uchar4 tint; char4 n; };
struct Out { float4 p [[position]]; float4 albedo [[flat]]; float3 n; float4 aux; float3 spray; };
struct Frag { float4 color [[color(0)]]; float4 normal [[color(1)]]; };
constant float NEAR=0.075f;
constant float PI_F=3.141592653589793f;
inline float3 toWorld(float3 p, Model m) {
    return m.base.xyz+float3(dot(m.matrix.xy,p.xy),dot(m.matrix.zw,p.xy),p.z*m.meta.x);
}
inline float luma(float3 c){return dot(c,float3(.2126,.7152,.0722));}
inline float sq(float x){return x*x;}
inline float3 unit(float3 a){return a*rsqrt(max(.0000001f,dot(a,a)));}
inline float hash21(float2 p){
    float3 q=fract(p.xyx*float3(.1031,.1030,.0973));
    q+=dot(q,q.yzx+33.33f);return fract((q.x+q.y)*q.z);
}
inline float h11(float a){float t=fract(a*.1031);t*=t+33.33;return fract(t*(t+t));}
inline float hash31(float3 p){
    float3 q=fract(p*.1031f);q+=dot(q,q.zyx+31.32f);return fract((q.x+q.y)*q.z);
}
inline float noise2(float2 x){
    float2 st=floor(x),f=fract(x); f=f*f*(3-2*f);
    return mix(mix(hash21(st),hash21(st+float2(1,0)),f.x),mix(hash21(st+float2(0,1)),hash21(st+1.f),f.x),f.y);
}
inline float noise3(float3 p){
    float3 i=floor(p),f=fract(p);f=f*f*(3-2*f);
    float2 u=i.xy+float2(53,157)*i.z;
    float4 a=float4(hash21(u),hash21(u+float2(1,0)),hash21(u+float2(0,1)),hash21(u+1));
    u+=float2(53,157);
    float4 b=float4(hash21(u),hash21(u+float2(1,0)),hash21(u+float2(0,1)),hash21(u+1));
    float4 s=mix(a,b,f.z);return mix(mix(s.x,s.y,f.x),mix(s.z,s.w,f.x),f.y);
}
inline float fbm(float2 p) {
    constexpr float2x2 rot=float2x2(float2(1.64,1.23),float2(-1.23,1.64));
    float f=noise2(p)*.52;
    p=rot*p; f+=noise2(p)*.255;
    p=rot*p; f+=noise2(p)*.132;
    p=rot*p; f+=noise2(p)*.066;
    p=rot*p; f+=noise2(p)*.027;
    return f;
}
inline float3 projected(float3 w, constant View& v) {
    float4 p=float4(w,1);return float3(dot(v.sx,p),dot(v.sy,p),dot(v.sz,p));
}
inline float3 deformed(Vert b,Model m,constant View& v,bool shadow, thread float3& normal) {
    float3 q=b.p;float t=v.f.eye.w;
    int family=int(m.base.w);
    if(family==10 || family==11){
        int tag=int(b.n.w);
        float cycle=m.move.x;
        // Open the umbrellas as the shower arrives. A bent arm carries the
        // handle; all attachments inherit the shoulder motion on each stride.
        float unfold=family==10 && m.move.w>.134f ?
            smoothstep(.025f+.30f*m.move.w,.29f+.30f*m.move.w,v.f.season.w) : 0.f;
        bool canopy=unfold>.001f;
        if(tag==14 && !canopy)return float3(0.f,0.f,-5000.f);
        if(canopy && (tag==10||tag==11||tag==14)){
            float3 ref=float3(0,.175f,1.390f);
            float3 dummy=0;
            float3 shoulder=poseStudent(ref,dummy,2,cycle,false);
            float3x3 upper=studentSagittal(-.16f)*studentRoll(.138f);
            float3 elbow=shoulder+upper*float3(0,0,-.286f);
            float3x3 lower=studentSagittal(2.05f);
            if(tag==14) {
                q-=float3(.206,.213,1.234);
                q.xy*=smoothstep(.46f,.96f,unfold);
                q.z*=smoothstep(.04f,.57f,unfold);
                q+=elbow+lower*float3(0,0,-.278f);
            }else{
                float3 freeN=normal,freeQ=poseStudent(q,freeN,tag,cycle,false);
                float3 holding=tag==10 ? studentRigid(q,normal,ref,shoulder,upper) :
                       studentRigid(q,normal,ref-float3(0,0,.286f),elbow,lower);
                float reach=smoothstep(0.f,.43f,unfold);
                q=mix(freeQ,holding,reach);normal=mix(freeN,normal,reach);
            }
        } else {
            q=poseStudent(q,normal,tag,cycle,family==11);
        }
    }
    if(family==15 || family==16)q=trainingPose(q,normal,int(b.n.w),m,t);
    if(family==12 && b.n.w==1) {
        float2 hub=float2(copysign(1.34f,q.x),.322f);
        float a=m.move.x;
        float2x2 rot=float2x2(float2(cos(a),-sin(a)),float2(sin(a),cos(a)));
        q.xz=rot*(q.xz-hub)+hub;normal.xz=rot*normal.xz;
    }
    if(family==14) {
        float phase=m.move.x,side=sign(q.y);
        float elbow=max(0.f,abs(q.y)-.028f);
        float twist=max(0.f,abs(q.y)-.143f);
        float angle=.073f+m.move.w*(.65f*sin(phase)+.088f*sin(2.f*phase));
        float outer=angle-.08f+.40f*m.move.w*sin(phase-1.37);
        q.z+=sin(angle)*(elbow-twist)+sin(outer)*twist;
        q.y+=side*((cos(angle)-1.f)*(elbow-twist)+(cos(outer)-1.f)*twist);
        float3x3 body=studentSagittal(m.move.y)*studentRoll(m.move.z);
        q=body*q;normal=body*normal;
    }
    if(family==13) {
        float day=smoothstep(19.f,122.f,t)-smoothstep(143.f,170.f,t);
        float a=(m.move.y>.5f?4.1015f:49.218f)*day;
        float2x2 rot=float2x2(float2(cos(a),-sin(a)),float2(sin(a),cos(a)));
        if (m.move.x>.5f) {
            q.xz=rot*(q.xz-float2(17.62,28.9))+float2(17.62,28.9);
            normal.xz=rot*normal.xz;
        }else {
            q.yz=transpose(rot)*(q.yz-float2(-38.5,28.9))+float2(-38.5,28.9);
            normal.yz=transpose(rot)*normal.yz;
        }
    }
    if(family==1 && !shadow){
        float step=sin(t*3.595378f+m.meta.w*6.138f)*.014;
        q.x+=step*saturate((q.z-.85f)*1.1f);q.z+=abs(step)*.43*smoothstep(.2f,1.f,q.z);
    }
    float3 p=toWorld(q,m);
    if((family==2||family==8)&&!shadow&&p.z>1.15f){
        float phase=dot(m.base.xy,float2(.21,.084));
        float wind=.72*sin(t*1.5358897f+phase)+.28*sin(t*2.3736478f+phase+.85*p.z);
        p.xy+=float2(.006,.0035)*wind*max(0.f,p.z-1.15f)*v.f.film.w;
    }
    if(family==9){
        float u=max(.0f,(p.x-605.062f)/3.63f);
        p.y+=u*(.36f*sin(3.7f*u-t*3.14159265f)+.116f*sin(8.f*u-t*4.29350996f+.52f*p.z));
        p.z+=u*(.085f*cos(9.88f*u-t*2.687807f)+.04f*sin(p.z*4.f-t*3.14159265f));
    }
    return p;
}
vertex float4 shadowV(uint i [[vertex_id]],uint j [[instance_id]],device const Vert* verts [[buffer(0)]],device const Model* models [[buffer(1)]],constant View& v [[buffer(2)]]) {
    float3 dummy=0;return float4(projected(deformed(verts[i],models[j],v,true,dummy),v),1);
}
vertex Out sceneV(uint i [[vertex_id]],uint j [[instance_id]],device const Vert* verts [[buffer(0)]],device const Model* models [[buffer(1)]],constant View& v [[buffer(2)]]) {
    Model m=models[j]; Vert b=verts[i]; float3 n=float3(b.n.xyz)/127.f;float3 w=deformed(b,m,v,false,n);
    float3 d=w-v.f.eye.xyz;
    float z=dot(d,v.f.front.xyz);
    float2 xy=float2(dot(d,v.f.right.xyz)/v.f.front.w,dot(d,v.f.up.xyz))/v.f.right.w;
    n=float3(m.meta.y*n.x-m.meta.z*n.y,m.meta.z*n.x+m.meta.y*n.y,n.z);
    Out o;o.p=float4(xy-z*v.pix.xy,NEAR,z);o.albedo=float4(b.tint)/255.f;
    o.n=n;o.aux=float4(w.z,fract(m.meta.w*.61803399f+dot(m.base.xy,float2(.171,.672))),float(b.n.w),m.base.w);
    if(b.tint.w==Glass || b.tint.w==Curtain) {
        float sheet=(float(as_type<uchar>(b.n.w))-31.5f)/224.f;
        o.aux.y=fract(sheet+o.aux.y);
    }
    // Reserve 40..53 in the G-buffer material byte for coherent tree colours.
    // The geometry is unchanged, including the four corner indices of a spray.
    if((m.base.w==2.f || m.base.w==8.f) && (b.tint.w==Leaf || b.tint.w==Foliage))
        o.albedo.w=(40.f+2.f*m.move.w+(b.tint.w==Foliage ? 1.f:0.f))/255.f;
    o.spray=0;
    if(m.base.w==8){
        int corner=int(b.n.w);
        o.spray=float3((corner==1||corner==2)?1.f:-1.f,corner>1?1.f:0.f,1.f-smoothstep(m.move.x*.72f,m.move.x,z));
    }
    return o;
}
fragment Frag sceneF(Out i [[stage_in]],constant View& v [[buffer(2)]]) {
    if(v.tune.x<-.5f && i.aux.x<v.tune.w+.002f)discard_fragment();
    float4 color=i.albedo;
    float3 n=i.n;
    if(i.aux.w>7.5f && i.aux.w<8.5f){
        float2 q=i.spray.xy;
        float along=q.y;
        q.x+=.079f*sin(4.8f*q.y);
        float stem=abs(q.x);
        float offset=q.x<0.f?.28f:0.f;
        float u=q.y-.198f*stem;
        float row=floor(u*6.5f+offset);
        float a=hash21(float2(row,i.aux.y*988.3f));
        float span=(.34f+.26f*sin(PI_F*saturate(u)))*(.75f+.58f*a);
        float2 e=float2((stem-span*.63f)/(span*.77f),(fract(u*6.5f+offset)-.5f)*1.86f);
        float b=dot(e,e);
        if(u<.0f || (b>i.spray.z&&stem>.029f*(1.f-along)*i.spray.z))discard_fragment();
        color.rgb*=.884f+.14f*along+.16f*a-.105f*abs(e.y);
        n+=.27f*float3(e.x,e.y,.9f);
    }
    return {color,float4(.5+.5*unit(n),i.aux.y)};
}
