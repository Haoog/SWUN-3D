// World coordinates are in metres. A surface tag costs one byte per vertex and
// survives both the baked city tiles and the instanced campus trees.
import {
  AdditiveBlending, BufferGeometry, Color, DataTexture, DoubleSide, Float32BufferAttribute,
  LinearFilter, Mesh, MeshBasicMaterial, Points, RGBAFormat, ShaderMaterial, Vector3,
} from 'three';

import { prepareSurfaces } from './panes.js';

export const seasons = ['spring','summer','autumn','winter'];
const ground = new Set([0x89aa65,0x85ab64,0x92af71,0x678551,0x647564,0x89a865,0x7e9d60,0x93aa66,0x7a9954,0x95b372]);
const roads = new Set([0x57616a,0x424d5b,0x586470,0x58616a,0x63727a,0x525c62,0x5c6568,0x5b6569]);
const hexSet = (text) => new Set(text.split(/\s+/).filter(Boolean).map((h) => parseInt(h, 16)));
// Glazing hexes authored by the building exporters. Facades such as dorm
// `外立面与入口` mix window panes with masonry without naming a window group.
const glassPalette = hexSet(`
  475a60 56666c 45606f 647782 4f6470
  465459 3d4e54 5e6b71 4f5d65 607078 5f676a 38464f 758a8c 75848c 646e75
  526d7c 627f90 5b7689 688395
  3f5a6b 4a6678 557283 446072 64818f 75929f 6b8998 567280
  526f7d 718c98 607e8b 3d525c
  4c7089 567b93 4f748c 354f65 61829a
  425862 4d6370 506a77 536d77 3c525e
  526972 3b515d 657b81
  294155 2d4559 2a4358 304b61 21394d 263f53 2a4258 253d50
  4a626c 52686a 577680 3f5960 5b6c74
  6e7b80 b9c7d2
  559ac8 599fca 5299c8 4c91be 589dcc 5aa2ca 579bc6 4f93c1
  425d69
`);
// Frames, mullions, metal panels, louvres and wall skins share blue-grey tones
// with glazing; they must stay solid so window seeds never grow blinds on them.
const nonGlassPalette = hexSet(`
  4f585b 363e44 3f4e58 394d55 343d42 3e4848 566773 687477 6b7373
  505c60 39474c 35434c 43494d 4c5c66 778895 263641 a7b5bc b2bcc4 8d9ea1
  526064 32566a 233944 353d43 5e7898 4f6885 748d95 6a8189 decab0
`);
const skylightGlass = hexSet(`b9c7d2 6e7b80 52686a`);
export function classify(name) {
  if (/^(苗圃_|树种_|植栽_)/.test(name)) {
    if (name.includes('redbud')) return (r,g,b) => (r-g>22 && b-g>8 && r<125) ? 2 : 0;
    const species = name.includes('ginkgo') ? 3 : name.includes('broad') ? 4 :
      name.includes('platanus') ? 5 : 2;
    return (r,g,b) => (g>r*.98 && g>b*1.1 && r<224) ? species : 0;
  }
  if (/^远景楼/.test(name)) return (r,g,b)=>b>r*1.12 && b>=g-3 ? 10 : 0;
  if (/^远景灯/.test(name)) return ()=>6;
  if (/^远景/.test(name)) return ()=>0;
  if (/^(行人_|共享单车|小汽车)|旗面/.test(name)) return ()=>11;
  if (/雙面|金字校名|图书馆题字|圖書館|智远楼 · 楼名|南馆钟塔.*(针|刻度)|金字题字|描金竖铭|纪念门.*校名/.test(name))
    return (r,g,b)=>r>140 && g>106 && b<r*.89 ? 7 : 0;
  if (/纪念门|校徽|竖排校名|南缘路锥|山石立像|砂石题字/.test(name)) return ()=>0;
  const fixture = /灯|圆台临水/.test(name);
  if (/运动面|分色面层|蓝底红边|球场划线|跑道面层/.test(name)) return ()=>16;
  const outside = /^(地形|校园|广场|铺地|民大路|绿地|南门|梦云湖|映月潭|体育|生活|腾飞广场)|田径场|篮球场|网球场|排球场|风雨球场|游泳池|足球/.test(name);
  const glass = /窗|幕墙|玻璃/.test(name);
  const roof = /屋顶|屋面|女儿墙|楼顶/.test(name);
  const metalRoof = /金属(?:外)?屋面|外屋面|金属顶|钢屋面/.test(name);
  const skylightRoof = roof && /天窗/.test(name);
  const plainRoof = roof && !skylightRoof;
  const structureOutside = outside && /金属|屋面|屋顶|桁架|钢|柱|梁|檩条|格栅|底面|划线|禁区|篮架|球网|围网|围栏|栏杆|护栏|场名牌|挑棚|采光/.test(name);
  const outsidePaving = outside && !structureOutside;
  const masonry = /砖|墙|石材|石基|外廊|石柱|门廊|明德楼|慧智楼|博[识才学闻]楼|办公楼|宿舍|栋 · |行政楼|北侧住宅|连廊|教学楼|图书馆|同辉堂|群言堂|韵楼|剧场|食堂|智远楼/.test(name);
  return (r,g,b) => {
    const rgb=r*65536+g*256+b;
    if (fixture && r>=224 && g>202 && b>140) return 6;
    if (ground.has(rgb)) return 8;
    if (roads.has(rgb)) return 9;
    if (metalRoof) {
      if (skylightRoof && skylightGlass.has(rgb)) return 1;
      return 0;
    }
    if (plainRoof && r>77 && Math.abs(r-b)<46) return 15;
    if (skylightRoof) {
      if (skylightGlass.has(rgb)) return 1;
      return 0;
    }
    if (outsidePaving || (structureOutside && glass)) {
      if (g>1.12*r && g>1.17*b) return 8;
      if (outsidePaving) return (r>140 && g>129 && b>105) ? 12 : 0;
    }
    if (structureOutside && !glass) {
      if (g>1.12*r && g>1.17*b) return 8;
      return 0;
    }
    if (!plainRoof && !nonGlassPalette.has(rgb)) {
      if (glassPalette.has(rgb)) return 1;
      if (glass && b>r*1.22 && b>=g+6 && b>62 && r<180) return 1;
    }
    if (masonry && r>112 && r>g*1.25 && r>b*1.25 && g>b*.86 && g<148) return 13;
    if (masonry && r>122 && Math.abs(r-b)<44 && Math.abs(g-b)<33) return 14;
    return 0;
  };
}

