// Near-camera branch tips use the actual surface of each nursery mesh.
// They are not added to the collision hull, and no work is done in overview.
import {
  BufferGeometry, DataTexture, DoubleSide, DynamicDrawUsage, Float32BufferAttribute,
  InstancedMesh, LinearFilter, LinearMipmapLinearFilter, Matrix4,
  RGBAFormat, Uint8BufferAttribute, Vector3,
} from 'three';
import { shadeCampus } from './atmosphere.js';

function generator(initial) {
  let state=initial;
  return ()=>((state=Math.imul(state,1664525)+1013904223>>>0)/4294967296);
}

// Two sprays share one sampler and material. Work in tile units, leaving
// transparent margins so the two silhouettes stay separate as mips recede.
export function leafMask() {
  const size=128;
  const bytes=new Uint8Array(2*size*size*4);
  const stem=t=>.49+.034*Math.sin(5.8*t);
  for(const fan of [false,true]){
    const rand=generator(fan?137:71);
    function paint(x,y,d,tone){
      const at=4*(y*size*2+(fan?size:0)+x);
      const alpha=Math.min(1,.5+size*d);
      if(alpha<=0)return;
      const rgb=bytes[at]+alpha*(255*Math.min(1,tone)-bytes[at]);
      bytes[at]=bytes[at+1]=bytes[at+2]=Math.round(rgb);
      bytes[at+3]=Math.max(bytes[at+3],Math.round(255*alpha));
    }
    for(let y=0;y<size;y++){
      const v=(y+.5)/size, center=stem(v);
      for(let x=0;x<size;x++){
        const at=4*(y*size*2+(fan?size:0)+x);
        // Neutral RGB outside the silhouette avoids black mip fringes.
        bytes[at]=bytes[at+1]=bytes[at+2]=212;
        paint(x,y,Math.min(.012-.009*v-Math.abs((x+.5)/size-center),v-.022,.76-v),.65);
      }
    }
    function leaf(t,angle,length,width){
      const base=stem(t), cs=Math.cos(angle), sn=Math.sin(angle);
      const bend=(rand()-.5)*.042, light=.78+.12*t+.12*rand();
      const half=fan?length*.62:width+.039;
      const x0=Math.max(0,Math.floor((base+Math.min(0,cs*length)-sn*half)*size));
      const x1=Math.min(size,Math.ceil((base+Math.max(0,cs*length)+sn*half)*size));
      const y0=Math.max(0,Math.floor((t-Math.abs(cs)*half)*size));
      const y1=Math.min(size,Math.ceil((t+sn*length+Math.abs(cs)*half)*size));
      for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){
        const dx=(x+.5)/size-base, dy=(y+.5)/size-t;
        const along=dx*cs+dy*sn, across=dy*cs-dx*sn;
        if(along<0 || along>length)continue;
        const p=along/length;
        let d,tone;
        if(fan){
          // A petiole opens into two lobes. Veins radiate from the joint.
          const joint=along-length*.29;
          const side=joint*width*1.45-Math.abs(across);
          if(side<-.005 && Math.abs(across)>.011)continue;
          const a=Math.atan2(across,joint);
          const r=Math.sqrt(joint*joint+across*across);
          const notch=.22*Math.max(0,1-Math.abs(a-bend*4)*5);
          const rim=length*.71*(.97-notch+.024*Math.cos(16*a)+.013*Math.sin(29*a));
          d=Math.max(Math.min(.006-Math.abs(across),-joint+.01),Math.min(side,rim-r));
          tone=.84+.15*p+.056*Math.cos(38*a)*p-.06*Math.abs(a);
        }else{
          // Curved, alternating oval blades with a raised midrib.
          const arch=Math.max(0,4*p*(1-p));
          const q=across-bend*arch;
          d=width*Math.sqrt(arch)*(1.14-.28*p)-Math.abs(q);
          if(d<-.005)continue;
          tone=.97+.085*q/width-.15*Math.abs(q)/width
            +.11*Math.max(0,1-Math.abs(q)*150)+.024*Math.cos(32*p-44*Math.abs(q));
        }
        paint(x,y,d,light*tone);
      }
    }
    const pairs=fan?4:5;
    for(let i=0;i<pairs;i++)for(const sign of [-1,1]){
      const f=i/(pairs-1), t=(fan?.162+.44*f:.087+.519*f)+(sign===1?.047:0)+rand()*.022;
      const a=(fan?.25+.43*f:.14+.54*f)+.15*rand(), spread=.87+.16*Math.sin(3.7*f)+.09*rand();
      leaf(t,sign===1?a:Math.PI-a,(fan?.33:.394)*spread,fan?.86+.14*rand():.062+.022*rand());
    }
    leaf(.706,1.43,.264,fan?.95:.074);
  }
  const map=new DataTexture(bytes,2*size,size,RGBAFormat);
  map.minFilter=LinearMipmapLinearFilter;
  map.magFilter=LinearFilter;
  map.generateMipmaps=true;
  map.needsUpdate=true;
  return map;
}

