import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { gunzipSync } from 'node:zlib';
import { Scene, MeshStandardMaterial, PerspectiveCamera } from 'three';
import { createModel } from '../../viewer/src/model.js';
import { filmPosition, formatTime, stops, shortStops, hours, worldTime, sourceTime, switchTime } from '../src/film.js';
import { rangeOf } from '../preview.mjs';
import { classify, createAtmosphere, bakeLight, seasons, shadeCampus } from '../src/atmosphere.js';
import { branches, leafMask } from '../src/branches.js';
import { isolateReflectionCamera, lightProfiles, reflectionClock } from '../src/render.js';
import { landmarks } from '../src/places.js';

const read=(name)=>readFile(new URL('../../work/'+name,import.meta.url));
const flight=await read('film/route.json').then(JSON.parse);
const lamps=await read('film/practicals.json').then(JSON.parse);
const model=JSON.parse(gunzipSync(await read('scene.gz')));

test('倒影摄像机排除行人与车辆动态层',()=>{
  const camera=new PerspectiveCamera();
  camera.layers.enable(27);
  camera.layers.enable(28);
  isolateReflectionCamera(camera);
  assert.equal(camera.layers.mask & (1<<27),0);
  assert.equal(camera.layers.mask & (1<<28),0);
  assert.ok(camera.layers.mask & 1);
});

test('九段航线与网页跳转共用时基，首尾相同，跨章定位不偏移',()=>{
  assert.equal(flight.duration,180);
  assert.equal(flight.hz,4);
  assert.equal(flight.path.length,721);
  assert.equal(flight.chapters.length,9);
  assert.deepEqual(flight.path[0],flight.path.at(-1));
  assert.equal(formatTime(145),'02:25');
  assert.equal(formatTime(179.999),'02:59');
  for(const [i,[t]] of flight.chapters.entries()){
    assert.equal(filmPosition(t,flight).chapter,i);
    assert.equal(filmPosition(t-1/60,flight).chapter,Math.max(i-1,0));
  }
  for(const [,,z] of flight.path)assert.ok(Number.isFinite(z) && z>=0 && z<=360);
  for(const list of [stops,hours])assert.ok(list.every(([t],i)=>i===0?t===0:t>list[i-1][0]));
  const ids=new Set(landmarks.map(({id})=>id));
  for(let i=0;i<=10800;i++){
    const {place,light,season,x,y}=filmPosition(i/60,flight);
    assert.ok(ids.has(place),place);
    assert.ok(lightProfiles[light]);
    assert.ok(seasons.includes(season));
    assert.ok(Number.isFinite(x+y));
  }
  assert.equal(filmPosition(111,flight).place,'ginkgo');
  assert.equal(filmPosition(111,flight).season,'autumn');
  assert.equal(filmPosition(141,flight).light,'night');
  assert.equal(filmPosition(152,flight).season,'winter');
  assert.equal(filmPosition(-17,flight).i,0);
  assert.equal(filmPosition(NaN,flight).i,0);
  assert.equal(filmPosition(182,flight).i,720);
});

test('竖屏航线独立采样，切换画幅保留时段，地图和地标字幕可用',()=>{
  const mobile=flight.portrait;
  assert.equal(mobile.duration,90);
  assert.equal(mobile.chapters.length,11);
  assert.equal(mobile.path.length,361);
  assert.deepEqual(mobile.path.at(-1),mobile.path[0]);
  assert.ok(shortStops.every(([t],i)=>i===0?t===0:t>shortStops[i-1][0]));
  assert.ok(mobile.world.every((t,i)=>i===0?t===0:t>mobile.world[i-1]));
  assert.equal(mobile.world.at(-1),180);
  assert.equal(filmPosition(19.8,mobile).place,'monument');
  assert.equal(filmPosition(30.72,mobile).light,'rain');
  assert.equal(filmPosition(57.4,mobile).place,'ginkgo');
  assert.equal(filmPosition(64.25,mobile).place,'south-lib');
  assert.equal(filmPosition(69,mobile).light,'night');
  assert.equal(filmPosition(76,mobile).season,'winter');
  assert.equal(sourceTime(Infinity,mobile),0);
  assert.equal(sourceTime(2345,mobile),90);
  const ids=new Set(landmarks.map(({id})=>id));
  for(const cut of [flight,mobile]){
    for(const [i,[t]] of cut.chapters.entries()){
      assert.equal(filmPosition(t,cut).chapter,i);
      assert.equal(filmPosition(t-1/60,cut).chapter,Math.max(0,i-1));
    }
    let end=0;
    for(const [a,b,title] of cut.captions){
      assert.ok(a>end && b>a+1.5 && b<=cut.duration && title.length<=18);
      end=b;
    }
    assert.ok(cut.captions.length>=16);
    for(let i=0;i<=60*cut.duration;i++){
      const t=i/60;
      const p=filmPosition(t,cut);
      const world=worldTime(t,cut);
      assert.ok(Math.abs(t-sourceTime(world,cut))<1e-6);
      assert.ok(ids.has(p.place),p.place);
      assert.ok(Number.isFinite(p.x+p.y+p.heading));
      assert.equal(p.light,filmPosition(world,flight).light);
      assert.equal(p.season,filmPosition(world,flight).season);
    }
  }
});
test('本地播放器可以读取头部、末尾和中间片段，拒绝越界范围',()=>{
  assert.deepEqual(rangeOf(undefined,120),{start:0,end:119,partial:false});
  assert.deepEqual(rangeOf('bytes=0-1',120),{start:0,end:1,partial:true});
  assert.deepEqual(rangeOf('bytes=-17',120),{start:103,end:119,partial:true});
  assert.deepEqual(rangeOf('bytes=108-',120),{start:108,end:119,partial:true});
  assert.deepEqual(rangeOf('bytes=45-72',120),{start:45,end:72,partial:true});
  assert.deepEqual(rangeOf('bytes=98-160',120),{start:98,end:119,partial:true});
  for(const invalid of ['bytes=-','bytes=4-3','bytes=2-3,7-8','items=1-4','bytes=-0','bytes=120-','bytes=2E9-'])assert.equal(rangeOf(invalid,120),null);
});

