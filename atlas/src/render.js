import {
  ACESFilmicToneMapping, BackSide, Color, DirectionalLight, DoubleSide, Fog, Group, HemisphereLight,
  Matrix4, Mesh, MeshBasicMaterial, MeshStandardMaterial, PCFShadowMap, Scene, ShaderMaterial, Shape, ShapeGeometry,
  SphereGeometry, SRGBColorSpace, Texture, RepeatWrapping, UniformsLib, UniformsUtils, Vector2, Vector3, WebGLRenderer,
} from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { createModel } from '../../viewer/src/model.js';
import { createLife } from './life.js';
import { createTraffic } from './traffic.js';
import { growTips } from './branches.js';
import { classify, createAtmosphere, shadeCampus } from './atmosphere.js';
import { splitExport } from './model-groups.js';
import { createRealismDetails } from './realism-details.js';

export const lightProfiles = {
  day: {
    zenith:'#649bc5', horizon:'#e0ebec', cloud:'#fff5e6', skyShadow:'#a9c6dc', sunColor:'#fff2d7',
    heading:[-.51,-.69,.76], fog:'#ccdedf', ground:'#8d9c74', light:2.45, ambient:1.30, shadow:.77,
    water:'#3B5443', exposure:1.17, lowSky:'#b7cccb', cloudPower:.73, stars:0,
  },
  rain: {
    zenith:'#758994', horizon:'#bbc5cc', cloud:'#e0dfd5', skyShadow:'#818e9d', sunColor:'#d7e5ef',
    heading:[.38,-.79,.81], fog:'#b7c6ce', ground:'#728075', light:1.35, ambient:1.65, shadow:.30,
    water:'#31545b', exposure:1.15, lowSky:'#a3b7bd', cloudPower:1.2, stars:0,
  },
  dusk: {
    zenith:'#5d78a5', horizon:'#f7c9ad', cloud:'#febd96', skyShadow:'#a299bd', sunColor:'#ffbd80',
    heading:[-.86,.25,.39], fog:'#d4bad0', ground:'#83778a', light:2.55, ambient:1.08, shadow:.81,
    water:'#2e4a60', exposure:1.14, lowSky:'#c4a4ae', cloudPower:.75, stars:.10,
  },
  night: {
    zenith:'#101a38', horizon:'#506680', cloud:'#667391', skyShadow:'#233352', sunColor:'#aac8ff',
    heading:[.65,-.31,.69], fog:'#4d637d', ground:'#4b4c61', light:1.22, ambient:.78, shadow:.65,
    water:'#183247', exposure:.9, lowSky:'#3a4e63', cloudPower:.43, stars:.83,
  },
};

const noise = `
float hash21(vec2 p) {
  p = fract(p*vec2(123.34,456.21));
  p += dot(p,p+45.32);
  return fract(p.x*p.y);
}
float valueNoise(vec2 p) {
  vec2 i=floor(p), f=fract(p);
  f=f*f*(3.0-2.0*f);
  return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),
    mix(hash21(i+vec2(0,1)),hash21(i+vec2(1,1)),f.x),f.y);
}
float cloudNoise(vec2 p) {
  float v=0.0, a=.55;
  mat2 warp=mat2(.85,.52,-.52,.85);
  for (int i=0;i<5;i++) {
    v+=a*valueNoise(p);
    p=warp*p*2.04+vec2(3.4,5.9);
    a*=.51;
  }
  return v;
}`;