// RGB accumulates the warm paving light pools, A approximates contact shade.
// Keep it independent of the view so switches never require re-baking a shadow.
export function bakeLight(points, meshes, buildings=[]) {
  const W=1280,H=1024, a=new Uint8Array(W*H*4);
  const paint=(x,y,r,fn)=>{
    x+=275; y+=280;
    const x0=Math.max(Math.floor(x-r),0),x1=Math.min(Math.ceil(x+r),W);
    const y0=Math.max(Math.floor(y-r),0),y1=Math.min(Math.ceil(y+r),H);
    for(let j=y0;j<y1;j++) for(let i=x0;i<x1;i++) {
      const d2=(i+.5-x)**2+(j+.5-y)**2;
      if(d2<r*r)fn(4*(j*W+i),d2);
    }
  };
  for(const [x,y,z,r,er,eg,eb] of points) paint(x,y,r,(n,d)=>{
    const dz=Math.max(.45,z-.25), d2=d+dz*dz;
    const energy=248*(Math.max(0,1-d2/(r*r))**2)*(.184+.95*dz/Math.sqrt(d2))/(1.5+d2);
    for(const [j,e] of [[0,er],[1,eg],[2,eb]]) a[n+j]=Math.min(255,a[n+j]+e*energy);
  });
  for(const mesh of meshes) {
    if(!mesh.name.startsWith('苗圃_')) continue;
    const broad=/broad|platanus/.test(mesh.name), bush=mesh.name.includes('bush');
    for(const [x,y,, ,sx,sy] of mesh.t) {
      const r=Math.max(1.45,Math.sqrt(Math.abs(sx*sy))*(bush ? 2.1 : broad ? 5.8 : 4.4));
      paint(x,y,r,(n,d2) => {
        const t=Math.max(0,1-d2/(r*r));
        a[n+3]=Math.min(232,a[n+3]+114*t*t+75*t**9);
      });
    }
  }
  // Ground-contact shade from measured wall outlines. Open bays are separate
  // in the navigation mesh, so crossing the arcades still admits daylight.
  for (const {center:[x,y],width,depth,angle,kind} of buildings) {
    if(kind==='field'||!width||!depth)continue;
    const c=Math.cos(angle),s=Math.sin(angle),rx=width*.5,ry=depth*.5;
    paint(x,y,Math.hypot(rx,ry)+3,(n)=>{
      const u=(n/4)%W+.5-x-275,v=Math.floor(n/4/W)+.5-y-280;
      const du=Math.max(0,Math.abs(c*u+s*v)-rx),dv=Math.max(0,Math.abs(c*v-s*u)-ry);
      const w=Math.max(0,1-(du*du+dv*dv)*.095);
      const contact=150*w**4+32*w**2;
      a[n+3]=Math.min(238,a[n+3]+contact);
    });
  }
  const map=new DataTexture(a,W,H,RGBAFormat);
  map.magFilter=map.minFilter=LinearFilter;
  map.needsUpdate=true;
  return map;
}