test('林木与楼窗不会错用对方的季节或夜色着色器',()=>{
  assert.equal(classify('行人_5')(87,125,188),11);
  assert.equal(classify('校园路灯_1')(251,245,213),6);
  assert.equal(classify('苗圃_ginkgo_5')(94,132,56),3);
  assert.equal(classify('苗圃_ginkgo_5')(84,72,59),0);
  assert.equal(classify('图书馆北馆 · 弧形玻璃')(66,91,120),1);
  assert.notEqual(classify('篮球场 · 运动面')(71,100,133),1);
  assert.equal(classify('风雨球场 · 风雨球场篮球运动面蓝底红边')(84,92,151),16);
  assert.equal(classify('北区小足球场 · 第1场 · 北区小足球场蓝底红边')(85,93,154),16);
  assert.equal(classify('明德楼 · 结构')(176,90,77),13);
  const samples=model.meshes.filter(m=>m.name.startsWith('苗圃_ginkgo_')).slice(0,1);
  const {group}=createModel({meshes:samples},{classify});
  const first=group.children[0].geometry;
  assert.equal(first.attributes.surfaceType.itemSize,1);
  assert.equal(first.attributes.surfaceType.count,first.attributes.position.count);
  const twig=branches(first,samples[0].name,93);
  assert.equal(twig.index.count,93*6);
  assert.ok(twig.attributes.surfaceType.array.every(i=>i===3));
  assert.ok(twig.attributes.position.array.every(Number.isFinite));
  assert.equal(twig.attributes.position.count,372);
  const alpha=leafMask().image.data.filter((v,i)=>(i&3)===3&&v===255).length;
  assert.ok(alpha>2000 && alpha<12500,alpha);
  shadeCampus(group,{});
  for(const x of group.children)assert.equal(x.material.customProgramCacheKey(),'campus-light-4');
});
test('灯池使用固定世界坐标，树荫独立，灯色偏暖',()=>{
  assert.ok(lamps.points.length>=600 && lamps.rails.length%3===0);
  assert.ok(lamps.points.flat().every(Number.isFinite));
  const crown=lamps.points.filter(([x,y])=>Math.abs(x-478)<.01&&Math.abs(y+110.98)<.76);
  assert.equal(crown.length,3);
  assert.equal(new Set(crown.map(([,y])=>y.toFixed(2))).size,3);
  const map=bakeLight([[0,0,4,10,15,9,4,.7]],[{name:'苗圃_ginkgo_1',t:[[0,0,0,0,1,1,1]]}]);
  const d=map.image.data;
  const idx=(280*1280+275)*4;
  assert.ok(d[idx]>d[idx+1]&&d[idx+1]>d[idx+2]);
  assert.ok(d[idx+3]>90);
  assert.ok(d[idx]>d[idx+16]);
  assert.equal(d[idx+60],0);
  assert.equal(d[idx+63],0);
  map.dispose();
});
test('高空退出天气粒子，减弱动态时不刷新，四季切换能正确清除灯和雨',()=>{
  const scene=new Scene();
  const weather=createAtmosphere(scene,{lamps},[]);
  const cam=new PerspectiveCamera(52,16/9,.15,18000);
  for(const season of seasons)for(const [key,profile] of Object.entries(lightProfiles)){
    weather.set(key,season,profile);
    assert.equal(weather.uniforms.period.value,seasons.indexOf(season));
    assert.equal(weather.uniforms.drizzle.value,key==='rain' && season!=='winter'?1:0);
    assert.equal(weather.uniforms.evening.value>0,['dusk','night'].includes(key));
    cam.position.z=380;
    assert.equal(weather.tick(7,cam,720,true),false);
    cam.position.z=1.72;
    assert.equal(weather.tick(9,cam,720,true),key==='rain'||season!=='summer');
    assert.equal(weather.tick(0,cam,720,false),false);
  }
  const material=new MeshStandardMaterial();
  const shader={uniforms:{},vertexShader:'#include <common>\n#include <begin_vertex>',fragmentShader:'#include <common>\n#include <color_fragment>\n#include <emissivemap_fragment>'};
  shadeCampus({children:[{material}]},weather.uniforms);
  material.onBeforeCompile(shader);
  assert.ok(shader.vertexShader.includes('instanceMatrix*siteVertex'));
  assert.ok(shader.fragmentShader.includes('totalEmissiveRadiance+=baseLight'));
  assert.equal(shader.uniforms.period,weather.uniforms.period);
});