function sky(image) {
  let dome=null;
  if(image){
    dome=new Texture(image);
    dome.colorSpace=SRGBColorSpace;
    dome.wrapS=RepeatWrapping;
    dome.flipY=false;
    dome.needsUpdate=true;
  }
  return new Mesh(new SphereGeometry(9300,32,20),new ShaderMaterial({
    side:BackSide, depthWrite:false, depthTest:false, toneMapped:false,
    defines:dome?{HAS_DOME:1}:{},
    uniforms: {
      dome:{value:dome}, skyRow:{value:0},
      zenith:{value:new Color()}, horizon:{value:new Color()}, cloud:{value:new Color()},
      shaded:{value:new Color()}, sunColor:{value:new Color()}, lowSky:{value:new Color()},
      lightDirection:{value:new Vector3()}, cloudPower:{value:.7}, stars:{value:0}, clock:{value:0},
    },
    vertexShader:`
      varying vec3 world;
      void main() {
        world=(modelMatrix*vec4(position,1.0)).xyz;
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);
        gl_Position.z=gl_Position.w*.999999;
      }`,
    fragmentShader:`
      uniform vec3 zenith,horizon,cloud,shaded,sunColor,lowSky,lightDirection;
      uniform float cloudPower,stars,clock;
      #ifdef HAS_DOME
      uniform sampler2D dome;
      uniform float skyRow;
      #endif
      varying vec3 world;
      ${noise}
      void main() {
        vec3 d=normalize(world-cameraPosition);
        float elev=max(0.0,d.z);
        float towards=max(0.0,dot(d,lightDirection));
        vec3 color=mix(horizon,zenith,1.0-exp(-2.65*pow(elev,.72)));
        color=mix(color,lowSky,smoothstep(.0,.22,-d.z));
        color+=sunColor*(pow(towards,11.0)*.063+pow(towards,92.0)*.105)*(1.0-.4*stars);
        float disc=smoothstep(.99960,.99993,towards)*smoothstep(.015,.06,d.z);
        color+=disc*sunColor*mix(.85,.46,stars)*(1.-smoothstep(.75,1.1,cloudPower));
        vec2 field=d.xy/max(.16,.28+d.z)*vec2(2.3,2.9)+vec2(14.7,23.1)+vec2(clock*.0009,0);
        float body=cloudNoise(field+cloudNoise(field*.78)*.78);
        float density=clamp(smoothstep(.44,.74,body)*cloudPower+.23*smoothstep(.9,1.3,cloudPower),.0,1.)*smoothstep(.003,.13,d.z);
        float silver=smoothstep(.49,.71,cloudNoise(field-vec2(.095,.06)));
        vec3 cloudColor=mix(shaded,cloud,.47+silver*.49);
        color=mix(color,cloudColor,density*.94);
        #ifdef HAS_DOME
        // The page packs four HDR sky domes as sRGB hemispheres. Align
        // each bright region with the light direction in campus space.
        float bearingRad=atan(d.x,d.y);
        float az=atan(lightDirection.x, lightDirection.y);
        float h=asin(clamp(d.z,0.0,1.0))/1.57079632679;
        float u=(bearingRad-az)*.159154943+.59497;
        if(skyRow<.5)h*=1.085;
        else if(skyRow<1.5)u+=.07;
        else if(skyRow<2.5)h*=.66;
        vec2 domeUv=vec2(u+clock*.000048,(skyRow+clamp(1.-h,.004,.996))*.25);
        // atan jumps by a full turn looking south. Wrap its derivatives
        // before LOD selection to keep the four sky rows from bleeding.
        vec2 du=dFdx(domeUv), dv=dFdy(domeUv);
        du.x-=floor(du.x+.5); dv.x-=floor(dv.x+.5);
        vec3 clouds=textureGrad(dome,domeUv,du,dv).rgb;
        float atmosphere=smoothstep(.018,.13,d.z);
        color=mix(color,clouds,atmosphere*(skyRow>2.5?.69:.87));
        color+=disc*sunColor*.87*(1.-smoothstep(.81,1.1,cloudPower));
        #endif
        vec2 starField=vec2(atan(d.y,d.x),asin(clamp(d.z,-1.0,1.0)))*176.0;
        vec2 starCell=floor(starField), seed=vec2(hash21(starCell),hash21(starCell+9.34));
        float dotStar=1.0-smoothstep(.02,.19,length(fract(starField)-(.24+seed*.51)));
        float spark=dotStar*step(.993,seed.x)*stars*(1.0-density)*smoothstep(.09,.58,d.z);
        color+=vec3(.7,.81,1.0)*spark*.7;
        // The far Chengdu plain fades into soft, distant foothills.
        vec2 bearing=normalize(d.xy+vec2(1.e-7));
        float rough=cloudNoise(bearing*10.8+vec2(7.2,15.));
        float back=.010+.043*rough+.034*valueNoise(bearing*4.3);
        float fore=.005+.034*cloudNoise(bearing*13.3)+.011*valueNoise(bearing*5.3);
        float farRidge=1.-smoothstep(back-.00065,back+.0016,d.z);
        float nearRidge=1.-smoothstep(fore-.0006,fore+.001,d.z);
        color=mix(color,lowSky*.82,.53*farRidge);
        color=mix(color,lowSky*.93,.58*nearRidge);
        color=mix(color,lowSky,1.-smoothstep(-.014,.029,d.z));
        gl_FragColor=vec4(color,1.0);
        #include <colorspace_fragment>
      }`,
  }));
}

