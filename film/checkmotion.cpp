// Diagnostic, in world units, using exactly the renderer's instancing code.
#include <simd/simd.h>
#include <cstdint>
#include <cstdio>
#include <cmath>
#include <algorithm>
#include <vector>
#include <fstream>
#include <string>
#include <set>
#include <map>
#include <cassert>
using namespace simd;
#include "shared.h"
#include "motions.hpp"
using namespace std;
template <typename T> vector<T> load(string path){
    ifstream f(path,ios::binary|ios::ate);assert(f.good());size_t n=f.tellg();
    assert(n%sizeof(T)==0);vector<T> a(n/sizeof(T)); f.seekg(0);f.read((char*)a.data(),n);assert(f);return a;
}
struct Vertex {float x,y,z;unsigned color,normal;};
struct Draw {uint32_t start,count,first,ninst;};
struct Query {float3 pos;int inst;float time;};
static float3 world(const Model&m, const Vertex&t){return m.base.xyz+make_float3(t.x*m.matrix.x+t.y*m.matrix.y,t.x*m.matrix.z+t.y*m.matrix.w,t.z*m.meta.x);}
static float dd(float3 a,float3 b,float3 c,float3 p){
    float3 ab=b-a,bc=c-b,ca=a-c,n=cross(ab,ca);
    float3 ap=p-a,bp=p-b,cp=p-c;
    if(dot(n,n)>1e-16f&&dot(cross(ab,n),ap)>=0&&dot(cross(bc,n),bp)>=0&&dot(cross(ca,n),cp)>=0){float h=dot(ap,n);return h*h/dot(n,n);}
    auto dig=[](float3 d,float3 e){return length_squared(d-e*std::clamp(dot(d,e)/std::max(1e-16f,dot(e,e)),0.f,1.f));};
    return std::min({dig(ap,ab),dig(bp,bc),dig(cp,ca)});
}
int main(){
    auto frames=load<Frame>("work/film/clearance.bin");auto ms=load<Model>("work/film/i.bin");
    auto ds=load<Draw>("work/film/d.bin");auto vs=load<Vertex>("work/film/v.bin");
    vector<int> id;
    for(int i=0;i<ms.size();i++)if((ms[i].base.w>=10&&ms[i].base.w<=12)||ms[i].base.w>=14)id.push_back(i);
    map<int,pair<float,float>> close;
    map<pair<int,int>,float> overlap;
    struct Walker {float3 p;float radius;int i;};
    struct Collision {float dist,time;float3 p;};
    map<pair<int,int>,Collision> records;
    const int span=384;vector<vector<Query>> queries(span*span);
    auto cell=[](float x){return std::min(383,std::max(0,int(floorf((x+270.f)*.25f))));};
    int pts=0;
    for(int fi=0;fi<(int)frames.size();fi++){
        auto f=frames[fi];float t=f.eye.w;vector<Walker> near;
        for(int i:id){
            auto m=ms[i];int kind=m.base.w;
            advance(m,t);
            auto p=m.base.xyz;
            float h=kind==16?.114f:kind==14?.24f:kind==12?1.65f:m.meta.x*(kind==10&&m.move.w>.134f&&f.season.w>.05f?2.24f:1.90f);
            auto q=f.eye.xyz-p;
            q.z-=std::clamp(q.z,0.f,h);
            float r=kind==16?.115f:kind==14?.37f:kind==12?2.5f:.84f;
            float d=length(q)-r;
            if(!close.count(kind)||d<close[kind].first)close[kind]={d,t};
            if(fi%4||d>92.f)continue;
            float3 eye=p-f.eye.xyz;float z=dot(eye,f.front.xyz);
            if(z<-.5f || fabs(dot(eye,f.right.xyz))>z*f.right.w*(16.f/9)+2.f ||fabs(dot(eye,f.up.xyz))>z*f.right.w+2.f)continue;
            float radius=kind==12?.89f:(kind==10&&m.move.w>.134f&&f.season.w>.71f?.575f:.23f);
            for(auto o:near)if(kind!=16&&ms[o.i].base.w!=16&&length_squared(o.p-p)<powf(o.radius+radius,2.f))overlap[{o.i,i}]=t;
            near.push_back(Walker{p,radius,i});
            if(kind==16)continue;
            if(kind==14){queries[cell(p.x)+span*cell(p.y)].push_back(Query{p,i,t});pts++;continue;}
            if(kind==12||d>73.f)continue;
            for(float dz:{.34f,.96f,1.55f}){
                float3 a=p+make_float3(0,0,dz*m.meta.x);
                queries[cell(a.x)+span*cell(a.y)].push_back(Query{a,i,t});pts++;
            }
        }
    }
    printf("Camera clearance to %ld motion envelopes (%ld samples)\n",id.size(),frames.size());
    float minimum=1e9;
    for(auto record:close){printf("Class %d: >= %.3fm at %.3fs\n",record.first,record.second.first,record.second.second);minimum=std::min(minimum,record.second.first);}
    printf("Near-view blocking, %d samples, %zu possible pairwise overlaps\n",pts,overlap.size());
    for(auto&[ij,time]:overlap)printf("PAIR %.2fs actors %d %d\n",time,ij.first,ij.second);
    for(int gi=0;gi<ds.size();gi++){
        const auto &g=ds[gi];
        for(unsigned oi=g.first;oi<g.first+g.ninst;oi++){
            const auto &m=ms[oi];
            if(m.base.w>=8||m.base.w==7||m.bound.z-m.bound.w>2.5f)continue;
            for(int tri=g.start;tri<g.start+g.count;tri+=3){
                float3 a=world(m,vs[tri]),b=world(m,vs[tri+1]),c=world(m,vs[tri+2]);
                float3 lo=simd_min(a,simd_min(b,c))-.18,hi=simd_max(a,simd_max(b,c))+.18;
                if(lo.z>2.8f || hi.z<.3f)continue;
                for(int x=cell(lo.x);x<=cell(hi.x);x++) for(int y=cell(lo.y);y<=cell(hi.y);y++){
                    for(const auto&q:queries[x+span*y]){
                        if(simd_any(q.pos<lo)||simd_any(q.pos>hi))continue;
                        float r=dd(a,b,c,q.pos);
                        if(r>.18f*.18f)continue;
                        auto ij=make_pair(q.inst,gi);
                        if(!records.count(ij)||records[ij].dist>sqrt(r))records[ij]={sqrt(r),q.time,q.pos};
                    }
                }
            }
        }
    }
    for(auto [ij,r]:records)printf("PROP %d %d %.3f %.2fs at %.2f %.2f %.2f\n",ij.first,ij.second,r.dist,r.time,r.p.x,r.p.y,r.p.z);
    printf("Nearby actor vs. scenery candidates %zu\n",records.size());
    return minimum<.28f;
}