const surfaceShader = `
  varying vec4 sitePos;
  uniform float evening, period, drizzle;
  uniform sampler2D groundLight;
  uniform vec3 skyRadiance, solar, solarVector;
  float siteRand(vec2 cell){
    vec3 n=fract(vec3(cell.xyx)*vec3(.1031,.1013,.0973));
    n+=dot(n,n.yzx+33.33);
    return fract((n.x+n.y)*n.z);
  }
  float siteNoise(vec2 p) {
    vec2 u=fract(p), i=floor(p);
    u*=u*(3.-2.*u);
    return mix(mix(siteRand(i),siteRand(i+vec2(1,0)),u.x),
      mix(siteRand(i+vec2(0,1)),siteRand(i+1.),u.x),u.y);
  }
  float siteTile(vec2 uv, float px){
    vec2 e=abs(fract(uv+.5)-.5);
    return (1.-smoothstep(0.,.025+px,min(e.x,e.y)))*.025/(.025+px);
  }
`;
const surfaceColor = `
  vec3 baseLight=vec3(0.), pSite=sitePos.xyz;
  vec3 dxSite=dFdx(pSite),dySite=dFdy(pSite);
  vec3 nSite=normalize(cross(dxSite,dySite));
  vec3 raySite=normalize(pSite-cameraPosition), rSite=reflect(raySite,nSite);
  float pxSite=max(.0001,.6*(length(dxSite)+length(dySite)));
  float cap=smoothstep(.38,.82,nSite.z);
  float baseDamp=1.-smoothstep(.28,2.25,pSite.z);
  float distSite=length(pSite-cameraPosition);
  float detailSite=1.-smoothstep(35.,144.,distSite);
  float winter=step(2.5,period);
  int kind=int(sitePos.w+.5);
  vec2 sideSite=abs(nSite.x)>.707?pSite.yz:pSite.xz;
  vec2 uvSite=abs(nSite.z)>.61?pSite.xy:sideSite;
  float facingSite=max(0.,dot(nSite,solarVector));
  float sheenSite=pow(max(0.,dot(reflect(raySite,nSite),solarVector)),24.);
  if(kind==1 || kind==10 || kind>=32) {
    // Use the actual glass sheet as the lighting unit, including on curved walls.
    bool sheet=kind>=32;
    vec2 room=sheet?vec2(float(kind),7.15):floor((sideSite+vec2(.2,.6))/vec2(2.8,3.76));
    float v=sheet?(float(kind)-31.5)/224.:siteRand(room+floor(pSite.xy*.01)*5.);
    float grazing=pow(max(0.,1.-abs(dot(raySite,nSite))),4.);
    float sky=smoothstep(-.16,.18,rSite.z);
    vec3 reflected=mix(vec3(.04,.074,.068)*(1.-.89*evening),skyRadiance*vec3(.49,.64,.71),sky);
    float spec=pow(max(0.,dot(solarVector,rSite)),375.);
    vec2 pane=fract(sideSite/vec2(1.76,3.73));
    float blinds=1.-detailSite*.13*smoothstep(.4,.7,fract(sideSite.y*5.5))*(1.-smoothstep(.04,.18,pxSite));
    float drape=smoothstep(.72,.78,v)*smoothstep(.52,.78,fract(sideSite.x*.403+v));
    float rim=sheet?.92:mix(.48,1.,smoothstep(.012,.04,min(pane.x,pane.y)));
    float glow=smoothstep(.47,.68,v)*evening*rim*(.76+.08*cos(sideSite.y*1.803))*blinds*(1.-.43*drape);
    float recess=.85+.15*smoothstep(.08,.32,fract(sideSite.y*.266+.196));
    diffuseColor.rgb*=vec3(.38+.375*v)*blinds*(1.-.8*evening)*recess;
    baseLight+=reflected*(.108+.046*v+.57*grazing)+solar*spec*.62+.091*drape*(1.-evening);
    baseLight+=skyRadiance*(.018+.055*grazing)*(1.-.58*evening);
    baseLight+=mix(vec3(1.,.401,.117),vec3(1.,.82,.56),siteRand(room+4.6))*glow*(kind==10?.57:.97);
  } else if (kind>=2 && kind<=5) {
    float tint=siteNoise(pSite.xy*.087);
    float value=dot(diffuseColor.rgb,vec3(.28,.65,.07));
    if(period<.5) {
      float flower=float(kind==4)*smoothstep(.56,.75,tint);
      diffuseColor.rgb=mix(diffuseColor.rgb*vec3(1.18,1.11,1.02),vec3(1.,.435,.46)*(.17+2.75*value),flower);
    } else if(period>1.5 && period<2.5 && kind!=5) {
      // platanus is the nursery's evergreen camphor. Keep its summer green.
      float amount=kind==3?.97:(kind==4?.11+.49*smoothstep(.35,.74,tint):.07);
      vec3 maple=mix(vec3(1.,.195,.031),vec3(1.,.71,.037),kind==3?.57+.40*tint:tint);
      diffuseColor.rgb=mix(diffuseColor.rgb*vec3(1.2,1.,.79),maple*(.072+2.98*value),amount);
    } else if(winter>.5) {
      // Use the smooth crown normal in world Z, independent of camera side.
      // nSite is derived from world-space derivatives, so the snow pattern
      // stays fixed when the camera rotates around the same tree.
      float upSite=clamp(nSite.z,0.,1.);
      float snow=smoothstep(.04,.78,upSite+value*.36+siteNoise((pSite.xy+.43*pSite.z)*.45)*.28);
      diffuseColor.rgb=mix(diffuseColor.rgb*vec3(.84,.83,1.14),vec3(.72,.83,.9)*(.55+value),.9*snow);
    }
    float veinSite=siteNoise((pSite.xy+vec2(.48,.86)*pSite.z)*6.6);
    float tuft=siteNoise((pSite.xy+vec2(-.71,.32)*pSite.z)*1.72);
    float leafDetail=detailSite*(1.-smoothstep(.028,.11,pxSite));
    diffuseColor.rgb*=(.745+.30*tuft)*(1.+leafDetail*.49*(veinSite-.5));
    diffuseColor.rgb*=.91+.12*smoothstep(.12,.86,nSite.z);
    if(kind==5) diffuseColor.rgb*=vec3(.843,.909,.989);
    baseLight+=diffuseColor.rgb*(.05+.125*max(0.,dot(raySite,solarVector))
      +.035+.055*smoothstep(.12,.86,nSite.z))*(1.-evening);
  } else if(kind==6) {
    baseLight+=evening*vec3(2.85,1.45,.46);
  } else if(kind==7){
    baseLight+=evening*vec3(1.02,.47,.114);
  } else {
    if (kind==8) {
      float v=siteNoise(uvSite*.224);
      diffuseColor.rgb*=.83+.29*v+.07*siteNoise(uvSite*3.)*detailSite;
      if (period>1.5) diffuseColor.rgb*=vec3(1.23,.9,.79);
    }
    if(kind==16) diffuseColor.rgb*=.98+.05*siteNoise(pSite.xy*4.7)*detailSite;
    if(kind==9) {
      float aggregate=siteNoise(pSite.xy*20.1);
      diffuseColor.rgb*=vec3(.868,.828,.785)*(.934+.118*siteNoise(pSite.xy*.68)
            +.135*(aggregate-.5)*(1.-smoothstep(.018,.092,pxSite)));
      baseLight+=solar*sheenSite*(.012+.065*drizzle)*(1.-.55*evening);
    }
    if(kind==12) {
      vec2 st=uvSite*vec2(.94,1.72);
      st.x+=.5*mod(floor(st.y),2.);
      diffuseColor.rgb*=.833+.11*siteNoise(pSite.xy*.178)
            +(.127*(siteRand(floor(st))-.5)-.31*siteTile(st,1.43*pxSite))*detailSite;
      float pavingSeam=siteTile(st*.82,1.16*pxSite);
      diffuseColor.rgb*=1.-.09*pavingSeam*detailSite;
    }
    if(kind==13) {
      vec2 st=uvSite/vec2(.243,.073);
      st.x+=.5*mod(floor(st.y),2.);
      float grain=siteNoise(uvSite*vec2(2.66,.262));
      float fade=detailSite*(1.-smoothstep(.015,.123,pxSite));
      float lower=1.-smoothstep(.083,.82,pSite.z+.204*(grain-.5));
      diffuseColor.rgb*=vec3(.936,1.,1.02)*(.925+.111*siteNoise(uvSite*.325)-grain*.05-.195*lower
          +fade*.172*(siteRand(floor(st))-.5));
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.214,.145,.112),siteTile(st,4.44*pxSite)*fade*.53);
      diffuseColor.rgb*=1.-baseDamp*(.032+.018*siteNoise(uvSite*.11));
      baseLight+=solar*sheenSite*(.018+.028*drizzle)*(.72+.28*facingSite)*(1.-.62*evening);
    }
    if(kind==14) {
      float vein=siteNoise(uvSite*vec2(2.63,.22));
      float lower=(1.-cap)*(1.-smoothstep(.083,1.25,pSite.z+vein*.42));
      diffuseColor.rgb*=.888+.133*siteNoise(uvSite*.42)+.068*vein-.157*lower
        -.163*siteTile(uvSite*vec2(.866,1.7),pxSite*1.44)*detailSite;
      diffuseColor.rgb*=1.-baseDamp*(.018+.012*siteNoise(uvSite*.14));
      baseLight+=solar*sheenSite*(.014+.022*drizzle)*(.68+.32*facingSite)*(1.-.64*evening);
    }
    if((kind==13 || kind==14) && abs(nSite.z)<.58) {
      // Break the repeated window-grid read with restrained floor bands and
      // shallow bay variation. The pattern follows world height, so it stays
      // stable while the camera moves around the same building.
      float floorPhase=fract((pSite.z+.18)/3.18);
      float floorSeam=1.-smoothstep(.018,.075,min(floorPhase,1.-floorPhase));
      float bayVariation=siteNoise(floor(vec2(sideSite.x*.072,pSite.z/3.18)));
      float bandShade=floorSeam*(.042+.044*bayVariation)*detailSite;
      diffuseColor.rgb*=1.-bandShade;
      baseLight+=solar*(.004+.008*bayVariation)*floorSeam*(1.-.62*evening);
    }
    if(kind==15) {
      diffuseColor.rgb*=.84+.11*siteNoise(uvSite*.614)+.1*siteNoise(uvSite*.104);
      baseLight+=solar*sheenSite*(.022+.04*drizzle)*(.62+.38*cap)*(1.-.56*evening);
    }
    if (winter>.5 && kind!=11) {
      float white=kind==8?.86:(kind==9?.17:.50);
      if(pSite.z>2.4 && kind!=9)white+=.22;
      float band=siteNoise(uvSite*.47)*.22+siteNoise(uvSite*.071)*.24;
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.79,.85,.91),cap*clamp(white+band-.23,0.,.98));
    }
    if(drizzle>0. && kind!=11) {
      float wet=cap*(.45+.45*siteNoise(pSite.xy*.61))*drizzle;
      diffuseColor.rgb*=1.-.36*wet;
      baseLight+=wet*skyRadiance*.4*pow(max(0.,1.-abs(raySite.z)),2.);
    }
  }
  // Give the campus mass a small directional response before the standard
  // material lighting is combined. This keeps broad walls from reading as
  // uniformly painted planes while leaving trees, glass and night fixtures
  // on their existing paths.
  if(kind>=8 && kind<=16) {
    float relief=siteNoise(uvSite*.061+vec2(3.7,8.1));
    float edgeLight=smoothstep(.08,.82,abs(nSite.z));
    float facadeLight=.94+.045*facingSite+.035*edgeLight+.018*(relief-.5);
    diffuseColor.rgb*=facadeLight;
    baseLight+=solar*sheenSite*(.006+.014*(1.-edgeLight))*(1.-.58*evening);
  }
  if(pSite.z<5.8) {
    vec4 pool=texture2D(groundLight,(pSite.xy+vec2(275.,280.))/vec2(1280.,1024.));
    diffuseColor.rgb*=1.-pool.a*.55*(1.-smoothstep(.2,1.86,pSite.z));
    baseLight+=evening*pool.rgb*(.125+diffuseColor.rgb*.94)*(1.-smoothstep(1.2,5.8,pSite.z));
  }
`;