const waterShader = {
  name:'CampusWater',
  uniforms: {
    ...UniformsUtils.clone(UniformsLib.fog),
    color:{value:new Color('#34746b')}, tDiffuse:{value:null}, textureMatrix:{value:new Matrix4()},
    skyTint:{value:new Color('#bacbd3')}, sunTint:{value:new Color('#fff5e1')},
    lightDirection:{value:new Vector3(-.51,-.69,.76).normalize()},
    waterCenter:{value:new Vector2()}, waterExtent:{value:new Vector2(1,1)},
    seconds:{value:0}, mirrored:{value:0},
  },
  vertexShader:`
    uniform mat4 textureMatrix;
    varying vec4 mirrorCoord;
    varying vec3 waterWorld;
    #include <fog_pars_vertex>
    void main() {
      waterWorld=(modelMatrix*vec4(position,1.0)).xyz;
      mirrorCoord=textureMatrix*vec4(position,1.0);
      vec4 mvPosition=modelViewMatrix*vec4(position,1.0);
      gl_Position=projectionMatrix*mvPosition;
      #include <fog_vertex>
    }`,
  fragmentShader:`
    uniform vec3 color,skyTint,sunTint,lightDirection;
    uniform vec2 waterCenter,waterExtent;
    uniform sampler2D tDiffuse;
    uniform float seconds,mirrored;
    varying vec4 mirrorCoord;
    varying vec3 waterWorld;
    #include <fog_pars_fragment>
    void main() {
      vec2 p=waterWorld.xy;
      vec3 view=normalize(cameraPosition-waterWorld);
      vec2 waterUv=(p-waterCenter)/max(waterExtent,vec2(1.));
      float edge=length(waterUv);
      float shallow=smoothstep(.67,.95,edge);
      float shore=smoothstep(.84,1.0,edge);
      float shoreNoise=.55+.45*sin(dot(p,vec2(.28,1.12))*1.7+sin(dot(p,vec2(.11,-.19))));
      float t=seconds;
      float a=dot(p,vec2(.194,.34))+t*.83;
      float b=dot(p,vec2(.524,-.263))-t*.64;
      float c=dot(p,vec2(-1.17,1.29))+t*1.11;
      float micro=sin(dot(p,vec2(3.7,2.1))+t*1.6)*.0045
        +cos(dot(p,vec2(-2.4,4.1))-t*1.15)*.0035;
      vec2 slope=vec2(sin(a)*.048+cos(b)*.023+micro, cos(a)*.041+sin(c)*.018-micro);
      vec3 n=normalize(vec3(slope,1.0));
      vec3 bounce=reflect(-view,n);
      float fresnel=pow(1.0-max(.0,dot(n,view)),2.45);
      vec3 reflected=skyTint*(.68+.23*max(0.0,bounce.z));
      if (mirrored>.5) {
        vec2 ripple=clamp(mirrorCoord.xy/max(.001,mirrorCoord.w)+slope*(.033+.027*fresnel),.001,.999);
        vec3 sampled=texture2D(tDiffuse,ripple).rgb;
        reflected=mix(reflected,sampled,.78);
      }
      float lobe=max(.0,dot(bounce,lightDirection));
      vec3 glint=sunTint*(pow(lobe,120.0)*.34+pow(lobe,33.0)*.038);
      float bands=sin(dot(p,vec2(.26,1.1))+sin(b)*.92+t*.86)*.016;
      float variation=.5+.23*sin(.16*p.x+.07*p.y)+.27*cos(.13*p.y-.046*p.x)
        +.035*sin(dot(p,vec2(1.7,-2.3))+t*.42);
      vec3 bottom=color*(.65+.24*variation+bands);
      float pond=step(157.,p.y);
      bottom*=mix(vec3(1.),vec3(.602,.502,.336),pond);
      bottom*=1.-shallow*(.028+.034*shoreNoise);
      // The source panoramas show a dark green-grey lake. Limit grazing-angle
      // sky reflection so the midday surface does not read as pale cyan.
      vec3 waterColor=mix(bottom,reflected*vec3(.76,.91,.85),.05+.32*fresnel+.042*pond)+glint;
      waterColor=mix(waterColor,waterColor*vec3(.86,.93,.88),shore*(.075+.065*shoreNoise));
      gl_FragColor=vec4(waterColor,1.0);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      #include <fog_fragment>
    }`,
};

