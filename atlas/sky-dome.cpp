// Offline sky dome for the WebGL viewer. Same HDR upper hemispheres and
// exposure convention as the film. Four lat-long strips share one texture.
#include "../film/radiance.hpp"
using std::string;
float toSRGB(float v) {
    float x = std::max(v,0.f);
    float k = std::min(1.f,x*(2.51f*x+.03f)/(x*(2.43f*x+.59f)+.14f));
    return k<=.0031308f ? 12.92f*k : 1.055f*powf(k,1.f/2.4f)-.055f;
}
int main(){
    const char* maps[]={"kloofendal_48d_partly_cloudy_puresky","overcast_soil_puresky",
                      "wasteland_clouds_puresky","qwantani_dusk_1_puresky"};
    const float level[]={.737f,.582f,.563f,.164f};
    const float tint[][3]={{.95f,.98f,1.08f},{.84f,.927f,1.039f},{.905f,.49f,.366f},{.294f,.405f,.817f}};
    const float light[]={.738f,.724f,.711f,.548f};
    unsigned char line[2048*3];
    for(int k=0;k<4;++k){
        Environment map;
        map.load(string("work/skies/")+maps[k]+".hdr",level[k]);
        for(int y=0;y<512;++y){
            for(int x=0;x<2048;++x){
                for(int c=0;c<3;++c){
                    float val=0;
                    for(int dy:{0,1}) for(int dx:{0,1}){
                        float r=map.pixels[((2*y+dy)*map.width+2*x+dx)*4+c];
                        val+=.25f*std::min(r,k==3?.66f:3.4f);
                    }
                    const float warm=k==2?powf(float(y)/512,3.8f)*(.24f/(1.f+c*5.f)):0.f;
                    line[x*3+c]=(unsigned char)std::round(255.f*toSRGB((tint[k][c]*val+warm)*light[k]));
                }
            }
            if(std::fwrite(line,1,sizeof line,stdout)!=sizeof line)return 2;
        }
    }
}