export function shadeCampus(group, uniforms) {
  const material=group.children[0]?.material;
  if(!material)return group;
  prepareSurfaces(group);
  material.flatShading=false;
  material.customProgramCacheKey=()=> 'campus-light-4';
  material.onBeforeCompile=shader=>{
    Object.assign(shader.uniforms,uniforms);
    shader.vertexShader=shader.vertexShader
      .replace('#include <common>','#include <common>\nattribute float surfaceType; varying vec4 sitePos;')
      .replace('#include <begin_vertex>',`#include <begin_vertex>
        vec4 siteVertex=vec4(transformed,1.);
        #ifdef USE_INSTANCING
        siteVertex=instanceMatrix*siteVertex;
        #endif
        sitePos=vec4((modelMatrix*siteVertex).xyz,surfaceType);
      `);
    shader.fragmentShader=shader.fragmentShader
      .replace('#include <common>','#include <common>\n'+surfaceShader)
      .replace('#include <color_fragment>','#include <color_fragment>\n'+surfaceColor)
      .replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\ntotalEmissiveRadiance+=baseLight;');
  };
  return group;
}

function geometry(a) {
  return new BufferGeometry().setAttribute('position',new Float32BufferAttribute(a,3));
}
function glow(lamps,uniforms) {
  const bulbs=lamps.filter(([, ,z,r,,,,down])=>down>=.3 && z>=2.65 && r>=4.);
  const mat=new ShaderMaterial({
    uniforms, transparent:true,depthWrite:false, blending:AdditiveBlending,
    vertexShader:`
      uniform float pointScale;
      varying float intensity;
      void main(){
        vec4 q=modelViewMatrix*vec4(position,1.);
        float dist=-q.z;
        intensity=.87*(1.-smoothstep(265.,690.,dist));
        q.xyz*=.974;
        gl_PointSize=clamp(pointScale*3.5/max(2.,dist),3.,136.);
        gl_Position=projectionMatrix*q;
      }
    `,fragmentShader:`
      uniform float evening;
      varying float intensity;
      void main(){
        float d=length(gl_PointCoord-.5)*2.;
        if(d>=1.)discard;
        float shine=pow(1.-d,3.)*.46+1.-smoothstep(.0,.19,d);
        gl_FragColor=vec4(1.,.68,.33,evening*shine*intensity);
      }
    `,
  });
  return new Points(geometry(bulbs.flatMap(v=>v.slice(0,3))),mat);
}