function outline(points,reverse=false) {
  const shape = new Shape();
  const ring = reverse ? points.toReversed() : points;
  shape.moveTo(...ring[0]);
  for (const xy of ring.slice(1)) shape.lineTo(...xy);
  shape.closePath();
  return shape;
}

function shoreline(edge,center,scale=.965) {
  const inner=edge.map(([x,y]) => [center[0]+(x-center[0])*scale,center[1]+(y-center[1])*scale]);
  const shape=outline(edge);
  shape.holes.push(outline(inner,true));
  return shape;
}

function addCanteenFiveCrossings(scene) {
  // Keep the crossings as a small overlay because the source road is already
  // authored in the exported campus geometry. The raised marks remain visible
  // above the road's material and do not affect navigation or collisions.
  const marks=new Group();
  marks.name='五食堂周边人行横道';
  const crossings=[
    {point:[380,333],dir:[-.66,.75]},
    {point:[365,344],dir:[-.66,.75]},
  ];
  const width=6.5;
  for (const {point,dir} of crossings) {
    const normal=[-dir[1],dir[0]];
    for (let i=-3;i<=3;i++) {
      const along=i*.88, half=.18, span=width*.47;
      const p=[point[0]+dir[0]*along,point[1]+dir[1]*along];
      const corners=[
        [p[0]+normal[0]*span+dir[0]*half,p[1]+normal[1]*span+dir[1]*half],
        [p[0]-normal[0]*span+dir[0]*half,p[1]-normal[1]*span+dir[1]*half],
        [p[0]-normal[0]*span-dir[0]*half,p[1]-normal[1]*span-dir[1]*half],
        [p[0]+normal[0]*span-dir[0]*half,p[1]+normal[1]*span-dir[1]*half],
      ];
      const stripe=new Mesh(new ShapeGeometry(outline(corners)),new MeshBasicMaterial({color:'#d7d8d0'}));
      stripe.position.z=.092;
      marks.add(stripe);
    }
  }
  scene.add(marks);
}

// A time-of-day or season change must refresh the lake in the same draw.
// Throttle only camera motion when the next animated draw is guaranteed.
export function reflectionClock(compact) {
  let lastScene=null,lastView=null,updated=-Infinity;
  return (environment,view,now,animated)=>{
    if (environment===lastScene){
      if (view===lastView) return false;
      if (animated && now-updated<(compact?84:52)) return false;
    }
    lastScene=environment;lastView=view;updated=now;
    return true;
  };
}

// The planar reflection camera is cloned from the main camera. Dynamic actors
// are useful in the direct view, while their second draw in the water pass is
// noisy and expensive. Keep both actor layers out of the mirrored scene.
export function isolateReflectionCamera(camera) {
  camera.layers.disable(27);
  camera.layers.disable(28);
  return camera;
}

