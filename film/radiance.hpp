#pragma once
#include <string>
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
#include <cstdint>
#include <cmath>
// Minimal RGBE reader, only the standard -Y +X scanline-RLE orientation is
// accepted. Validate every run. The film uses only the upper hemisphere.
struct Environment {
    int width=0,height=0;
    std::vector<_Float16> pixels;
    void load(const std::string& path,float level){
        FILE* file=fopen(path.c_str(),"rb");
        if(!file){perror(path.c_str());exit(2);}
        const auto error=[&](){fprintf(stderr,"Unsupported or corrupt environment %s\n",path.c_str());exit(2);};
        char line[256];bool ok=false;
        while(fgets(line,sizeof line,file)){
            std::string ln(line); if(ln.rfind("FORMAT=32-bit_rle_rgbe",0)==0)ok=true;
            if(ln=="\n"||ln=="\r\n")break;
        }
        if(!ok||!fgets(line,sizeof line,file)||sscanf(line,"-Y %d +X %d",&height,&width)!=2||height!=2048||width!=4096)error();
        height/=2;
        std::vector<unsigned char> buffer(1<<17);
        size_t at=0,used=0;
        auto byte=[&]()->int{
            if(at==used){
                at=0;used=fread(buffer.data(),1,buffer.size(),file);
                if(!used)error();
            }
            return buffer[at++];
        };
        std::vector<unsigned char> row(width*4);pixels.resize(width*height*4);
        double sum=0.;float mx=0.f;int xSun=0,ySun=0;
        std::vector<float> measure;
        for(int j=0;j<height;j++){
            if(byte()!=2||byte()!=2||byte()!=width/256||byte()!=width%256)error();
            for(int k=0;k<4;k++){
                int pos=0;
                while(pos<width){
                    int a=byte();int n=a>128?a-128:a;
                    if(!n||pos+n>width)error();
                    int v=a>128?byte():0;
                    for(int z=0;z<n;z++)row[k*width+pos++]=a>128?v:byte();
                }
            }
            for(int x=0;x<width;x++){
                int i=(j*width+x)*4;
                float unit=row[x+3*width]?ldexpf(1.f,int(row[x+3*width])-136):0.f;
                float y=0.f;
                for(int k=0;k<3;k++){
                    float v=row[x+k*width]*unit;
                    y+=v*(k==0?.2126f:k==1?.7152f:.0722f);
                    pixels[i+k]=std::min(63488.f,v);
                }
                pixels[i+3]=1;
                if(y>mx){xSun=x;ySun=j;mx=y;}
                if(!(x%6)&&!(j%4)&&j>320&&j<990)measure.push_back(y);
                sum+=logf(.000001f+y);
            }
        }
        fclose(file);std::sort(measure.begin(),measure.end());
        float m=measure[measure.size()/2],scale=level/std::max(1.e-7f,m);
        for(size_t i=0;i<pixels.size();i+=4)for(int k=0;k<3;k++)pixels[i+k]=std::min(128.f,float(pixels[i+k])*scale);
        if(getenv("INSPECT"))fprintf(stderr,"%s  %.2f/%.2f/%.2f/%.2f | bright at %.5f, elev %.1f, median scale %.5f\n",path.c_str(),measure[measure.size()/10],m,measure[measure.size()*9/10],mx,xSun/float(width),90-90*ySun/float(height),scale);
    }
};