// A stationary world-space cell surrounds the viewer. Particles are reissued
// only beyond the faded outer radius, so walking never drags the snow along.
function falling(uniforms) {
  let seed=32495;
  const sample=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);
  const points=new Points(geometry(Array.from({length:4700*3},sample)),new ShaderMaterial({
    uniforms,depthWrite:false,transparent:true,
    vertexShader:`
      uniform float seconds,period,pointScale,drizzle;
      varying vec3 info;
      void main(){
        float speed=period>2.5?1.43:(drizzle>.5?14.2:.78);
        float age=seconds*speed*(.65+.5*position.x);
        float sway=position.z*89.+1.25*age;
        vec3 q=position*vec3(49.,49.,29.)+vec3(age*.41,0.,-age);
        if(drizzle<.5) q.xy+=vec2(.74*sin(sway),1.11*cos(.7*sway));
        q-=cameraPosition;
        q=mod(q+vec3(24.5,24.5,14.5),vec3(49.,49.,29.))-vec3(24.5,24.5,14.5);
        float dist=length(q);
        float fade=(1.-smoothstep(13.,24.,dist))*(1.-smoothstep(11.,14.5,abs(q.z)));
        fade*=smoothstep(.42,1.4,dist)*smoothstep(.06,.42,q.z+cameraPosition.z);
        if(period<2.5 && drizzle<.5){
          fade*=(1.-smoothstep(8.,15.,q.z+cameraPosition.z))*step(.70,fract(position.y*103.5+position.z*87.));
        }
        float size=period>2.5?.048:(drizzle>.5?.36:.087);
        float scale=pointScale*size*(.62+.74*position.x)/max(.3,dist);
        gl_PointSize=clamp(scale,1.,drizzle>.5?56.:26.);
        info=vec3(fade*min(1.,scale),sway,position.z);
        gl_Position=projectionMatrix*viewMatrix*vec4(q+cameraPosition,1.);
      }
    `, fragmentShader:`
      uniform float period,evening,drizzle;
      varying vec3 info;
      void main(){
        if(info.x<.01)discard;
        vec2 r=gl_PointCoord-.5;
        vec3 c=vec3(.96,.98,1.);
        float a=info.x;
        if(drizzle>.5){
          r.x=(r.x-.12*r.y)*7.;
          a*=.27;
        }else if(period<2.5){
          float cs=cos(info.y),sn=sin(info.y);
          r=mat2(cs,sn,-sn,cs)*r;
          r.x*=1.62+.9*sn*sn;
          c=period<.5?mix(vec3(1.,.57,.61),vec3(1.,.94,.90),info.z):mix(vec3(.94,.42,.04),vec3(1.,.84,.14),info.z);
        }
        a*=1.-smoothstep(.17,.48,length(r));
        gl_FragColor=vec4(c*(1.-.34*evening),a*.87);
      }`,
  }));
  points.frustumCulled=false;
  points.renderOrder=9;
  return points;
}