function addWater(world, atlas, renderer, compact) {
  const canReflect = renderer.extensions.has('EXT_color_buffer_float');
  return atlas.waters.map(({edge,height,retained,center,radius,name,bounds},i) => {
    const geometry = new ShapeGeometry(outline(edge));
    const size = compact ? 384 : 652;
    const pond=name==='映月潭';
    const [x0,y0,x1,y1]=bounds ?? [
      Math.min(...edge.map(([x])=>x)),Math.min(...edge.map(([,y])=>y)),
      Math.max(...edge.map(([x])=>x)),Math.max(...edge.map(([,y])=>y)),
    ];
    let mesh;
    if ((!i || pond) && canReflect) {
      mesh = new Reflector(geometry,{textureWidth:size,textureHeight:size,multisample:0,clipBias:.0012,shader:waterShader});
      mesh.material.uniforms.mirrored.value = 1;
      // Reuse the planar texture when only wind ripples change.
      const refresh=reflectionClock(compact);
      const reflect = mesh.onBeforeRender;
      mesh.onBeforeRender = function(renderer,scene,camera) {
        // Render one reflecting area per view. Flat auxiliary water stays
        // out of the live pass and never invokes another reflection.
        if(world.mirroring || this.material.uniforms.mirrored.value<.5) return;
        const view=camera.matrixWorld.elements.join(',')+'/'+camera.projectionMatrix.elements.join(',');
        if(!refresh(world.reflectionKey,view,performance.now(),world.animated))return;
        world.mirroring = true;
        isolateReflectionCamera(this.getReflectionCamera(camera));
        try { reflect.call(this,renderer,scene,camera); }
        finally { world.mirroring = false; }
      };
    } else {
      const uniforms = UniformsUtils.clone(waterShader.uniforms);
      mesh = new Mesh(geometry,new ShaderMaterial({...waterShader,uniforms,fog:true}));
    }
    mesh.material.fog = true;
    mesh.material.uniforms.waterCenter.value.set((x0+x1)*.5,(y0+y1)*.5);
    mesh.material.uniforms.waterExtent.value.set(Math.max(1,(x1-x0)*.5),Math.max(1,(y1-y0)*.5));
    mesh.position.z = height+(retained ? .012 : 0);
    mesh.renderOrder = 3;
    world.scene.add(mesh);
    if (name==='梦云湖' || name==='映月潭') {
      const shore = new Mesh(new ShapeGeometry(shoreline(edge,[(x0+x1)*.5,(y0+y1)*.5])),new MeshBasicMaterial({
        color:name==='梦云湖' ? '#526f64' : '#776b55', transparent:true, opacity:.14,
        depthWrite:false, side:DoubleSide,
      }));
      shore.position.z = height+.018;
      shore.renderOrder = 4;
      world.scene.add(shore);
    }
    return {mesh, center:new Vector3(...center), radius};
  });
}

function horizonGround(atlas) {
  const box = outline([[-14500,-14500],[14500,-14500],[14500,14500],[-14500,14500]]);
  box.holes.push(outline(atlas.boundary,true));
  const material = new MeshStandardMaterial({color:'#80976e',roughness:1});
  material.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>','#include <common>\nvarying vec2 worldGround;')
      .replace('#include <begin_vertex>','#include <begin_vertex>\nworldGround=(modelMatrix*vec4(position,1.)).xy;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>',`#include <common>\nvarying vec2 worldGround;\n${noise}`)
      .replace('#include <color_fragment>',`#include <color_fragment>
        float broad=cloudNoise(worldGround*.0023);
        float fine=valueNoise(worldGround*.154);
        diffuseColor.rgb *= .92+.23*broad+.07*fine;
      `);
  };
  const mesh = new Mesh(new ShapeGeometry(box),material);
  mesh.position.z = -.18;
  mesh.receiveShadow = true;
  return mesh;
}

function fitShadow(sun,target,distance) {
  const span = distance < 330 ? 160+distance*.42 : 810;
  const anchor = distance < 330 ? target : new Vector3(344,179,10);
  const reference = new Vector3(
    Math.floor(anchor.x/36)*36,Math.floor(anchor.y/36)*36,Math.max(4,anchor.z),
  );
  const key = `${reference.x}:${reference.y}:${Math.floor(span/36)}`;
  if (sun.userData.key===key) return false;
  sun.userData.key = key;
  sun.target.position.copy(reference);
  sun.position.copy(reference).addScaledVector(sun.userData.vector,1550);
  const camera = sun.shadow.camera;
  camera.left=-span; camera.right=span; camera.top=span; camera.bottom=-span;
  camera.near=550; camera.far=2590;
  camera.updateProjectionMatrix();
  sun.shadow.normalBias = span > 340 ? .16 : .055;
  return true;
}