test('倾斜立面的窗玻璃每片使用一档室内明暗，沿对角线不会切断',()=>{
  const vertices=[];
  for (let x=0;x<12;x++){
    const a=x*3.1, b=a+2.4;
    vertices.push(a,0,2,b,0,2,b,0,4.3, a,0,2,b,0,4.3,a,0,4.3);
  }
  const p=Buffer.from(new Float32Array(vertices).buffer).toString('base64');
  const c=Buffer.from(Array.from({length:24},()=>[69,91,142]).flat()).toString('base64');
  const {group}=createModel({meshes:[{name:'测试 · 玻璃窗',p,c,t:[[123.2,25.6,0,-.48,1,1,1]]}]},{classify});
  shadeCampus(group,{});
  const tags=group.children[0].geometry.attributes.surfaceType.array;
  assert.ok(new Set(tags).size>=8);
  for (let i=0;i<tags.length;i+=6){
    assert.ok(tags[i]>=32);
    assert.equal(new Set(tags.slice(i,i+6)).size,1);
  }
});


test('近景版 5400 帧和结尾的机位、时段、字幕与章节在剪切点同步',()=>{
  const {walk}=flight;
  assert.equal(walk.path.length,361);
  assert.equal(walk.duration,90);
  assert.equal(walk.hz,4);
  for(const field of ['shots','chapters','captions'])assert.equal(walk[field].length,18);
  for(const [i,[start,key]] of walk.shots.entries()){
    const [a,b,title]=walk.captions[i];
    assert.equal(start,i*5);
    const labels={3:'慧智楼与明德楼之间',10:'映月潭 · 折桥',12:'六食堂 · 学生生活广场',
      14:'北区小足球场',16:'图书馆南馆 · 钟塔',17:'梦云湖 · 湖心圆台'};
    assert.equal(walk.chapters[i][0],start);
    assert.equal(title,labels[i]??walk.chapters[i][1]);
    assert.ok(start<a && a<b && b<start+5);
    assert.equal(filmPosition(start,walk).place,key);
    assert.equal(filmPosition(start-1/60,walk).chapter,Math.max(0,i-1));
  }
  for(let frame=0;frame<=5400;frame++){
    const t=frame/60,chapter=Math.min(17,Math.floor(frame/300));
    const [start,key,base]=walk.shots[chapter];
    const pos=filmPosition(t,walk);
    assert.equal(pos.chapter,chapter);
    assert.equal(pos.place,key);
    assert.equal(pos.i,Math.floor(frame/15));
    assert.ok(Number.isFinite(pos.x+pos.y+pos.heading));
    assert.ok(Math.abs(worldTime(t,walk)-(base+t-start))<1e-6);
    const light=filmPosition(base+t-start,flight);
    assert.equal(pos.light,light.light);
    assert.equal(pos.season,light.season);
  }
});
test('同地点切换到近景时选对应镜头，航线间切换时保留时段',()=>{
  const {walk,portrait}=flight;
  for(const a of [flight,portrait]){
    for(const [time,id] of (a===flight?stops:shortStops)){
      const entry=walk.shots.find(s=>s[1]===id);
      assert.equal(switchTime(time,a,walk),entry?.[0]??0,id);
    }
    for(const [time,id] of walk.shots){
      const back=switchTime(time+2,walk,a);
      assert.ok(back>=0 && back<=a.duration);
      if((a===flight?stops:shortStops).some(s=>s[1]===id))
        assert.equal(filmPosition(back,a).place,id);
      else assert.ok(Math.abs(worldTime(back,a)-worldTime(time+2,walk))<1e-6);
    }
  }
  for(let t=0;t<=180;t+=.125){
    const dt=switchTime(switchTime(t,flight,portrait),portrait,flight)-t;
    assert.ok(Math.abs(dt)<1.e-6);
  }
});


test('从黄昏快速切到夜色，湖面不保留上一季或上一时段的倒影',()=>{
  for(const compact of [false,true]){
    const refresh=reflectionClock(compact);
    assert.equal(refresh('dusk/summer','lake',100,true),true);
    assert.equal(refresh('dusk/summer','lake',105,true),false);
    assert.equal(refresh('dusk/summer','move',108,true),false);
    assert.equal(refresh('dusk/winter','move',111,true),true);
    assert.equal(refresh('night/winter','move',115,true),true);
    assert.equal(refresh('night/winter','move',118,true),false);
    assert.equal(refresh('night/winter','new',123,false),true);
    assert.equal(refresh('night/winter','old',222,true),true);
  }
});