export function createAtmosphere(scene,atlas,meshes) {
  const {points=[],rails=[]}=atlas.lamps??{};
  const uniforms={
    evening:{value:0}, period:{value:1}, seconds:{value:0}, drizzle:{value:0}, pointScale:{value:720},
    skyRadiance:{value:new Color()}, solar:{value:new Color()}, solarVector:{value:new Vector3()},
    groundLight:{value:bakeLight(points,meshes,atlas.features)},
  };
  const strips=new Mesh(geometry(rails.flat()),new MeshBasicMaterial({color:0xffbd68,side:DoubleSide}));
  const bulbs=glow(points,uniforms), weather=falling(uniforms);
  strips.visible=bulbs.visible=weather.visible=false;
  scene.add(strips,bulbs,weather);
  return {
    uniforms,
    set(mode,season,p){
      const night=mode==='dusk'?.21:mode==='night'?1:0;
      uniforms.period.value=seasons.indexOf(season);
      uniforms.evening.value=night;
      uniforms.drizzle.value=mode==='rain' && season!=='winter'?1:0;
      uniforms.solarVector.value.set(...p.heading).normalize();
      uniforms.skyRadiance.value.set(p.horizon);
      uniforms.solar.value.set(p.sunColor);
      strips.visible=bulbs.visible=night>.01;
      strips.material.color.setRGB(2.2*night,.89*night,.145*night);
    },
    tick(seconds,camera,height,allowed) {
      uniforms.seconds.value=seconds;
      uniforms.pointScale.value=.5*height*camera.projectionMatrix.elements[5];
      const z=camera.position.z;
      weather.visible=allowed && (uniforms.period.value===3 || uniforms.drizzle.value ? z<145 :
        uniforms.period.value!==1 && z<26);
      return weather.visible;
    },
  };
}
