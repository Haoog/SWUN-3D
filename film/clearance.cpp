// Closest point distance from the high-rate camera track to exported static
// triangles. Traversal in trajectory order, including grouped object bounds.
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <algorithm>
#include <array>
#include <vector>
#include <string>
#include <cstdlib>
#include <limits>
using std::min;using std::max;using std::vector;
struct V{ float x,y,z;
 V operator+(V a)const{return{x+a.x,y+a.y,z+a.z};}
 V operator-(V a)const{return{x-a.x,y-a.y,z-a.z};}
 V operator*(float a)const{return{x*a,y*a,z*a};}
};
inline V vmin(V a,V b){return{min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}
inline V vmax(V a,V b){return{max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline float d2(V a){return dot(a,a);}
struct Frame{V pos; float t,meta[28];};
struct Model{V pos;float kind,a,b,c,d; V center;float r,sz,co,si,i,move[4];
 V transform(V t)const{return{pos.x+a*t.x+b*t.y,pos.y+c*t.x+d*t.y,pos.z+sz*t.z};}
};
struct Group{uint32_t start,n,at,k;};
struct Vertex{V v;uint32_t color,normal;};
template<class T> vector<T> array(const std::string& p) {
 FILE *f=fopen(p.c_str(),"rb");if(!f){perror(p.c_str());exit(2);}
 fseek(f,0,SEEK_END);long bytes=ftell(f); rewind(f);
 vector<T> v(bytes/sizeof(T));if(fread(v.data(),sizeof(T),v.size(),f)!=v.size())exit(2);fclose(f);return v;
}
struct Bounds{
 V mn,mx;
 void add(V p){mn=vmin(mn,p);mx=vmax(mx,p);}
 float dist2(V p)const{return d2(p-vmax(mn,vmin(mx,p)));}
 bool overlaps(const Bounds& b,float margin)const{
   return mn.x<=b.mx.x+margin&&mn.y<=b.mx.y+margin&&mn.z<=b.mx.z+margin&&mx.x+margin>=b.mn.x&&mx.y+margin>=b.mn.y&&mx.z+margin>=b.mn.z;}
};
struct Tri{
 V p,a,b,c,ab,bc,ca,n;
 Tri(V x,V y,V z):a(x),b(y),c(z),ab(b-a),bc(c-b),ca(a-c),n(cross(ab,ca)){}
 static float side(V d,V e){float k=std::clamp(dot(d,e)/max(1e-18f,d2(e)),0.f,1.f);return d2(d-e*k);}
 float dist2(V x)const{
    V ap=x-a,bp=x-b,cp=x-c;
    if(d2(n)>1e-13f&&dot(cross(ab,n),ap)>=0&&dot(cross(bc,n),bp)>=0&&dot(cross(ca,n),cp)>=0){
        float h=dot(ap,n);return (h*h)/d2(n);}
    return min({side(ap,ab),side(bp,bc),side(cp,ca)});
 }
};
int main(int argc,char**argv){
 if(argc<3)return 1;
 std::string prefix=argv[1];
 auto positions=array<Frame>(argv[2]);auto models=array<Model>(prefix+"/i.bin");
 auto groups=array<Group>(prefix+"/d.bin");auto v=array<Vertex>(prefix+"/v.bin");
 const float limit=8.f;
 constexpr int step=18;
 std::vector<Bounds> bounds;
 int n=int(positions.size());
 for(int k=0;k<n;k+=step){
     V p=positions[k].pos;Bounds b={p,p};
     for(int j=k+1;j<min(k+step,n);++j)b.add(positions[j].pos);
     bounds.push_back(b);}
 struct Hit{float d2;int group,instance,tri;};
 std::vector<Hit> hits(n,{limit*limit,-1,-1,-1});
 for(int gi=0;gi<(int)groups.size();gi++) {
    Group g=groups[gi];
    for(auto mIdx=g.at;mIdx<g.at+g.k;mIdx++){
        auto m=models[mIdx]; if(m.kind>=10.f)continue;
        std::vector<int> relevant;
        float reach=m.r+limit;
        for(size_t bi=0;bi<bounds.size();bi++)
            if(bounds[bi].dist2(m.center)<reach*reach)relevant.push_back(bi);
        if(relevant.empty())continue;
        for(uint32_t k=g.start;k<g.start+g.n;k+=3) {
            V a=m.transform(v[k].v),b=m.transform(v[k+1].v),c=m.transform(v[k+2].v);
            Tri tri(a,b,c);Bounds bb={a,a};bb.add(b);bb.add(c);
            for(int bi:relevant){
                if(!bb.overlaps(bounds[bi],limit))continue;
                const int end=min(n,bi*step+step);
                for(int f=bi*step;f<end;f++){
                    V x=positions[f].pos;
                    if(bb.dist2(x)>=hits[f].d2)continue;
                    float d=tri.dist2(x);
                    if(d<hits[f].d2)hits[f]={d,gi,int(mIdx),int(k)};
                }
            }
        }
    }
 }
 for(int i=0;i<n;i++){
    auto h=hits[i];printf("%d %.6f %d %d %d\n",i,std::sqrt(h.d2),h.group,h.instance,h.tri);
 }
}