export function branches(source,name,count) {
  const {position,color,surfaceType,normal}=source.attributes;
  const a=new Vector3(),b=new Vector3(),c=new Vector3();
  const n=new Vector3(),tangent=new Vector3(),side=new Vector3(),base=new Vector3();
  const isBush=name.includes('_bush_'), willow=name.includes('_willow_');
  const fan=name.includes('_ginkgo_'), camphor=name.includes('_platanus_');
  const length=isBush?.36:willow?1.35:fan?.91:camphor?.86:.93;
  const breadth=willow?.18:fan?.50:camphor?.39:.46;
  const temp=new Vector3(), tint=new Vector3(), lightNormal=new Vector3();
  function sample(out,attr,i,u,v){
    return out.fromBufferAttribute(attr,i).multiplyScalar(1-u-v)
      .addScaledVector(temp.fromBufferAttribute(attr,i+1),u)
      .addScaledVector(temp.fromBufferAttribute(attr,i+2),v);
  }
  let area=0;
  const list=[];
  function read(i) {
    a.fromBufferAttribute(position,i);
    b.fromBufferAttribute(position,i+1).sub(a);
    c.fromBufferAttribute(position,i+2).sub(a);
    n.crossVectors(b,c);
    return n.length();
  }
  for(let i=0;i<position.count;i+=3){
    const k=surfaceType.getX(i);
    if(k<2 || k>5)continue;
    const size=read(i);
    if (size>1.e-6) list.push([i,area+=size]);
  }
  if(!area)return null;
  const rand=generator((Math.round(area*19)+name.length*718)|1);
  // Cosmetic variation must not move the original surface samples or change
  // the common prefix between compact and full quality.
  const vary=generator(Math.round(area*113)+name.length);
  const positions=[],colors=[],normals=[],tags=[],uv=[],index=[];
  for (let j=0;j<count;j++){
    let l=0,r=list.length-1;
    const scale=area*rand();
    while (l<r) {const h=(l+r)>>1; if (scale<list[h][1])r=h; else l=h+1;}
    const i=list[l][0];
    read(i);
    n.normalize();
    let u=rand(),v=rand();
    if(u+v>1){u=1-u;v=1-v;}
    const span=length*(.41+.55*rand());
    base.copy(a).addScaledVector(b,u).addScaledVector(c,v);
    if(normal){
      sample(lightNormal,normal,i,u,v);
      if(lightNormal.dot(n)>.05)n.copy(lightNormal).normalize();
    }
    sample(tint,color,i,u,v);
    base.addScaledVector(n,-.14*span);
    tangent.set(rand()-.5,rand()-.5,rand()-(willow?1.47:fan?.34:.45)).addScaledVector(n,.67).normalize();
    side.set(rand()-.5,rand()-.5,.18+.76*vary()).cross(tangent).normalize();
    const width=span*breadth*(.89+.22*vary()), bright=.98+.25*rand();
    const flip=vary()<.5?-1:1;
    for(const [m,h] of [[-1,0],[1,0],[1,1],[-1,1]]){
      a.copy(base).addScaledVector(tangent,span*h).addScaledVector(side,width*m);
      positions.push(a.x,a.y,a.z);
      lightNormal.copy(n).addScaledVector(side,.24*m).addScaledVector(tangent,.18*h).normalize();
      normals.push(lightNormal.x,lightNormal.y,lightNormal.z);
      const gain=bright*(.84+.26*h);
      colors.push(gain*tint.x,gain*tint.y,gain*tint.z);
      tags.push(surfaceType.getX(i));
      uv.push((fan?.5:0)+(m*flip+1)*.25,h);
    }
    const k=4*j;
    index.push(k,k+1,k+2,k,k+2,k+3);
  }
  const g=new BufferGeometry();
  g.setAttribute('position',new Float32BufferAttribute(positions,3));
  g.setAttribute('color',new Float32BufferAttribute(colors,3));
  g.setAttribute('normal',new Float32BufferAttribute(normals,3));
  g.setAttribute('uv',new Float32BufferAttribute(uv,2));
  g.setAttribute('surfaceType',new Uint8BufferAttribute(tags,1));
  g.setIndex(index);
  g.computeBoundingSphere();
  return g;
}