export function createRenderer(canvas, data, atlas) {
  const narrow = Math.min(window.innerWidth,window.innerHeight)<640 || matchMedia('(pointer: coarse)').matches;
  const compact = narrow || Math.min(window.innerWidth,window.innerHeight)<540;
  const renderer = new WebGLRenderer({
    canvas, antialias:true, powerPreference:'high-performance', alpha:false,
  });
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.toneMapping = ACESFilmicToneMapping;
  function configureShadow() {
    // Three.js 0.187 removed PCFSoftShadowMap. Keep one supported shadow path
    // across desktop and mobile rather than triggering a runtime fallback.
    renderer.shadowMap.type = PCFShadowMap;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.autoUpdate = false;
    renderer.shadowMap.needsUpdate = true;
  }
  configureShadow();
  const scene = new Scene();
  scene.background = new Color('#b0c7cb');
  scene.fog = new Fog('#c7d6d7',250,2400);

  const {campus,city} = splitExport(data.meshes,atlas.waters);
  const atmosphere=createAtmosphere(scene,atlas,campus);
  const model=meshes=>shadeCampus(createModel({meshes,views:data.views},{classify}).group,atmosphere.uniforms);
  const campusModel=model(campus);
  scene.add(campusModel);
  const realismDetails=createRealismDetails(scene,atlas,{compact});
  realismDetails.traverse((object) => {
    if (object.isInstancedMesh) {
      object.computeBoundingSphere();
      object.computeBoundingBox();
    }
  });
  addCanteenFiveCrossings(scene);
  const leaves=growTips(scene,campusModel,atmosphere.uniforms,compact);
  data.meshes.length = 0;
  const cityLayer = new Group();
  cityLayer.name = '校外估景';
  if (city.length) {
    const cityModel = model(city);
    cityModel.traverse((object) => { object.castShadow = false; });
    cityLayer.add(cityModel);
  }
  scene.add(cityLayer);

  const skies = sky(atlas.dome);
  skies.renderOrder = -20;
  skies.frustumCulled = false;
  skies.position.set(340,160,0);
  scene.add(skies);
  const surroundings = horizonGround(atlas);
  const hasCityGround = city.some(({name}) => name.startsWith('远景地'));
  if (!hasCityGround) scene.add(surroundings);
  const sun = new DirectionalLight();
  const fill = new HemisphereLight();
  sun.castShadow = true;
  sun.shadow.camera.up.set(0,0,1);
  const shadowSize = Math.min(renderer.capabilities.maxTextureSize,compact ? 1536 : 4096);
  sun.shadow.mapSize.set(shadowSize,shadowSize);
  sun.shadow.bias = -.00011;
  sun.shadow.normalBias = .15;
  sun.shadow.radius = compact ? .9 : 2.1;
  scene.add(sun,sun.target,fill);
  const world = {scene,light:'day',season:'summer',cityVisible:true};
  const waters = addWater(world,atlas,renderer,compact);
  const life=createLife(scene,atlas);
  const traffic=createTraffic(scene,atlas);
  let cityVisible = true;
  const refTarget = new Vector3();
  const projection = new Vector3();
  const begin = performance.now();

  function setLight(mode) {
    const cold=world.season==='winter';
    const p = cold && mode==='day' ? {...lightProfiles.rain, zenith:'#9caec6',horizon:'#e2ebf2',fog:'#dbe1ea',light:1.59,water:'#365d6b'} : lightProfiles[mode];
    atmosphere.set(mode,world.season,p);
    world.light = mode;
    renderer.toneMappingExposure = p.exposure;
    sun.color.set(p.sunColor);
    sun.intensity = p.light;
    sun.shadow.intensity = p.shadow;
    sun.userData.vector = new Vector3(...p.heading).normalize();
    sun.userData.key = '';
    fill.color.set(mode==='night' ? '#9fb8dd' : mode==='dusk' ? '#dddef3' : '#d5ebff');
    fill.groundColor.set(p.ground);
    fill.intensity = p.ambient;
    scene.fog.color.set(p.fog);
    scene.background.set(p.horizon);
    surroundings.material.color.set(p.ground);
    const un = skies.material.uniforms;
    un.skyRow.value = mode==='night'?3:mode==='dusk'?2:(mode==='rain'||cold)?1:0;
    un.zenith.value.set(p.zenith);
    un.horizon.value.set(p.horizon);
    un.cloud.value.set(p.cloud);
    un.shaded.value.set(p.skyShadow);
    un.sunColor.value.set(p.sunColor);
    un.lowSky.value.set(p.fog);
    un.lightDirection.value.copy(sun.userData.vector);
    un.cloudPower.value = p.cloudPower;
    un.stars.value = p.stars;
    for (const {mesh:{material}} of waters) {
      material.uniforms.color.value.set(p.water);
      material.uniforms.skyTint.value.set(p.horizon);
      material.uniforms.sunTint.value.set(p.sunColor);
      material.uniforms.lightDirection.value.copy(sun.userData.vector);
    }
  }
  function setSeason(season) {
    world.season=season;
    setLight(world.light);
  }
  setLight('day');

  function resize(width,height) {
    const pixels = compact ? 1_520_000 : 3_200_000;
    renderer.setPixelRatio(Math.min(devicePixelRatio||1,compact ? 1.45 : 1.85,Math.sqrt(pixels/(width*height))));
    renderer.setSize(width,height,false);
  }

  function render(cameraDriver, time, motionAllowed) {
    const {camera,mode} = cameraDriver;
    const distance = cameraDriver.distance();
    camera.updateMatrixWorld();
    if (mode==='fly') {
      camera.getWorldDirection(refTarget).multiplyScalar(distance).add(camera.position);
      refTarget.z = 0;
    } else refTarget.copy(mode==='walk' ? camera.position : cameraDriver.controls.target);
    if (fitShadow(sun,refTarget,distance)) renderer.shadowMap.needsUpdate = true;
    const visible = mode==='walk' || cityVisible;
    world.cityVisible = cityLayer.visible = visible;
    world.animated=motionAllowed;
    world.reflectionKey=[world.light,world.season,visible,mode,motionAllowed].join('/');
    if (hasCityGround && !visible && !surroundings.parent) scene.add(surroundings);
    if (hasCityGround && visible && surroundings.parent) surroundings.removeFromParent();
    const broadOverview = mode==='orbit' && distance>530;
    scene.fog.near = broadOverview ? distance*.56 + 310 : distance*.44 + (mode==='walk' ? 38 : 235);
    const wet=world.light==='rain' || world.season==='winter';
    scene.fog.far = broadOverview ? distance*.88 + (wet?2700:2900)
      : distance*.70 + (mode==='walk' ? (wet?590:1420) : (wet?1600:2360));
    const seconds = motionAllowed ? (time-begin)*.001 : 0;
    skies.material.uniforms.clock.value = seconds;
    let nearestWater=null, closest=Infinity;
    for (const water of waters) {
      const {center,radius,mesh}=water;
      mesh.material.uniforms.seconds.value=seconds;
      if(!mesh.isReflector)continue;
      const near=refTarget.distanceTo(center)/Math.max(24,radius);
      if (near<closest) { closest=near; nearestWater=water; }
    }
    for(const water of waters) {
      water.mesh.material.uniforms.mirrored.value=water===nearestWater ? 1 : 0;
    }
    leaves(camera.position);
    const flakes=atmosphere.tick(seconds,camera,canvas.height,motionAllowed);
    const active=life.step(seconds,camera,motionAllowed,world.light==='rain' && world.season!=='winter');
    const cars=traffic.step(seconds,camera,motionAllowed,world.light==='night' || world.light==='dusk',visible);
    renderer.render(scene,camera);
    if(active || cars || flakes)return 2;
    return waters.some(({center,radius}) => {
      if (camera.position.distanceTo(center)>320+radius) return false;
      projection.copy(center).project(camera);
      return Math.abs(projection.x)<1.45 && Math.abs(projection.y)<1.65 && projection.z<1;
    });
  }

  function dispose() {
    scene.traverse((node) => {
      node.geometry?.dispose?.();
      if (Array.isArray(node.material)) node.material.forEach((mat) => mat?.dispose?.());
      else node.material?.dispose?.();
    });
    renderer.dispose();
  }

  return { renderer, scene, cityLayer, compact, hasCity:city.length>0, resize, render, setLight, setSeason, configureShadow, dispose,
    setCity:(next) => { cityVisible=next; } };
}
