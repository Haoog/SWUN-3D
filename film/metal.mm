// Native, headless, deterministic offline frame renderer for macOS.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <simd/simd.h>
#include <cmath>
#include <vector>
#include <cstdio>
#include <chrono>
#include <algorithm>
#include <cstring>
#include <string>
#include <memory>
using namespace simd;
#include "shared.h"
#include "motions.hpp"
#include "radiance.hpp"
using namespace std;
using Tex = id<MTLTexture>;
using Buffer = id<MTLBuffer>;
using Cmd = id<MTLCommandBuffer>;
using Pipeline = id<MTLRenderPipelineState>;
using Kernel = id<MTLComputePipelineState>;
struct Group {uint32_t start,count,first,ninst;};
struct GBuffer {Tex color,normal,z,lit; int w,h;};
static_assert(sizeof(Frame)==128&&sizeof(View)==224&&sizeof(Model)==80);
static double clockS() {
    return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count();
}
static int option(const char*env,int def=0){return getenv(env)?atoi(getenv(env)):def;}
static void fail(NSString *reason){fprintf(stderr,"%s\n",reason.UTF8String);exit(2);}
static NSData *readData(const string& path) {
    NSData *b=[NSData dataWithContentsOfFile:@(path.c_str()) options:NSDataReadingMappedIfSafe error:nil];
    if(!b)fail([NSString stringWithFormat:@"Unable to read %s",path.c_str()]);
    return b;
}
static NSString *source(const char *path){
    NSString *s=[NSString stringWithContentsOfFile:@(path) encoding:NSUTF8StringEncoding error:nil];
    if(!s)fail([NSString stringWithFormat:@"Shader source %s not found",path]);
    return s;
}
static float4 plane(float3 n,float3 centre,float offset=0.f){return make_float4(n,offset-dot(centre,n));}
static inline bool visible(const Frame& f,const Model& I,bool mirror){
    float3 d=I.bound.xyz-f.eye.xyz;
    float r=I.bound.w+1.3f;
    float t=dot(d,f.front.xyz);
    float v=f.right.w,u=v*f.front.w;
    if(t < -r || fabsf(dot(d,f.right.xyz))>u*t+r*sqrtf(1.f+u*u) || fabsf(dot(d,f.up.xyz))>v*t+r*sqrtf(1.f+v*v))return false;
    int kind=I.base.w;
    if((kind==4&&t>205)||(kind==1&&t>410)||(kind==8&&t>I.move.x+10)||(kind==5&&t>690))return false;
    if(mirror&&(kind==6||kind==4||kind==8||(kind==1&&t>115)||I.bound.z+r<0.1f))return false;
    return true;
}
struct Engine {
    int w,h,samples,quality,shadowSize,skySize;
    id<MTLDevice> device;
    id<MTLCommandQueue> queue;
    id<MTLLibrary> lib;
    id<MTLDepthStencilState> ztest;
    Pipeline gpipe,zpipe,sleet;
    id<MTLDepthStencilState> transparentDepth;
    Kernel light,post,finalize,blur;
    Buffer vertices,lights,readback;
    NSData *groupData,*modelData;
    float4 closeFit={};
    Tex shadow,nearZ,canopy,accum,output,clouds,flare0,flare1,flare2,flare3;
    GBuffer g,ref;
    int ngroups,nmodels;
    const Group *groups;
    const Model *models;
    bool initialized=false;
    vector<Model> selected;
    vector<uint32_t> selectedCounts;
    Tex alloc(int ww,int hh,MTLPixelFormat fmt,MTLTextureUsage usage) {
        auto d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:fmt width:ww height:hh mipmapped:NO];
        d.usage=usage; d.storageMode=MTLStorageModePrivate;
        Tex t=[device newTextureWithDescriptor:d];
        if(!t)fail(@"Metal texture allocation failed");
        return t;
    }
    Tex target(int ww,int hh,MTLPixelFormat fmt){
        return alloc(ww,hh,fmt,MTLTextureUsageRenderTarget|MTLTextureUsageShaderRead);
    }
    Tex writable(int ww,int hh,MTLPixelFormat fmt=MTLPixelFormatRGBA16Float){
        return alloc(ww,hh,fmt,MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite);
    }
    GBuffer makeG(int ww,int hh){
        return {target(ww,hh,MTLPixelFormatRGBA8Unorm),target(ww,hh,MTLPixelFormatRGBA8Unorm),
                target(ww,hh,MTLPixelFormatDepth32Float),alloc(ww,hh,MTLPixelFormatRGBA16Float,MTLTextureUsageShaderRead|MTLTextureUsageShaderWrite|MTLTextureUsageRenderTarget),ww,hh};
    }
    Kernel kernel(NSString *name){
        NSError *e=nil;
        auto k=[device newComputePipelineStateWithFunction:[lib newFunctionWithName:name] error:&e];
        if(!k)fail([e localizedDescription]);return k;
    }
    Pipeline pipe(NSString *name,NSString *frag){
        auto d=[MTLRenderPipelineDescriptor new];
        d.vertexFunction=[lib newFunctionWithName:name];
        if(frag) {
            d.fragmentFunction=[lib newFunctionWithName:frag];
            d.colorAttachments[0].pixelFormat=MTLPixelFormatRGBA8Unorm;
            d.colorAttachments[1].pixelFormat=MTLPixelFormatRGBA8Unorm;
        }
        d.depthAttachmentPixelFormat=MTLPixelFormatDepth32Float;
        NSError *e=nil;
        auto p=[device newRenderPipelineStateWithDescriptor:d error:&e];
        if(!p)fail([e localizedDescription]);return p;
    }
    void weatherInit(){
        auto d=[MTLRenderPipelineDescriptor new];
        d.vertexFunction=[lib newFunctionWithName:@"weatherV"];d.fragmentFunction=[lib newFunctionWithName:@"weatherF"];
        auto a=d.colorAttachments[0];a.pixelFormat=MTLPixelFormatRGBA16Float;a.blendingEnabled=YES;
        a.rgbBlendOperation=MTLBlendOperationAdd;a.alphaBlendOperation=MTLBlendOperationAdd;
        a.sourceRGBBlendFactor=MTLBlendFactorSourceAlpha;
        a.destinationRGBBlendFactor=MTLBlendFactorOneMinusSourceAlpha;
        a.sourceAlphaBlendFactor=MTLBlendFactorZero;a.destinationAlphaBlendFactor=MTLBlendFactorOne;
        d.depthAttachmentPixelFormat=MTLPixelFormatDepth32Float;
        NSError *e=nil;sleet=[device newRenderPipelineStateWithDescriptor:d error:&e];
        if(!sleet)fail([e localizedDescription]);
        auto test=[MTLDepthStencilDescriptor new];test.depthWriteEnabled=NO;test.depthCompareFunction=MTLCompareFunctionGreater;
        transparentDepth=[device newDepthStencilStateWithDescriptor:test];
    }
    void particles(Cmd cb,View v){
        auto f=v.f;
        if(f.weather.x+f.weather.y+f.season.x+f.season.y<.001f)return;
        auto d=[MTLRenderPassDescriptor renderPassDescriptor];
        auto a=d.colorAttachments[0];a.texture=g.lit; a.storeAction=MTLStoreActionStore; a.loadAction=MTLLoadActionLoad;
        d.depthAttachment.texture=g.z;d.depthAttachment.loadAction=MTLLoadActionLoad;d.depthAttachment.storeAction=MTLStoreActionStore;
        auto enc=[cb renderCommandEncoderWithDescriptor:d];
        [enc setRenderPipelineState:sleet];[enc setDepthStencilState:transparentDepth];
        [enc setVertexBytes:&v length:sizeof(v) atIndex:0];
        float intensity[4]={f.weather.x,f.weather.y,f.season.x,f.season.y};
        for(unsigned mode=0;mode<4;mode++){
            if(intensity[mode]<.001f)continue;
            int n=mode==0?60:mode==1?52:28;
            [enc setVertexBytes:&mode length:sizeof(mode) atIndex:1];
            [enc drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:6 instanceCount:n*n*n];
        }
        [enc endEncoding];
    }
    void loadSkies(){
        MTLTextureDescriptor *d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA16Float width:4096 height:1024 mipmapped:NO];
        d.usage=MTLTextureUsageShaderRead;d.storageMode=MTLStorageModeShared;
        d.textureType=MTLTextureType2DArray;d.arrayLength=4;
        clouds=[device newTextureWithDescriptor:d];
        const char *maps[4]={"kloofendal_48d_partly_cloudy_puresky","overcast_soil_puresky","wasteland_clouds_puresky","qwantani_dusk_1_puresky"};
        const float gain[4]={.737f,.582f,.563f,.164f};
        for(int k=0;k<4;k++){
            Environment env;
            env.load(string("work/skies/")+maps[k]+".hdr",gain[k]);
            [clouds replaceRegion:MTLRegionMake2D(0,0,4096,1024) mipmapLevel:0 slice:k withBytes:env.pixels.data() bytesPerRow:4096*8 bytesPerImage:4096*8*1024];
        }
    }
    void init(string root,int ww,int hh,int ns,int fast){
        w=ww;h=hh;samples=ns;quality=fast;
        device=MTLCreateSystemDefaultDevice();
        if(!device)fail(@"Metal device unavailable");
        queue=[device newCommandQueue];
        NSError *err=nil;
        auto src=[NSString stringWithFormat:@"#include <metal_stdlib>\nusing namespace metal;\n%@\n%@\n%@\n%@\n",source("film/shared.h"),source("film/raster.metal"),source("film/sky.metal"),source("film/light.metal")];
        auto actorSource=[NSString stringWithFormat:@"%@\n%@\nstruct Vert {",source("film/walkcycle.metal"),source("film/training.metal")];
        src=[src stringByReplacingOccurrencesOfString:@"struct Vert {" withString:actorSource];
        src=[src stringByAppendingString:source("film/weather.metal")];
        lib=[device newLibraryWithSource:src options:nil error:&err];
        if(!lib)fail([err localizedDescription]);
        if(err)fprintf(stderr,"%s\n",err.localizedDescription.UTF8String);
        auto depth=[MTLDepthStencilDescriptor new];depth.depthCompareFunction=MTLCompareFunctionGreater;depth.depthWriteEnabled=YES;
        ztest=[device newDepthStencilStateWithDescriptor:depth];
        weatherInit();gpipe=pipe(@"sceneV",@"sceneF");zpipe=pipe(@"shadowV",nil);
        light=kernel(@"lightScene");post=kernel(@"addExposure");finalize=kernel(@"resolveFrame");blur=kernel(@"spread");
        loadSkies();
        flare0=writable(w/4,h/4);flare1=writable(w/12,h/12);
        flare2=writable(w/36,h/36);flare3=writable(w/108,h/108);
        auto lt=readData(root+"/lights.bin");
        lights=[device newBufferWithBytes:lt.bytes length:lt.length options:MTLResourceStorageModeShared];
        auto data=readData(root+"/v.bin");
        vertices=[device newBufferWithBytes:data.bytes length:data.length options:MTLResourceStorageModeShared];
        modelData=readData(root+"/i.bin");groupData=readData(root+"/d.bin");
        ngroups=groupData.length/sizeof(Group);nmodels=modelData.length/sizeof(Model);
        models=(const Model*)modelData.bytes;groups=(const Group*)groupData.bytes;
        selected.reserve(nmodels);selectedCounts.resize(ngroups);
        shadowSize=option("SHADOW",fast?4096:8192);skySize=option("CANOPY",fast?3072:6144);
        shadow=target(shadowSize,shadowSize,MTLPixelFormatDepth32Float);
        int nearSize=option("FINE_SHADOW",fast?2048:4608);
        nearZ=target(nearSize,nearSize,MTLPixelFormatDepth32Float);
        canopy=target(skySize,skySize,MTLPixelFormatDepth32Float);
        g=makeG(w,h); ref=makeG(std::max(240,w*2/3),std::max(132,h*2/3));
        accum=writable(w,h);output=writable(w,h,MTLPixelFormatRGBA8Unorm);
        readback=[device newBufferWithLength:((w*4+255)&~255)*h options:MTLResourceStorageModeShared];
        fprintf(stderr,"[%s] %dx%d | %d samples | %d families | %d instances | %.0f MiB allocated\n",
            device.name.UTF8String,w,h,samples,ngroups,nmodels,device.currentAllocatedSize/1048576.);
    }
    void draw(Cmd cb,View v,GBuffer *t,Tex depth,bool mirror=false) {
        const auto& f=v.f;
        selected.clear();
        for(int j=0;j<ngroups;++j){
            const Group& g=groups[j];
            uint32_t prev=selected.size();
            for(int k=g.first;k<g.first+g.ninst;++k) {
                Model m=models[k];
                if((m.base.w>=10.f && m.base.w<=12.f)||(m.base.w>=14.f && m.base.w<=16.f)){
                    advance(m,f.eye.w);
                    if(m.base.z < -4000.f)continue;
                    if(t&&m.base.w!=12.f&&length_squared(m.bound.xyz-f.eye.xyz)>430.f*430.f)continue;
                }
                if(t&&!visible(f,m,mirror))continue;
                if(!t && (m.base.w==8||m.base.w==6||(depth==canopy&&(m.base.w==1||m.base.w>=10))))continue;
                if(depth==nearZ) {
                    float4 p=make_float4(m.bound.xyz,1.f);
                    if(std::abs(dot(v.sx,p))>1+m.bound.w/89.f||
                       std::abs(dot(v.sy,p))>1+m.bound.w/89.f)continue;
                }
                selected.push_back(m);
            }
            selectedCounts[j]=(uint32_t)selected.size()-prev;
        }
        if(!selected.size())fail(@"Empty render pass");
        auto buf=[device newBufferWithBytes:selected.data() length:selected.size()*sizeof(Model) options:MTLResourceStorageModeShared];
        auto d=[MTLRenderPassDescriptor renderPassDescriptor];
        if(t){
            for(int i=0;i<2;++i) {
                auto a=d.colorAttachments[i];a.texture=i?t->normal:t->color;
                a.loadAction=MTLLoadActionClear;a.storeAction=MTLStoreActionStore;
                a.clearColor=MTLClearColorMake(0,0,0,0);
            }
        }
        d.depthAttachment.texture=depth;d.depthAttachment.clearDepth=0;d.depthAttachment.loadAction=MTLLoadActionClear;d.depthAttachment.storeAction=MTLStoreActionStore;
        auto enc=[cb renderCommandEncoderWithDescriptor:d];
        [enc setRenderPipelineState:t?gpipe:zpipe];
        [enc setDepthStencilState:ztest];
        [enc setCullMode:MTLCullModeNone];
        [enc setVertexBuffer:vertices offset:0 atIndex:0];[enc setVertexBuffer:buf offset:0 atIndex:1];[enc setVertexBytes:&v length:sizeof(v) atIndex:2];
        if(t)[enc setFragmentBytes:&v length:sizeof(v) atIndex:2];
        if(!t)[enc setDepthBias:-0.01f slopeScale:-1.05f clamp:-0.0003];
        NSUInteger first=0;
        for(int j=0;j<ngroups;++j) {
            if(!selectedCounts[j])continue;
            const Group& g=groups[j];
            [enc drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:g.start vertexCount:g.count instanceCount:selectedCounts[j] baseInstance:first];
            first+=selectedCounts[j];
        }
        [enc endEncoding];
    }
    void compute(Cmd cb,Kernel k,View v,int width,int height,NSArray<id<MTLTexture>> *textures) {
        auto enc=[cb computeCommandEncoder];
        [enc setComputePipelineState:k];[enc setBytes:&v length:sizeof(v) atIndex:0];
        if(k==light)[enc setBuffer:lights offset:0 atIndex:1];
        for(NSUInteger i=0;i<textures.count;i++)[enc setTexture:textures[i] atIndex:i];
        [enc dispatchThreads:MTLSizeMake(width,height,1) threadsPerThreadgroup:MTLSizeMake(16,8,1)];
        [enc endEncoding];
    }
    View view(Frame f) {
        View v={};v.f=f;
        float3 C=make_float3(340,170,12),S=normalize(f.sun.xyz),R=normalize(cross(make_float3(0,0,1),S)),U=cross(S,R);
        v.sx=plane(R*(2.f/1620),C);v.sy=plane(U*(2.f/1500),C);v.sz=plane(S/1900.f,C,.5f);
        v.tune=make_float4(0,quality,0,.11f);
        return v;
    }
    void shadows(Cmd cb,View v){
        if(!initialized) {
            View h=v;
            h.sx=make_float4(2.f/1450,0,0,-340*2.f/1450);h.sy=make_float4(0,2.f/1450,0,-170*2.f/1450);h.sz=make_float4(0,0,1.f/160,.1f);
            draw(cb,h,nullptr,canopy);initialized=true;
        }
        if(v.pix.z==0) {
            draw(cb,v,nullptr,shadow);
            View close=v;
            close.sx*=closeFit.x;close.sx.w+=closeFit.z;
            close.sy*=closeFit.y;close.sy.w+=closeFit.w;
            draw(cb,close,nullptr,nearZ);
        }
    }
    void lightG(Cmd cb,View v,GBuffer& G,Tex reflection){
        compute(cb,light,v,G.w,G.h,@[G.color,G.normal,G.z,shadow,canopy,reflection,G.lit,clouds,nearZ]);
    }
    void render(Cmd cb,Frame f,int sample,int i) {
        View v=view(f);v.pix=make_float4(f.up.w*2/w,f.front.w*2/h,sample,samples);v.f.front.w=(float)w/h;
        v.tune.z=i;
        if(sample==0){
            // A snapped 178 m light-space window resolves foot contacts,
            // bridge railings and small street furniture down to ~4 cm.
            float4 aim=make_float4(f.eye.xyz+f.front.xyz*std::min(158.f,55.f+.33f*f.eye.z),1.f);
            float2 factor=make_float2(1620.f/178.f,1500.f/178.f);
            float2 uv=make_float2(dot(v.sx,aim),dot(v.sy,aim))*factor;
            float snap=float(nearZ.width)*.5f;
            closeFit=make_float4(factor.x,factor.y,-roundf(uv.x*snap)/snap,-roundf(uv.y*snap)/snap);
        }
        v.focus=closeFit;
        shadows(cb,v);
        // Mirror the full camera basis in the lake plane. Reusing screen UVs also works when banking.
        if(f.season.w>.001f)v.tune.w=.053f;
        else if(length(f.eye.xyz-make_float3(451,244,0))<165.f)v.tune.w=-.52f;
        float3 target=v.tune.w<0.f ? make_float3(451,244,0) : make_float3(331,-46,0);
        float3 dc=target-f.eye.xyz;
        float d=dot(f.front.xyz,dc);
        bool reflect=d>-74 && abs(dot(f.right.xyz,dc)) < 90+std::max(d,0.f)*f.right.w*w/h &&
                    abs(dot(f.up.xyz,dc))<86+std::max(d,0.f)*f.right.w && length(dc) < 570;
        if(reflect||v.f.season.w>.001f){
            View r=v;
            r.tune.x=-1;
            r.f.eye.z=2*r.tune.w-f.eye.z;r.f.front.z*=-1;r.f.right.z*=-1;r.f.up.z*=-1;
            draw(cb,r,&ref,ref.z,true);lightG(cb,r,ref,ref.color);
            v.tune.x=1;
        }
        draw(cb,v,&g,g.z);lightG(cb,v,g,ref.lit);
        particles(cb,v);
        compute(cb,post,v,w,h,@[g.lit,g.z,accum]);
        if(sample==samples-1) {
            compute(cb,blur,v,w/4,h/4,@[accum,flare0]);
            compute(cb,blur,v,w/12,h/12,@[flare0,flare1]);
            compute(cb,blur,v,w/36,h/36,@[flare1,flare2]);
            compute(cb,blur,v,w/108,h/108,@[flare2,flare3]);
            compute(cb,finalize,v,w,h,@[accum,output,flare0,flare1,flare2,flare3]);
            auto b=[cb blitCommandEncoder];
            NSUInteger row=(w*4+255)&~255;
            [b copyFromTexture:output sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(w,h,1)
                        toBuffer:readback destinationOffset:0 destinationBytesPerRow:row destinationBytesPerImage:row*h];
            [b endEncoding];
        }
    }
    void run(NSData *frames){
        const Frame *p=(const Frame*)frames.bytes;
        const int count=frames.length/(sizeof(Frame)*samples);
        if(!count||count*samples*sizeof(Frame)!=frames.length)fail(@"Frame stream size mismatch");
        auto start=clockS();int stride=(w*4+255)&~255;
        for(int i=0;i<count;++i){ @autoreleasepool {
            auto then=clockS();
            for(int s=0;s<samples;) {
                @autoreleasepool {
                    Cmd cb=[queue commandBuffer];
                    int end=std::min(samples,s+std::min(4,samples));
                    // The moving sun is held for less than one shutter interval;
                    // the shadows and all temporal subsamples share one matrix.
                    while(s<end) {
                        Frame current=p[i*samples+s];
                        current.sun.xyz=p[i*samples].sun.xyz;
                        render(cb,current,s,i);s++;
                    }
                    [cb commit];[cb waitUntilCompleted];if(cb.error)fail([cb.error localizedDescription]);
                }
            }
            if(stride==w*4) { if(fwrite(readback.contents,stride,h,stdout)!=(size_t)h)fail(@"Output pipe closed"); }
            else for(int y=0;y<h;y++) if(fwrite((char*)readback.contents+stride*y,4,w,stdout)!=(size_t)w)fail(@"Output pipe closed");
            auto now=clockS();if(i<4||(i+1)%15==0||i==count-1)fprintf(stderr,"frame %d/%d  t %.3fs  %.3fs/frame  %.1fs elapsed  %.1fs left\n",i+1,count,p[i*samples].eye.w,now-then,now-start,(now-start)*(count-i-1)/(i+1));
        }}
    }
};
int main(int argc,const char**argv){
    @autoreleasepool {
        if(argc<6)fail(@"Use render PATH WIDTH HEIGHT SAMPLES frames.bin > rgba");
        Engine renderer; renderer.init(argv[1],atoi(argv[2]),atoi(argv[3]),atoi(argv[4]),option("PREVIEW"));
        renderer.run(readData(argv[5]));return 0;
    }
}