export function growTips(scene,group,uniforms,compact){
  const source=group.children.filter(o=>o.isInstancedMesh && o.name.startsWith('苗圃_') && !o.name.includes('_palm_'));
  if(!source.length)return ()=>{};
  const foliage=source[0].material.clone();
  foliage.side=DoubleSide;
  foliage.flatShading=false;
  foliage.map=leafMask();
  foliage.alphaTest=.42;
  foliage.alphaToCoverage=true;
  shadeCampus({children:[{material:foliage}]},uniforms);
  const shader=foliage.onBeforeCompile;
  foliage.onBeforeCompile=(program,renderer)=>{
    shader(program,renderer);
    program.fragmentShader=program.fragmentShader
      // Light both sides by the crown's outward normal. Winding changes with
      // twig roll and should not randomly turn whole sprays black.
      .replace('#include <normal_fragment_begin>',`
        #include <normal_fragment_begin>
        #ifdef DOUBLE_SIDED
          normal *= faceDirection;
        #endif
      `)
      .replace('#include <alphatest_fragment>',`
        float approach=1.-smoothstep(86.,158.,distSite);
        diffuseColor.a *= .36+.64*approach;
        #include <alphatest_fragment>
      `);
  };
  foliage.customProgramCacheKey=()=> 'campus-tips-2';
  const lists=new Map(), dims=new Matrix4();
  for(const object of source){
    if(!lists.has(object.geometry))lists.set(object.geometry,{items:[],name:object.name});
    const list=lists.get(object.geometry);
    for(let i=0;i<object.count;i++){
      object.getMatrixAt(i,dims);
      const [x,y,z]=dims.elements.slice(12,15);
      list.items.push({x,y,z:z+4,transform:dims.clone()});
    }
  }
  const bins=[];
  for(const [source,{name,items}] of lists) {
    const count=name.includes('_bush_')?125:compact?425:915;
    const geo=branches(source,name,count);
    if(!geo)continue;
    const mesh=new InstancedMesh(geo,foliage,items.length);
    mesh.name='新梢 '+name;
    mesh.count=0;
    mesh.frustumCulled=false;
    mesh.visible=false;
    mesh.receiveShadow=true;
    mesh.instanceMatrix.setUsage(DynamicDrawUsage);
    scene.add(mesh);
    bins.push({mesh,items});
  }
  const last=new Vector3(0,0,1e8);
  return (eye)=>{
    if(eye.distanceToSquared(last)<25)return;
    last.copy(eye);
    const cut=(compact?123:161)**2;
    for(const {mesh,items} of bins) {
      let count=0;
      if(eye.z<178){
        for(const {x,y,z,transform} of items)
          if((x-eye.x)**2+(y-eye.y)**2+(z-eye.z)**2<cut)mesh.setMatrixAt(count++,transform);
      }
      mesh.count=count;
      mesh.visible=count>0;
      if(count)mesh.instanceMatrix.needsUpdate=true;
    }
  };
}
