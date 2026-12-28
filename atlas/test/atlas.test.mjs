import assert from 'node:assert/strict';
import { mkdtemp, readFile, readdir, rm, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { gunzipSync } from 'node:zlib';
import { test } from 'node:test';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { PerspectiveCamera, Ray, Vector3 } from 'three';
import { assembleHtml, defaults } from '../build.mjs';
import { prepareAtlas, validateExport } from '../data.mjs';
import { AtlasCamera, interpolateOrbit, observationPose, orbitPose, overviewPose,
  REAL_OBSERVATION_EYE_HEIGHT, REAL_OBSERVATION_MAX_DISTANCE, REAL_OBSERVATION_MIN_DISTANCE } from '../src/camera.js';
import { buildingIndex } from '../src/picking.js';
import { labelLimit, placeLabelEligible, placeLabels, walkingLabelVisible } from '../src/labels.js';
import { createNavigation, createSightlines, forwardClearance, insidePolygon, WALK_EYE_HEIGHT } from '../src/navigation.js';
import { featured, legacyDormIds, route, searchPlaces } from '../src/places.js';
import { splitExport } from '../src/model-groups.js';
import { makeRayProbe } from './rays.mjs';
import { drawFeature, getMapBounds, layoutMapPins, nearestMapPin } from '../src/map.js';

const read = (path) => readFile(new URL(path,import.meta.url),'utf8');
const [packed, report, plan] = await Promise.all([
  readFile(defaults.scene),readFile(defaults.report,'utf8'),read('../../src/plan.py'),
]);
const scene = validateExport(JSON.parse(gunzipSync(packed)));
const reportData = JSON.parse(report);
const atlas = prepareAtlas(scene,reportData,plan,{});
const nav = createNavigation(atlas);

function meshBounds(entry) {
  const bytes = Buffer.from(entry.p, 'base64');
  let [x0,y0,z0,x1,y1,z1] = [Infinity,Infinity,Infinity,-Infinity,-Infinity,-Infinity];
  for (const [tx,ty,tz,angle,sx,sy,sz] of entry.t) {
    const c = Math.cos(angle), s = Math.sin(angle);
    for (let i=0;i<bytes.length;i+=12) {
      const x=bytes.readFloatLE(i)*sx, y=bytes.readFloatLE(i+4)*sy, z=bytes.readFloatLE(i+8)*sz;
      const wx=tx+x*c-y*s, wy=ty+x*s+y*c, wz=tz+z;
      x0=Math.min(x0,wx);x1=Math.max(x1,wx);
      y0=Math.min(y0,wy);y1=Math.max(y1,wy);
      z0=Math.min(z0,wz);z1=Math.max(z1,wz);
    }
  }
  return {x0,y0,z0,x1,y1,z1};
}

test('所有点位都有校内标签和安全步行起点，检索覆盖别名及类别', () => {
  const ids = new Set(atlas.places.map(({id}) => id));
  assert.ok(ids.size>=25);
  assert.equal(ids.size,atlas.places.length);
  for (const id of [...featured,...route]) assert.ok(ids.has(id),id);
  for (const {name,anchor,start,description} of atlas.places) {
    assert.ok(description.length>15,name);
    assert.ok(insidePolygon(...anchor.slice(0,2),atlas.boundary),name);
    assert.equal(nav.surfaceAt(start.x,start.y),start.z,name);
  }
  assert.ok(searchPlaces(atlas.places,'钟楼').some(({id}) => id==='south-lib'));
  assert.ok(searchPlaces(atlas.places,'ＢＸ').some(({id}) => id==='boxue'));
  for(const [name,expected] of [['善学堂','zhiyuan'],['民大路广场','shiliuzi'],['石榴籽广场','shiliuzi'],['博知堂','auditorium'],
      ['北区学术报告厅','auditorium'],['金杏大道','ginkgo'],['智远楼南侧步行道','silver'],['春晖广场','chunhui']]) {
    assert.equal(searchPlaces(atlas.places,name)[0]?.id,expected,name);
  }
  assert.match(atlas.places.find(({id})=>id==='ginkgo').description,/二、三食堂位于道路南侧/);
  assert.match(atlas.places.find(({id})=>id==='zhiyuan').description,/善学堂位于一层临湖侧/);
  assert.match(atlas.places.find(({id})=>id==='south-lib').description,/蕴华堂/);
  assert.equal(searchPlaces(atlas.places,'银杏大道')[0]?.id,'silver','保留旧路径检索兼容');
  assert.equal(searchPlaces(atlas.places,'智远楼')[0]?.id,'zhiyuan','精确楼名优先于相邻步行道');
  assert.equal(searchPlaces(atlas.places,'南门')[0]?.id,'gate','精确别名优先于名称前缀');
  assert.equal(searchPlaces(atlas.places,'图书馆-南馆')[0]?.id,'south-lib','常见连接符可分词检索');
  assert.ok(searchPlaces(atlas.places,'教学与文化').every(({category}) => category==='study'));
  assert.equal(searchPlaces(atlas.places,'四食堂 篮球场').length,0);
});

test('公开文案不混入内部审计措辞', async () => {
  const banned = /本次审计|本次公开文本核查|公开资料校准|近似表达|模型把|模型中的|重新生成文件|场景演绎|校园绿意|近似还原|模型参考|未取得.*一手资料|步行查看/;
  for (const place of atlas.places) assert.doesNotMatch(place.description,banned,place.name);
  for (const id of ['north-hall','north-pingpong']) {
    assert.doesNotMatch(atlas.places.find((place)=>place.id===id).description,/屋顶|天窗/,id);
  }
  const sources = await Promise.all([
    read('../index.html'),read('../src/main.js'),read('../src/loader.js'),read('../data.mjs'),
    read('../src/map.js'),read('../../src/rooms.py'),read('../../work/rooms/rooms.json'),
  ]);
  for (const source of sources) assert.doesNotMatch(source,banned);
});

test('校内独立楼名可检索，屋面命中对应地点，未核实住宅不入索引', () => {
  const {pick,parts}=buildingIndex(atlas);
  for (const [name,id] of [['建筑学院','architecture'],['后勤管理处','logistics']]) {
    const [place]=searchPlaces(atlas.places,name);
    assert.equal(place.id,id);
    assert.deepEqual(place.anchor.slice(0,2),atlas.features.find(f=>f.name===name).center);
    const [x,y]=place.anchor;
    assert.equal(pick(new Ray(new Vector3(x,y,100),new Vector3(0,0,-1))),id);
  }
  for (const feature of atlas.features) {
    if (feature.kind==='field' || feature.kind==='kindergarten' || feature.name.startsWith('北侧住宅')) continue;
    assert.ok([...parts.values()].some(rows=>rows.some(b=>b[7]===feature.name)),feature.name);
  }
  assert.equal(searchPlaces(atlas.places,'北侧住宅').length,0);
});

test('旋转楼体按射线最近交点选择，遮挡物不可穿透，架空层可穿过', () => {
  const places=[{id:'main',match:'甲楼'},{id:'wing',match:'甲楼 · 东翼'},
    {id:'annex',featureNames:['甲楼 · 东翼 · 附楼']}];
  const rows=[[0,16,8,4,0,0,15,'甲楼'],[0,9,10,2,Math.PI/2,3,10,'甲楼 · 东翼 · 北段'],
    [0,2,2,2,0,5,8,'甲楼 · 东翼 · 附楼'],[0,0,2,1,0,6,7,'无地点的前景']];
  const ray=(x,z)=>new Ray(new Vector3(x,-5,z),new Vector3(0,1,0));
  for (const occluders of [rows,rows.slice().reverse()]) {
    const {pick}=buildingIndex({places,occluders});
    assert.equal(pick(ray(0,6.5)),undefined);
    assert.equal(pick(ray(0,5.5)),'annex');
    assert.equal(pick(ray(0,4)),'wing');
    assert.equal(pick(ray(0,2)),'main');
    assert.equal(pick(ray(2,4)),'main');
    assert.equal(pick(ray(2,4),10),undefined);
    assert.equal(pick(ray(0,16)),undefined);
  }
});

test('宿舍按报告中的楼栋编号归入生活与服务，楼号别名精确匹配', () => {
  const groups = atlas.places.filter(({dormNumbers}) => dormNumbers);
  const recorded = new Set(reportData.components.flatMap(({kind,name}) =>
    kind==='dorm' ? (name.match(/^(\d+(?:、\d+)*)栋/)?.[1].split('、').map(Number) ?? []) : []));
  const indexed = groups.flatMap(({dormNumbers}) => dormNumbers);
  assert.deepEqual(new Set(indexed),recorded);
  assert.equal(indexed.length,recorded.size,'侧楼、连廊和重复楼体只索引一次');
  const idsFor = (query) => searchPlaces(atlas.places,query).map(({id}) => id);
  for (const group of groups) {
    assert.equal(group.category,'life');
    assert.equal(placeLabelEligible(group,false,false),false);
    assert.equal(placeLabelEligible(group,false,true),false);
    assert.equal(placeLabelEligible(group,true,false),true);
    for (const n of group.dormNumbers) {
      for (const query of [`${n}栋`,`${String(n).padStart(2,'0')}幢`,`${n}号公寓`]) {
        assert.deepEqual(idsFor(query),[group.id],query);
      }
    }
  }
  assert.deepEqual(idsFor('南区宿舍０１栋'),['dorm-1']);
  assert.deepEqual(idsFor('第 ０１ 号学生公寓'),['dorm-1']);
  assert.deepEqual(idsFor('01号楼'),['dorm-1']);
  assert.deepEqual(idsFor('10-12栋'),['dorm-10','dorm-11','dorm-12']);
  assert.deepEqual(idsFor('11栋'),['dorm-11']);
  assert.deepEqual(idsFor('21栋'),['dorm-21']);
  assert.deepEqual(idsFor('13、14栋'),['dorm-13-14']);
  assert.deepEqual(idsFor('30栋'),['dorm-30'],'30栋应恢复为北区学生公寓 POI');
  assert.ok(idsFor('敬文园北楼').includes('dorm-30'),'敬文园北楼是 30栋 的别名');
  assert.ok(idsFor('创培空间').includes('dorm-30'),'创培空间是 30栋 的别名');
  assert.ok(idsFor('Maker Center').includes('dorm-30'),'Maker Center 门楣标识仍可检索到 30栋');
  assert.deepEqual(idsFor('珠峰苑 1幢'),['dorm-1']);
  assert.deepEqual(idsFor('北区 1栋'),[]);
  assert.deepEqual(idsFor('敬文园南楼'),['dorm-jingwen-south-a','dorm-jingwen-south-b']);
  assert.deepEqual(idsFor('敬文园南楼Ｂ'),['dorm-jingwen-south-b']);
  assert.deepEqual(idsFor('０１、０３栋'),['dorm-1','dorm-3']);
  assert.deepEqual(idsFor('１０栋、１１栋'),['dorm-10','dorm-11']);
  assert.deepEqual(idsFor('１０栋至１２栋'),['dorm-10','dorm-11','dorm-12']);
  assert.deepEqual(idsFor('南区学生宿舍０７'),['dorm-7']);
  assert.deepEqual(idsFor('七栋'),['dorm-7']);
  assert.deepEqual(idsFor('伊景苑 北楼'),['dorm-11']);
  assert.deepEqual(idsFor('１３栋、１４栋'),['dorm-13-14']);
  assert.deepEqual(idsFor('１'),['dorm-1']);
  assert.deepEqual(idsFor('珠峰苑 2栋'),[]);
  assert.deepEqual(idsFor('北区十七栋'),['dorm-17']);
  assert.deepEqual(idsFor('31栋'),[]);
});

test('宿舍楼体逐一归属，标记落在屋顶，步行面向同一楼体', () => {
  const dorms = atlas.places.filter(place=>place.dormNumbers);
  assert.equal(dorms.length,31,'恢复 30 栋后应为 31 个宿舍组团');
  const d30 = reportData.components.find(({name})=>name==='30栋 · 创培空间');
  assert.ok(d30&&d30.kind==='dorm'&&d30.floors===7,'30栋应为 7 层 dorm 组件');
  assert.ok(!reportData.components.some(({name})=>name==='Maker Center'),'旧 Maker Center 独立组件已移除');
  assert.equal(new Set(dorms.map(p=>p.name)).size,dorms.length);
  for (const f of atlas.features.filter(f=>f.kind==='dorm')) {
    assert.equal(dorms.filter(p=>p.featureNames.includes(f.name)).length,1,f.name);
  }
  for (const p of dorms) {
    const {name,match,anchor:[x,y,z],start,walkingView:{yaw}} = p;
    const roof = reportData.components.find(c=>c.name===match);
    assert.deepEqual([x,y],roof.center,name);
    assert.ok(z>roof.floors*3.15 && z<roof.floors*3.15+3,name);
    assert.ok(Math.abs(yaw-Math.atan2(x-start.x,y-start.y))<.01,name);
    assert.ok(walkingLabelVisible(nav.blocksSight,[start.x,start.y,start.z+WALK_EYE_HEIGHT],p),name);
    assert.ok(placeLabelEligible(p,false,false,110));
    assert.ok(placeLabelEligible(p,false,true,60));
    assert.equal(placeLabelEligible(p,false,false,300),false);
    assert.equal(searchPlaces(atlas.places,name)[0]?.id,p.id,name);
  }
  for (const [old,id] of Object.entries(legacyDormIds)) {
    assert.ok(!dorms.some(p=>p.id===old),old);
    if (id.startsWith('dorm-')) assert.ok(dorms.some(p=>p.id===id),old);
    else assert.ok(atlas.places.some(p=>p.id===id),old);
  }
  const candidates = dorms.slice(0,6).map((place,i)=>({place,x:80+160*i,y:140,w:112,h:30}));
  assert.equal(placeLabels(candidates,[],1000,320,10).length,3);
  assert.equal(placeLabels(candidates,[],600,320,10).length,2);
});

test('长步移动不会穿越建筑或越过主校界，南门东车道保留开口', () => {
  assert.equal(nav.surfaceAt(605,-182),null);
  assert.equal(nav.surfaceAt(622.62,-53.5),null);
  assert.equal(nav.surfaceAt(605,-62),null);
  assert.equal(nav.surfaceAt(605,-102),null);
  assert.equal(nav.surfaceAt(580,-160),null);
  assert.equal(nav.surfaceAt(630,-160),null);
  assert.equal(nav.surfaceAt(491,173),null);
  assert.equal(nav.surfaceAt(560,169),null);
  assert.ok(nav.surfaceAt(576,179)!==null, '报告厅椭圆外沿保留步行空间');
  assert.equal(nav.surfaceAt(599,122),null);
  assert.ok(nav.surfaceAt(487,122)!==null);
  const gate = atlas.places.find(({id})=>id==='gate').start;
  assert.equal(gate.x,610.5);
  const afterGate = nav.advance(gate,0,93);
  assert.equal(afterGate.x,gate.x);
  assert.ok(afterGate.y>-108.1);
  const hit = nav.advance({x:450,y:-31,z:nav.surfaceAt(450,-31)},0,62);
  assert.ok(hit.y < -23);
  assert.ok(nav.advance(gate,0,-70).y>-208);
});

function centerOfSection(triangles, axis, at) {
  const values = [];
  for (const tri of triangles) {
    for (let i=0; i<9; i+=3) {
      const j = (i+3)%9;
      const t = (at-tri[i+axis])/(tri[j+axis]-tri[i+axis]);
      if (t>=0 && t<=1) {
        values.push(tri[i+1-axis]+(tri[j+1-axis]-tri[i+1-axis])*t);
      }
    }
  }
  assert.ok(values.length>=2);
  return (Math.min(...values)+Math.max(...values))/2;
}

test('沿场景自身的桥面剖面走过三座栈桥和坡道，湖面不能通行', () => {
  assert.equal(atlas.riverCrossings.length,3);
  assert.equal(nav.surfaceAt(346,-24),null);
  const center = {x:331,y:-46,z:nav.surfaceAt(331,-46)};
  assert.ok(center.z>.99);
  const offSide = nav.advance(center,0.8,28);
  assert.ok(offSide.y<-20 || nav.surfaceAt(offSide.x,offSide.y)!==null);
  for (const {name,surface} of atlas.riverCrossings) {
    const axis = name.includes('东') ? 0 : 1;
    const isNegative = name.includes('南');
    const limit = surface.flatMap((tri) => [tri[axis],tri[axis+3],tri[axis+6]]);
    const start = isNegative?Math.max(...limit)-1.2:Math.min(...limit)+1.2;
    const end = isNegative?Math.min(...limit)+.55:Math.max(...limit)-.55;
    const path = [];
    for (let i=0;i<=96;i++) {
      const a = start+(end-start)*i/96, b = centerOfSection(surface,axis,a);
      path.push(axis===0 ? [a,b] : [b,a]);
    }
    const terrain = path.map(([x,y]) => nav.surfaceAt(x,y));
    assert.ok(terrain.every((z)=>z!==null),`${name} 的坡道形成连续走面`);
    assert.ok(terrain[0]>.85 && terrain.at(-1)<.32,name);
    let foot = center;
    for (const [x,y] of path) {
      foot = nav.advance(foot,x-foot.x,y-foot.y);
      assert.ok(Math.hypot(foot.x-x,foot.y-y)<.12,`${name} ${x},${y}`);
    }
  }
});

test('新版园林水面在导出高度，两座桥的完整折线和坡道连续可走', {
  skip: !atlas.gardenCrossings.length,
}, async () => {
  assert.deepEqual(atlas.waters.map(({height})=>height),[.11,-.52,-.30,-.30]);
  assert.ok(atlas.waters.every(({retained,center,height})=>!retained && center[2]===height));
  assert.equal(atlas.banks.length,3);
  assert.equal(atlas.gardenCrossings.length,2);
  assert.ok(atlas.gardenPaths.length>30);
  for (const [x,y] of [[471,257],[809,-168],[735,-188]]) {
    assert.ok(atlas.waters.some(({edge})=>insidePolygon(x,y,edge)));
    assert.equal(nav.groundAt(x,y),null);
    assert.equal(nav.surfaceAt(x,y),null);
  }
  const sloped = nav.surfaceAt(461,209);
  assert.ok(sloped<-.1 && sloped>-.50,'潭岸跟随模型下凹');
  assert.equal(nav.surfaceAt(802,-157),null,'桥侧保留栏杆净距');
  assert.equal(nav.surfaceAt(458.82,250.25),null,'桥亭西侧木凳');
  assert.equal(nav.surfaceAt(460.1,251.47),null,'桥亭北侧木凳');
  assert.ok(Math.abs(nav.surfaceAt(460.1,250.2)-.33)<.01);
  const sources = await read('../../src/gardens.py');
  const sets = ['POND_BRIDGE','EAST_BRIDGE'];
  const {campus} = splitExport(scene.meshes,atlas.waters);
  assert.ok(atlas.waters.every(({mesh})=>campus.every(({name})=>name!==mesh)));
  const ray = makeRayProbe(scene.meshes.filter(({name})=>/映月潭.*折桥桥面|南门东侧.*小桥桥面/.test(name)));
  for (const key of sets) {
    const defs = sources.split(key+' = (')[1].split('\n)')[0];
    const controls = [...defs.matchAll(/\(([^()]+)\)/g)]
      .map(([,point])=>point.replaceAll('PATH_Z','0.055').split(',').map(Number));
    const [x,y,z] = controls[0];
    let p = {x,y,z};
    for (const [i,a] of controls.slice(0,-1).entries()) {
      const b = controls[i+1];
      const length = Math.hypot(b[0]-a[0],b[1]-a[1]);
      const samples = Math.ceil(length/.22);
      for (let j=0;j<=samples;j++) {
        const t = j/samples;
        const [xx,yy,zz] = a.map((v,k)=>v+(b[k]-v)*t);
        // Stay just inside the mesh end caps for the ray test. Walk the exact endpoints below.
        const inset = Math.max(.012/length,Math.min(1-.012/length,t));
        const [rx,ry,rz] = a.map((v,k)=>v+(b[k]-v)*inset);
        const hit = ray(new Vector3(rx,ry,rz+.12),new Vector3(rx,ry,rz-.18));
        assert.ok(hit && Math.abs(hit.point.z-rz)<.009,`${key} ${rx},${ry} 网格高度`);
        assert.ok(Math.abs(nav.surfaceAt(xx,yy)-zz)<.02,`${key} ${xx},${yy} 行走高度`);
        p = nav.advance(p,xx-p.x,yy-p.y);
        assert.ok(Math.hypot(p.x-xx,p.y-yy)<.015,`${key} ${xx},${yy} 连续行走`);
      }
    }
  }
});

test('北区两座食堂可上台阶并抵达檐下，方柱、墙与楼内保留边界',()=>{
  for(const name of ['五食堂','六食堂']){
    const {center:[x,y],angle:a,depth} = atlas.features.find(place=>place.name===name);
    const c=Math.cos(a),s=Math.sin(a), six=name==='六食堂';
    const at=(u,fromFront)=>[x+u*c-(fromFront-depth/2)*s,y+u*s+(fromFront-depth/2)*c];
    const [x0,y0]=at(0,-2.2);
    const end=nav.advance({x:x0,y:y0,z:nav.surfaceAt(x0,y0)},-s*8,c*8);
    assert.ok(nav.surfaceAt(...at(0,.86))!==null,name);
    assert.ok(Math.abs(end.z-(six?.405:.275))<.01,name);
    assert.equal(nav.surfaceAt(...at(six?6.8973:2.6375,.68)),null,name);
    assert.equal(nav.surfaceAt(...at(0,4)),null,name);
    if(!six) {
      const [wx,wy]=at(-22,2);
      const along=nav.advance({x:wx,y:wy,z:nav.surfaceAt(wx,wy)},c*44,s*44);
      assert.ok(Math.hypot(along.x-wx,along.y-wy)>43.98);
    }
  }
});

test('六组球场按导出命名，入口可过、围网与球网不穿越', {
  skip: !atlas.courts.length,
}, () => {
  assert.deepEqual(atlas.courts.map(({cells})=>cells.length),[15]);
  for (const court of atlas.courts) {
    const place = atlas.places.find(({name})=>name===court.name);
    assert.ok(place,court.name);
    const [x,y] = court.start;
    const [left,front,,back] = court.bounds;
    const start = {x,y,z:nav.surfaceAt(x,y)};
    assert.notEqual(start.z,null);
    if (court.name.includes('篮球')) {
      assert.ok(start.y<front,'篮球入口起点应在南侧围网之外');
      assert.notEqual(nav.surfaceAt(x,front),null,'南侧真实开口 x≈39.5 应可通行');
      const inside = nav.advance(start,0,4);
      assert.ok(inside.y>front+1,'从南侧真实开口向北进场应越过南围网线');
      assert.equal(nav.surfaceAt(left+2,back),null,'北侧围网实网段不可穿越');
      assert.equal(nav.surfaceAt(left,front+10),null,'西侧非开口段围网不可穿越');
      assert.ok(Math.cos(place.walkingView.yaw)>.95,'篮球场 walkingView 应朝北看向场内');
    } else {
      assert.ok(nav.advance(start,0,-4).y<back);
      assert.equal(nav.surfaceAt(left+2,back),null);
    }
    if (court.name.includes('网球场')) {
      const [l,f,r,b] = court.cells[0];
      assert.equal(nav.surfaceAt((l+r)/2,(f+b)/2),null);
    }
  }
  // 3D 网格与导航开口一致：南开口 5 条扇形射线不穿围网，北围网贯通横杆射线命中实网。
  const northFence = scene.meshes.find(({name})=>name.includes('北区室外篮球场') && name.includes('拦球围网与开敞入口'));
  assert.ok(northFence,'缺少北区室外篮球场围网网格');
  const fenceProbe = makeRayProbe([northFence]);
  for (const sx of [38.5,39.0,39.5,40.0,40.5]) {
    assert.equal(fenceProbe(new Vector3(sx,159.9,1.65),new Vector3(sx,163.9,1.65)),null,
      `南开口 x=${sx} 处 3D 围网不应遮挡进场`);
  }
  assert.ok(fenceProbe(new Vector3(20,258,.153),new Vector3(20,264,.153)),'北侧 3D 围网底横杆应真实存在');
  assert.ok(fenceProbe(new Vector3(20,258,5.813),new Vector3(20,264,5.813)),'北侧 3D 围网顶横杆应真实存在');
  assert.equal(searchPlaces(atlas.places,'北区排球场')[0].id,'north-hall');
  assert.equal(searchPlaces(atlas.places,'风雨球场')[0].id,'covered');
});

test('南区网球场地点锚点与参数化场地中心保持一致', async () => {
  const athletics = await read('../../src/athletics.py');
  const center = athletics.match(/^SOUTH_TENNIS_CENTER = \(([-\d.]+), ([-\d.]+)\)/m);
  assert.ok(center,'缺少 SOUTH_TENNIS_CENTER');
  const place = atlas.places.find(({id})=>id==='south-tennis');
  assert.deepEqual(place.anchor.slice(0,2),center.slice(1).map(Number));
  assert.equal(nav.surfaceAt(place.start.x,place.start.y),place.start.z);
  assert.ok(Math.hypot(place.start.x-place.anchor[0],place.start.y-place.anchor[1])>12,
    '南区网球场入口应位于围网外');
});

test('三食堂白色马赛克北立面、南区网球场红绿面层与腾飞广场立体金带进入导出场景', () => {
  const shell=scene.meshes.find(({name})=>name==='三食堂 · 北侧浅灰马赛克外壳与尖山墙门厅');
  assert.ok(shell,'缺少三食堂北立面马赛克外壳');
  const shellBounds=meshBounds(shell);
  assert.ok((shellBounds.y0+shellBounds.y1)/2>-142,'三食堂白色立面必须位于临路北侧');
  assert.ok(shellBounds.z1-shellBounds.z0>5,'三食堂白色立面应覆盖两层高度');

  const tennis=scene.meshes.find(({name})=>name==='南区网球场 · 球场基层与分色面层');
  assert.ok(tennis,'缺少南区网球场面层');
  const colors=Buffer.from(tennis.c,'base64');
  const rgb=new Set();
  for(let i=0;i<colors.length;i+=3)rgb.add(`${colors[i]},${colors[i+1]},${colors[i+2]}`);
  assert.ok(rgb.has('88,108,66'),'南区网球场外围应为绿色 #586C42');
  assert.ok(rgb.has('178,71,53'),'南区网球场内场应为红色 #B24735');

  const ribbons=scene.meshes.find(({name})=>name==='腾飞广场 · 多层螺旋金带与叠压收边');
  assert.ok(ribbons,'缺少腾飞广场多层金带');
  const ribbonBounds=meshBounds(ribbons);
  assert.ok(ribbonBounds.z1-ribbonBounds.z0>3,'多层金带应具有上下叠压高度');

  assert.equal(scene.meshes.some(({name})=>name.includes('翼钢管斜撑与托板')),false,
    '南大门应使用金饰承重柱，不再保留外露V形斜撑');
  for (const wing of ['西翼','东翼']) {
    assert.ok(scene.meshes.some(({name})=>name===`南大门 · ${wing}弧梁承托柱帽`),
      `南大门${wing}承重柱应直接托住弧梁`);
  }

  const gym=scene.meshes.find(({name})=>name==='体育馆 · 南区体育馆 · 北侧石材分格、窗格与馆名');
  assert.ok(gym,'南区体育馆北立面应有石材分格与馆名');
  const gymColors=new Set(Buffer.from(gym.c,'base64').reduce((rows,_,i,a)=>i%3?rows:(rows.push(`${a[i]},${a[i+1]},${a[i+2]}`),rows),[]));
  assert.ok(gymColors.has('168,63,53'),'体育馆北立面应有红色馆名字牌');

  const canopy=scene.meshes.find(({name})=>name==='南区田径场 · 南区六跨张拉膜屋面');
  const canopyColors=new Set(Buffer.from(canopy.c,'base64').reduce((rows,_,i,a)=>i%3?rows:(rows.push(`${a[i]},${a[i+1]},${a[i+2]}`),rows),[]));
  assert.ok(canopyColors.has('59,64,67'),'南区张拉膜屋面应有深灰 #3B4043 吊顶，远看不再与天空融在一起');

  const openStand=scene.meshes.find(({name})=>name==='南区田径场 · 南区东侧露天看台');
  const openColors=new Set(Buffer.from(openStand.c,'base64').reduce((rows,_,i,a)=>i%3?rows:(rows.push(`${a[i]},${a[i+1]},${a[i+2]}`),rows),[]));
  assert.ok(openColors.has('178,86,59') && openColors.has('163,75,51'),'南区东侧看台座椅应为红赭色而不是灰绿色');

  const turf=scene.meshes.find(({name})=>name==='南区田径场 · 足球场条纹草坪');
  const turfColors=new Set(Buffer.from(turf.c,'base64').reduce((rows,_,i,a)=>i%3?rows:(rows.push(`${a[i]},${a[i+1]},${a[i+2]}`),rows),[]));
  assert.ok(turfColors.has('63,95,68'),'南区草坪应采用压低饱和度的灰绿基底');
  assert.equal(turfColors.has('80,133,70'),false,'南区草坪不应回退到高饱和亮绿');

  const railPlanter=scene.meshes.find(({name})=>name==='梦云湖 · 南栈桥红色仿木栏杆');
  const railColors=new Set(Buffer.from(railPlanter.c,'base64').reduce((rows,_,i,a)=>i%3?rows:(rows.push(`${a[i]},${a[i+1]},${a[i+2]}`),rows),[]));
  assert.ok(railColors.has('184,123,94') && railColors.has('217,178,74'),
    '梦云湖栈桥栏杆应带有暖陶色花箱与黄粉花簇');
});

test('风雨球场从东北侧平层入口进入场内，柱脚和篮球架均挡路',()=>{
  const wc=reportData.components.find(({name})=>name==='风雨球场');
  const [cx,cy]=wc.center, t=wc.orientation, c=Math.cos(t),s=Math.sin(t);
  const at=(u,v)=>[cx+c*u-s*v,cy+s*u+c*v];
  for (const q of [[-5,18.5],[-21.9,15.22],[21.9,-15.22],[-14.6,15.3]]) {
    assert.equal(nav.surfaceAt(...at(...q)),null);
  }
  const toe=at(0,27.35);
  const entry={x:toe[0],y:toe[1],z:nav.surfaceAt(...toe)};
  assert.notEqual(entry.z,null,'东北入口外应可站立');
  const top=nav.advance(entry,s*27.35,-c*27.35);
  assert.ok(Math.hypot(top.x-cx,top.y-cy)<1,'沿入口轴应走到场地中心');
  assert.ok(Math.abs(top.z-.30)<.03);
  assert.ok(nav.surfaceAt(...at(0,16))>.1);
  assert.equal(nav.blocksSight([toe[0],toe[1],2],[cx,cy,4]),false);
  assert.equal(nav.blocksSight([toe[0],toe[1],2],[cx,cy,23]),true);
});

test('风雨球场保留四片灰蓝红场地、奶油外屋面、深棕底面与六道采光带',()=>{
  const surface=scene.meshes.find(({name})=>name.includes('风雨球场 · 风雨球场篮球运动面灰蓝底红边'));
  const fence=scene.meshes.find(({name})=>name.includes('风雨球场拦球围栏与开敞入口'));
  const colors=surface ? Buffer.from(surface.c,'base64') : Buffer.alloc(0);
  let blueTriangles=0;
  for(let i=0;i+2<colors.length;i+=3) {
    if(colors[i]===0x53 && colors[i+1]===0x65 && colors[i+2]===0x75) blueTriangles++;
  }
  assert.ok(surface && blueTriangles===8,'四片场地应横向导出四块灰蓝色场地面');
  const surfaceRgb=new Set();
  for(let i=0;i+2<colors.length;i+=3)surfaceRgb.add(`${colors[i]},${colors[i+1]},${colors[i+2]}`);
  assert.ok(surfaceRgb.has('174,90,74'),'场地外圈和边带应为砖红色 #AE5A4A');
  assert.ok(fence && fence.p.length>0,'风雨球场应有围栏网格');
  const roofColors=(entry)=>new Set(Buffer.from(entry.c,'base64').reduce((rows,_,i,a)=>i%3?rows:(rows.push(`${a[i]},${a[i+1]},${a[i+2]}`),rows),[]));
  const outer=scene.meshes.find(({name})=>name==='风雨球场 · 奶油金属外屋面');
  assert.ok(outer && roofColors(outer).has('222,202,176'),
    '从航拍可见的外屋面应为奶油金属色');
  assert.equal(roofColors(outer).has('108,137,168'),false,
    '不能再把外屋面染成旧蓝灰金属色');
  const soffit=scene.meshes.find(({name})=>name==='风雨球场 · 深棕金属格栅底面');
  assert.ok(soffit && roofColors(soffit).has('94,75,66'),
    '棚内可见的底面应为深棕金属格栅');
  const strips=scene.meshes.find(({name})=>name==='风雨球场 · 六道横向采光带与窗框');
  assert.ok(strips && roofColors(strips).has('174,186,178') && roofColors(strips).has('229,235,228'),
    '六道横向采光带应有外玻璃与浅色内衬');
  const markings=scene.meshes.find(({name})=>name==='风雨球场 · 风雨球场浅色划线、红色禁区与深蓝篮架');
  assert.ok(markings && roofColors(markings).has('174,90,74') && roofColors(markings).has('250,245,233'),
    '禁区应为砖红色，标线应为浅色');
  assert.ok(atlas.paths.some(([a,b])=>
    ((Math.hypot(a[0]-289.4,a[1]-352.5)<.01 && Math.hypot(b[0]-324,b[1]-350)<.01)
      || (Math.hypot(b[0]-289.4,b[1]-352.5)<.01 && Math.hypot(a[0]-324,a[1]-350)<.01))));
  assert.ok(atlas.paths.some(([a,b])=>Math.hypot(a[0]-289.4,a[1]-352.5)<.01
    && Math.hypot(b[0]-295,b[1]-371.37)<.01));
  const toe=[84.13808848216615,499.61017268592656];
  assert.ok(atlas.paths.some(([a,b])=>Math.hypot(a[0]-toe[0],a[1]-toe[1])<.01
    || Math.hypot(b[0]-toe[0],b[1]-toe[1])<.01),'应有路径接到风雨球场东北入口 ENTRY_TOE');
  assert.ok(atlas.paths.some(([a,b])=>a[0]>=103&&a[0]<=110&&b[0]>=103&&b[0]<=110
    && Math.max(a[1],b[1])>340),'真实南北主路 x≈104-109 应北延至 y≈345');
  assert.ok(atlas.paths.some(([a,b])=>Math.abs(a[1]-197.5)<.5&&Math.abs(b[1]-197.5)<.5
    && Math.abs(Math.max(a[0],b[0])-250)<1&&Math.min(a[0],b[0])<106),'东西主路 y≈197.5 应接南北次路 x≈250');
  assert.ok(atlas.paths.some(([a,b])=>Math.abs(a[1]-345)<.5&&Math.abs(b[1]-345)<.5
    && Math.min(a[0],b[0])<90.5&&Math.max(a[0],b[0])>103),'y≈345 西段接驳路应接南北主干 x≈103.5');
  const windcourtFeature=atlas.features.find(({name})=>name==='风雨球场');
  const windcourtMap=drawFeature(windcourtFeature);
  assert.match(windcourtMap,/data-court-count="4"/);
  assert.match(windcourtMap,/data-strip-count="6"/);
  assert.equal((windcourtMap.match(/class="windcourt-cell"/g)??[]).length,4);
  assert.equal((windcourtMap.match(/class="windcourt-strip"/g)??[]).length,6);
  assert.equal((windcourtMap.match(/class="windcourt-skylight"/g)??[]).length,0);
});

test('北区看台移除无实景依据的背景高楼与红砖塔楼并保留雨棚看台',()=>{
  const names=scene.meshes.map(({name})=>name);
  assert.equal(names.some(name=>name.includes('北区看台背景楼与红砖塔楼')),false,
    '裁决 D2 已确认北区看台背景高楼组与校徽圆盘无实景依据，不得再导出');
  assert.ok(names.includes('北区田径场 · 北区中央平钢棚与出挑梁'),'北区看台雨棚应保留');
  assert.ok(names.includes('北区田径场 · 北区蓝橙蓝分区座席与白栏杆'),'北区看台座席应保留');
});

test('北区排球·羽毛球场馆改为露天蓝色球场群，无屋顶天窗封闭墙',()=>{
  const names=reportData.components.map(({name})=>name);
  assert.equal(names.some(name=>name.startsWith('北区网球场')),false,'不能再保留虚构的北区网球场分组');
  assert.equal(scene.meshes.some(({name})=>/^北区(?:网球场|小足球场)/.test(name)),false,
    '旧露天网球与小足球网格不应继续导出');
  const hall=reportData.components.find(({name})=>name==='北区排球·羽毛球场馆');
  assert.ok(hall && hall.kind==='landmark','report.json 应包含北区排球·羽毛球场馆地标');
  assert.deepEqual(hall.center,[35.5,307.5]);
  assert.ok(Math.abs(hall.width-106)<.01 && Math.abs(hall.depth-83)<.01);
  assert.deepEqual(hall.skylights??[],[],'露天球场群不应再有天窗元数据');
  const hallMeshes=scene.meshes.filter(({name})=>name.startsWith('北区排球·羽毛球场馆 · '));
  for (const part of ['露天球场地面划线与球网','周边围网与灯杆']) {
    assert.ok(hallMeshes.some(({name})=>name===`北区排球·羽毛球场馆 · ${part}`),part);
  }
  assert.equal(hallMeshes.some(({name})=>/屋面|天窗|檐口|白色钢柱|蓝灰金属|高墙/.test(name)),false,
    '露天化后不得残留 L 形屋面、19 天窗或封闭钢柱高墙网格');
  const colorsOf=(entry)=>new Set(Buffer.from(entry.c,'base64').reduce((rows,_,i,a)=>i%3?rows:
    (rows.push(`${a[i]},${a[i+1]},${a[i+2]}`),rows),[]));
  const floor=hallMeshes.find(({name})=>name.endsWith('露天球场地面划线与球网'));
  const fc=colorsOf(floor);
  for (const rgb of ['143,181,210','70,136,192','84,148,200','63,180,160','237,244,248']) {
    assert.ok(fc.has(rgb),`露天球场地面应包含颜色 ${rgb}`);
  }
  const maxZ=Math.max(...hallMeshes.map((m)=>meshBounds(m).z1));
  assert.ok(maxZ<8.5,`露天球场群最高构件不应达到旧屋顶 9.1m（实测最高 ${maxZ.toFixed(2)}m）`);

  const place=atlas.places.find(({id})=>id==='north-hall');
  assert.ok(place,'缺少北区排球·羽毛球场馆点位');
  assert.equal(place.name,'北区排球·羽毛球场馆');
  assert.equal(searchPlaces(atlas.places,'北区排球场')[0]?.id,'north-hall');
  assert.equal(searchPlaces(atlas.places,'羽毛球馆')[0]?.id,'north-hall');
  assert.equal(searchPlaces(atlas.places,'北区小足球场').length,0);
  assert.equal(atlas.places.some(({id})=>['football','tennis','tennis-north'].includes(id)),false,
    '旧露天网球与小足球点位应移除');
  assert.equal(insidePolygon(place.start.x,place.start.y,atlas.boundary),true);
  assert.notEqual(nav.surfaceAt(place.start.x,place.start.y),null,'场馆入口应站在可步行面层上');
  assert.equal(nav.surfaceAt(place.anchor[0],place.anchor[1]),null,'场馆中心不应可步行穿越');

  const hallMap=drawFeature(atlas.features.find(({name})=>name==='北区排球·羽毛球场馆'));
  assert.match(hallMap,/class="northhall-map" data-skylights="0"/);
  assert.equal((hallMap.match(/class="northhall-skylight"/g)??[]).length,0,'地图不应再绘制矩形采光天窗');
  assert.match(hallMap,/#3fb4a0/);
});

test('无虚构西北门与保安亭，十五片室外篮球场与民大路平层衔接符合现实',async()=>{
  const names=new Set(reportData.components.map(({name})=>name));
  for(const old of ['北区室外篮球场 · 西','北区室外篮球场 · 南','北区室外篮球场 · 中']){
    assert.equal(names.has(old),false,`不能再保留虚构或重复拆分的场地：${old}`);
  }
  const basketball=reportData.components.find(({name})=>name==='北区室外篮球场');
  assert.ok(basketball && basketball.courts===15,'北区室外篮球场应为五列三排共十五片');
  assert.deepEqual(basketball.center,[39.5,212.5]);
  const court=atlas.courts.find(({name})=>name==='北区室外篮球场');
  assert.equal(court?.cells.length,15);
  const entryColors=new Set(Buffer.from(
    scene.meshes.find(({name})=>name==='北区室外篮球场 · 球场基层与分色面层').c,'base64')
    .reduce((rows,_,i,a)=>i%3?rows:(rows.push(`${a[i]},${a[i+1]},${a[i+2]}`),rows),[]));
  assert.ok(entryColors.has('196,54,42') && entryColors.has('46,135,91'),
    '室外篮球场应为 #C4362A 红边与 #2E875B 绿芯');

  // 用户裁决无西北门保安亭：模型、report 与检索均不得再出现虚构西北门。
  assert.ok(reportData.components.every(({name})=>!name.includes('西北门')),
    'report 不应再有西北门组件');
  assert.ok(scene.meshes.every(({name})=>!name.includes('西北门')),
    '场景不应再导出西北门网格或保安亭/跨路栏杆');
  assert.ok(atlas.places.every(({id,name})=>id!=='northwest-gate' && !name.includes('西北门')),
    'POI 不应再有 northwest-gate/西北门点位');
  assert.equal(searchPlaces(atlas.places,'西北门').length,0);
  assert.ok(searchPlaces(atlas.places,'保安亭').every(({id,name})=>id!=='northwest-gate'&&!name.includes('西北门')));
  for (const query of ['西南门','西门']) {
    assert.ok(searchPlaces(atlas.places,query).every(({id,anchor})=>
      id!=='northwest-gate' && Math.hypot(anchor[0]+72,anchor[1]-145.5)>20),
      `${query} 检索不得重定向到已删除的假西北门坐标`);
  }
  assert.ok(reportData.components.every(({name})=>!name.includes('幼儿园')),
    '现实地块为裸土待建空地，report 不应再有幼儿园组件');
  assert.ok(scene.meshes.every(({name})=>!name.includes('幼儿园')),
    '场景不应再导出幼儿园网格');
  assert.equal(searchPlaces(atlas.places,'幼儿园').length,0);
  assert.ok(scene.meshes.some(({name})=>name.includes('西北在建工地')&&name.includes('塔式起重机')),
    '原幼儿园地块应呈现在建工地塔吊而非裸土棋盘格或幼儿园');

  assert.equal(searchPlaces(atlas.places,'北区室外篮球场 · 西').length,0);
  const road=scene.meshes.find(({name})=>name==='地形 · 民大路 · 下穿通道');
  const corridor=await read('../../src/corridor.py');
  const rampStart=Number(corridor.match(/^WEST_RAMP_START = ([-\d.]+)/m)?.[1]);
  assert.ok(Number.isFinite(rampStart) && Math.abs(rampStart-95.65)<.01,
    '西侧下坡起点应对齐隧道西口 x=95.65，原假西北门以西保持地面平层');
  const roadBounds=meshBounds(road);
  assert.ok(Math.abs(roadBounds.x0-rampStart)<.05 && roadBounds.x1>=650,
    '民大路坡道网格应从 WEST_RAMP_START 起算');
  const groundRoad=scene.meshes.find(({name})=>name==='校园 · 民大路地面平层主路');
  assert.ok(groundRoad,'缺少民大路西段地面平层沥青网格');
  const groundBounds=meshBounds(groundRoad);
  assert.ok(groundBounds.x0<-190 && groundBounds.x1>=rampStart-.05 && Math.abs(groundBounds.z1-.04)<.01,
    '民大路地面平层沥青应覆盖原假西北门位置并衔接下坡起点');
  const groundProbe=makeRayProbe(scene.meshes.filter(({name})=>!name.startsWith('远景')));
  const downHit=groundProbe(new Vector3(-72,122,20),new Vector3(-72,122,-10));
  assert.ok(downHit && Math.abs(downHit.point.z-.04)<.02,'原假西北门处民大路应为 z≈0.04 的地面平层');
  assert.ok(Math.abs(corridor.match(/^SURFACE_Z = ([-\d.]+)/m)?.[1]-0.04)<1e-9,
    '民大路西侧地面平层标高应为 SURFACE_Z=0.04');
});

test('校外估景保留渲染分组，排除校内地图和碰撞；兼容无远景的数据', () => {
  const {campus,city} = splitExport(scene.meshes,atlas.waters);
  assert.ok(campus.length>500);
  assert.ok(city.every(({name})=>name.startsWith('远景')));
  assert.ok(campus.every(({name})=>!name.startsWith('远景') && name!==atlas.waters[0].mesh));
  const noCity = {...scene,meshes:scene.meshes.filter(({name})=>!name.startsWith('远景'))};
  const older = prepareAtlas(noCity,JSON.parse(report),plan,{});
  assert.deepEqual(older.boundary,atlas.boundary);
  assert.deepEqual(older.solids,atlas.solids);
  assert.deepEqual(older.trees,atlas.trees);
  assert.deepEqual(older.places,atlas.places);
});

test('标签限制数量并避让工具，飞行插值走最短转角，首屏能看到主要景点与地平线', () => {
  const ui = [{x:31,y:18,w:132,h:38}];
  const items = Array.from({length:20},(_,i)=>({x:30+19*i,y:70+i*6,w:72,h:31}));
  const placements = placeLabels(items,ui,500,280,9);
  assert.ok(placements.length>3 && placements.length<=9);
  const boxes = placements.map(({box})=>box);
  for (const [i,a] of boxes.entries()) {
    for (const b of [...ui,...boxes.slice(i+1)]) {
      assert.ok(a.x+a.w<=b.x||b.x+b.w<=a.x||a.y+a.h<=b.y||b.y+b.h<=a.y);
    }
  }
  const pivot = new Vector3();
  const a = orbitPose(pivot,new Vector3(1,-10,9),48);
  const b = orbitPose(new Vector3(22,18,0),new Vector3(21,7,12),53);
  const mid = interpolateOrbit(a,b,.5);
  assert.ok(Math.abs(mid.yaw-Math.PI)<.1);
  assert.ok(interpolateOrbit(a,b,1).target.distanceTo(b.target)<.00001);
  for (const aspect of [16/9,4/3,9/19]) {
    const {target,yaw,pitch,distance,fov} = overviewPose(aspect);
    assert.ok(pitch<fov*Math.PI/360,'首屏视野包含水平线');
    const view = new PerspectiveCamera(fov,aspect,1,19000);
    view.up.set(0,0,1);
    view.position.copy(target).addScaledVector(
      new Vector3(Math.sin(yaw)*Math.cos(pitch),Math.cos(yaw)*Math.cos(pitch),Math.sin(pitch)),distance);
    view.lookAt(target);
    view.updateMatrixWorld();
    for (const id of ['gate','lake','south-lib','north-track']) {
      const {anchor} = atlas.places.find((place)=>place.id===id);
      const point = new Vector3(...anchor).project(view);
      assert.ok(Math.abs(point.x)<1 && Math.abs(point.y)<1 && Math.abs(point.z)<1,`${aspect} ${id}`);
    }
  }
});

test('真实观察使用低位平视姿态，距离和离地高度有明确边界，切换后可复位', () => {
  const places = ['gate','plaza','lake','zhiyuan','south-lib','north-lib','ginkgo']
    .map((id) => atlas.places.find((place) => place.id===id));
  for (const place of places) {
    const pose = observationPose(place,16/9);
    const direction = new Vector3(Math.sin(pose.yaw)*Math.cos(pose.pitch),
      Math.cos(pose.yaw)*Math.cos(pose.pitch),Math.sin(pose.pitch));
    const eye = pose.target.clone().addScaledVector(direction,pose.distance);
    assert.ok(pose.distance>=REAL_OBSERVATION_MIN_DISTANCE-.001,place.id);
    assert.ok(pose.distance<=REAL_OBSERVATION_MAX_DISTANCE+.001,place.id);
    assert.ok(Math.abs(eye.z-place.start.z-REAL_OBSERVATION_EYE_HEIGHT)<.001,place.id);
    assert.ok(pose.pitch>=0 && pose.pitch<.2,`${place.id} 低位平视`);
  }
  assert.equal(labelLimit('orbit',1280,900),6);
  assert.equal(labelLimit('orbit',375,900),3);
  assert.equal(labelLimit('walk',1280,240),6);

  const driver = Object.assign(Object.create(AtlasCamera.prototype),{
    aspect:16/9, mode:'orbit', room:null, home:true, observing:false, motion:null,
    fly(pose) { this.lastPose=pose; },
  });
  driver.observe(places[0],false);
  assert.equal(driver.observing,true);
  assert.equal(driver.observationPlace,places[0]);
  assert.ok(driver.lastPose.distance>=REAL_OBSERVATION_MIN_DISTANCE);
  driver.resetObservation(false);
  assert.equal(driver.observing,false);
  assert.equal(driver.observationPlace,null);
  assert.equal(driver.home,true);
});

test('QA 机位接口按角度接收 yaw/pitch 并转换为视向', () => {
  const driver = Object.assign(Object.create(AtlasCamera.prototype), {
    aspect:1.6, mode:'orbit', room:null, qaActive:false,
    controls:{enabled:true, target:new Vector3(), minPolarAngle:.018, maxPolarAngle:1.51},
    air:new PerspectiveCamera(48,1.6,.2,19000),
    clearKeys(){}, invalidate(){}, apply(pose){ this.lastPose=pose; },
  });
  assert.equal(driver.setQaPose({x:10,y:20,z:1.65,yaw:90,pitch:0,hfov:100,look:80}),true);
  assert.ok(driver.lastPose.target.x>10 && Math.abs(driver.lastPose.target.y-20)<1e-9,'yaw 90° 面向 +X');
  driver.setQaPose({x:10,y:20,z:1.65,yaw:0,pitch:0,hfov:100,look:80});
  assert.ok(Math.abs(driver.lastPose.target.x-10)<1e-9 && driver.lastPose.target.y>20,'yaw 0° 面向 +Y');
  driver.setQaPose({x:10,y:20,z:1.65,yaw:180,pitch:0,hfov:100,look:80});
  assert.ok(driver.lastPose.target.y<20,'yaw 180° 面向 -Y');
});

test('真实 AtlasCamera 的 setQaPose 保持街景眼高与仰俯角，退出 QA 恢复正常轨道极角', (t) => {
  const fakeDoc = { addEventListener(){}, removeEventListener(){} };
  const fakeCanvas = {
    style:{}, clientWidth:1440, clientHeight:900,
    addEventListener(){}, removeEventListener(){},
    setPointerCapture(){}, releasePointerCapture(){}, hasPointerCapture(){ return false; },
    focus(){}, ownerDocument:fakeDoc,
    getBoundingClientRect(){ return {left:0,top:0,width:1440,height:900}; },
    getRootNode(){ return fakeDoc; },
  };
  const boundary = [[-500,-500],[1100,-500],[1100,1100],[-500,1100]];
  const camera = new AtlasCamera(fakeCanvas,{blocksSight:()=>false},[],()=>{},()=>{},{matches:true},boundary);
  t.after(() => camera.controls.dispose());
  assert.equal(camera.controls.minPolarAngle,.018);
  assert.equal(camera.controls.maxPolarAngle,1.51);

  for (const pitch of [0,8,-12]) {
    assert.equal(camera.setQaPose({x:677,y:140,z:1.65,yaw:12,pitch,hfov:100,look:80}),true);
    assert.equal(camera.qaActive,true);
    assert.ok(camera.controls.maxPolarAngle>Math.PI-.001,'QA 期间放宽极角上限');
    const expectedEye = new Vector3(677,140,1.65);
    assert.ok(camera.air.position.distanceTo(expectedEye)<1e-6,`pitch=${pitch} 眼高不被钳制`);
    camera.controls.update();
    camera.update(performance.now(),0);
    assert.ok(camera.air.position.distanceTo(expectedEye)<1e-6,`pitch=${pitch} 后续 controls.update 不抬升相机`);
    const yawRad = 12*Math.PI/180, pitchRad = pitch*Math.PI/180;
    const expectedDir = new Vector3(Math.sin(yawRad)*Math.cos(pitchRad),Math.cos(yawRad)*Math.cos(pitchRad),Math.sin(pitchRad));
    assert.ok(camera.air.getWorldDirection(new Vector3()).dot(expectedDir)>.999999,`pitch=${pitch} 视向不被改向`);
  }

  camera.setQaPose({x:486,y:151,z:1.65,yaw:0,pitch:0,hfov:100,look:80});
  camera.fly({target:new Vector3(491,173,8),yaw:0,pitch:.3,distance:60,fov:50},false);
  assert.equal(camera.qaActive,false);
  assert.equal(camera.controls.enabled,true);
  assert.equal(camera.controls.minPolarAngle,.018);
  assert.equal(camera.controls.maxPolarAngle,1.51);

  camera.setQaPose({x:486,y:151,z:1.65,yaw:0,pitch:0,hfov:100,look:80});
  camera.enterWalk({id:'north-admin',start:{x:486,y:151,z:.055},anchor:[491,173,33]});
  assert.equal(camera.qaActive,false);
  assert.equal(camera.mode,'walk');
  assert.equal(camera.controls.minPolarAngle,.018);
  assert.equal(camera.controls.maxPolarAngle,1.51);
  assert.ok(Math.abs(camera.foot.position.z-(.055+WALK_EYE_HEIGHT))<1e-6);

  camera.leaveWalk();
  camera.setQaPose({x:677,y:140,z:1.65,yaw:90,pitch:0,hfov:100,look:80});
  camera.interact();
  assert.equal(camera.qaActive,false);
  assert.equal(camera.controls.minPolarAngle,.018);
  assert.equal(camera.controls.maxPolarAngle,1.51);
});

test('北区行政楼南入口浅色实体平顶雨棚、细钢柱、金字与南广场铺装符合现实', () => {
  const byName = (name) => scene.meshes.find((entry) => entry.name===name);
  const rgbText = (hex) => [1,3,5].map((i)=>parseInt(hex.slice(i,i+2),16)).join(',');
  const colorSet = (entry) => {
    const bytes = Buffer.from(entry.c,'base64');
    const out = new Set();
    for (let i=0;i<bytes.length;i+=3) out.add(`${bytes[i]},${bytes[i+1]},${bytes[i+2]}`);
    return out;
  };
  const onlyColor = (entry, hex) => {
    const p = Buffer.from(entry.p,'base64'), c = Buffer.from(entry.c,'base64');
    const rgb = rgbText(hex).split(',').map(Number);
    const verts = [], cols = [];
    for (let i=0, j=0;i<p.length;i+=36, j+=3) {
      if (c[j]===rgb[0] && c[j+1]===rgb[1] && c[j+2]===rgb[2]) {
        verts.push(p.subarray(i,i+36));
        cols.push(c.subarray(j,j+3));
      }
    }
    return {...entry,p:Buffer.concat(verts).toString('base64'),c:Buffer.concat(cols).toString('base64')};
  };

  const glass = byName('北区行政楼 · 南入口 · 玻璃门斗与雨棚玻璃');
  assert.ok(glass,'缺少南入口玻璃门斗与雨棚玻璃网格');
  assert.ok(colorSet(glass).has(rgbText('#334952')));
  const solidRoof = byName('北区行政楼 · 南入口 · 浅色实体平顶雨棚');
  assert.ok(solidRoof,'缺少浅色实体平顶雨棚网格');
  assert.ok(colorSet(solidRoof).has(rgbText('#D8D4CA')) && !colorSet(solidRoof).has(rgbText('#B7C5C8')));
  const slab = meshBounds(onlyColor(solidRoof,'#D8D4CA'));
  assert.ok(Math.abs(slab.x0-479.4)<.03 && Math.abs(slab.x1-492.6)<.03,`实体雨棚宽 13.2m 居中 x=486：${slab.x0}..${slab.x1}`);
  assert.ok(Math.abs(slab.y0-158.92)<.03 && Math.abs(slab.y1-162.52)<.03,
    `雨棚克制出挑 3.6m（世界 y 158.92..162.52）：${slab.y0}..${slab.y1}`);
  assert.ok(Math.abs(slab.z0-4.50)<.02 && Math.abs(slab.z1-4.86)<.02,'雨棚实体顶面标高 4.86m');

  const steel = byName('北区行政楼 · 南入口 · 白钢框拉杆与银灰钢柱');
  assert.ok(steel,'缺少南入口白钢框与银灰钢柱网格');
  assert.ok(colorSet(steel).has(rgbText('#D9DCD9')) && colorSet(steel).has(rgbText('#BFC6C8')));
  const colMesh = onlyColor(steel,'#BFC6C8');
  const colBounds = meshBounds(colMesh);
  assert.ok(Math.abs(colBounds.z0)<.02 && Math.abs(colBounds.z1-4.50)<.02,'R0.18 细钢柱自地面到 4.50m 雨棚底');
  const colProbe = makeRayProbe([colMesh]);
  const fullProbe = makeRayProbe(scene.meshes.filter(({name})=>!name.startsWith('远景')));
  for (const cx of [481.1,490.9]) {
    const from = new Vector3(cx,157.8,1.5), to = new Vector3(cx,160.8,1.5);
    const colHit = colProbe(from,to);
    assert.ok(colHit && Math.abs(colHit.point.y-159.29)<.03,
      `钢柱 (${cx},159.47) R=0.18 南表面应在 y≈159.29：${colHit?.point.y}`);
    const seen = fullProbe(from,to);
    assert.ok(seen?.name===steel.name && Math.abs(seen.point.y-159.29)<.03,
      `从南广场望见钢柱 (${cx}) 且无遮挡：${seen?.name} ${seen?.point.y}`);
  }

  const sign = byName('北区行政楼 · 南入口 · 棚上金字题字');
  assert.ok(sign,'缺少南入口棚上金字题字网格');
  assert.ok(colorSet(sign).has(rgbText('#C9A24E')) && colorSet(sign).has(rgbText('#3B454B')));
  const goldOnly = onlyColor(sign,'#C9A24E');
  const gb = meshBounds(goldOnly);
  assert.ok(Math.abs((gb.x0+gb.x1)/2-486)<.05,'金字水平居中于南入口 x=486');
  assert.ok(gb.y0>159.15 && gb.y1<159.20,'金字位于字板南侧前方且不镜像（angle=0 左到右沿 +X）');
  assert.ok(gb.z0>4.86 && gb.z1>5.8,`金字整体高于 4.86m 实体棚顶：z ${gb.z0}..${gb.z1}`);

  // Exact 720 anchor eye (486,151,1.65) looking north: gold strokes must not be hidden by the fascia.
  const goldProbe = makeRayProbe([goldOnly]);
  const eye = new Vector3(486,151,1.65);
  let visibleGold = 0;
  for (let ix=0;ix<31;ix++) {
    const x = gb.x0+(gb.x1-gb.x0)*ix/30;
    for (let iz=0;iz<15;iz++) {
      const z = Math.max(5.28,gb.z0)+(gb.z1-Math.max(5.28,gb.z0))*iz/14;
      const to = new Vector3(x,gb.y1+.04,z);
      if (!goldProbe(eye,to)) continue;
      if (fullProbe(eye,to)?.name===sign.name) visibleGold++;
    }
  }
  assert.ok(visibleGold>=40,`从 720 南向机位可见金字笔画面元应充足，实测命中 ${visibleGold}/465`);

  const granite = byName('民大路细化 · 行政楼南广场 · 花岗岩铺装');
  assert.ok(granite && colorSet(granite).has(rgbText('#C8C5BC')),'南广场连续花岗岩铺装');
  const bands = byName('民大路细化 · 行政楼南广场 · 草带与红褐窄带');
  assert.ok(bands && colorSet(bands).has(rgbText('#A87566')),'南广场红褐窄带');
  for (const entry of scene.meshes) {
    if (!entry.name.startsWith('苗圃_')) continue;
    for (const t of entry.t) {
      assert.ok(!(t[0]>466 && t[0]<518 && t[1]>135 && t[1]<155),`南广场内不得有苗圃树灌实例：${entry.name} @ ${t[0]},${t[1]}`);
    }
  }
});

test('Wave5 行政楼深色玻璃塔连廊、超市海报幕墙与完整Minda、博才砖石广场、春晖低对比、球场高杆灯', () => {
  const byName = (name) => scene.meshes.find((entry) => entry.name===name);
  const rgbNums = (hex) => [1,3,5].map((i)=>parseInt(hex.slice(i,i+2),16));
  const colorVerts = (entry, hex) => {
    const p = Buffer.from(entry.p,'base64'), c = Buffer.from(entry.c,'base64');
    const [cr,cg,cb] = rgbNums(hex), out = [];
    const [tx,ty,tz,angle,sx,sy,sz] = entry.t[0];
    const ca = Math.cos(angle), sa = Math.sin(angle);
    for (let i=0,j=0;i<p.length;i+=36,j+=3) {
      if (c[j]===cr && c[j+1]===cg && c[j+2]===cb) {
        for (const off of [0,12,24]) {
          const x = p.readFloatLE(i+off)*sx, y = p.readFloatLE(i+off+4)*sy, z = p.readFloatLE(i+off+8)*sz;
          out.push([tx+x*ca-y*sa, ty+x*sa+y*ca, tz+z]);
        }
      }
    }
    return out;
  };

  const tower = byName('北区行政楼 · 西侧深色玻璃竖塔与玻璃连廊');
  assert.ok(tower,'缺少行政楼西侧深色玻璃竖塔与玻璃连廊');
  const tb = meshBounds(tower);
  assert.ok(tb.x0<=475.6 && tb.x1>=481.6 && tb.z1>34,`玻璃塔覆盖西侧竖向体量并达屋面高度：${JSON.stringify(tb)}`);
  assert.ok(colorVerts(tower,'#1F2D37').length>20 && colorVerts(tower,'#506E79').length>10,'含深色玻璃塔面与玻璃连廊面');

  const upper = byName('后勤服务大厅 · 民大超市 · 后勤服务大厅 · 上层玻璃幕墙与彩色海报贴画');
  assert.ok(upper,'缺少超市上层玻璃幕墙与彩色海报贴画');
  assert.ok(colorVerts(upper,'#6E96A1').length>=24,'上层为玻璃幕墙而非深绿纯色带');
  const posterColors = ['#4D93B8','#6BAE63','#E39A3E','#D86350','#5B9DC4'].filter((hex)=>colorVerts(upper,hex).length>=12);
  assert.ok(posterColors.length>=4,`上层彩色海报贴画色彩丰富：${posterColors.join(',')}`);

  const fascia = byName('后勤服务大厅 · 民大超市 · 后勤服务大厅 · 深灰楣板与白色店名');
  const white = colorVerts(fascia,'#F5F3EA');
  assert.ok(white.length>100,'楣板白字网格存在');
  const minWy = Math.min(...white.map((v)=>v[1])), maxWy = Math.max(...white.map((v)=>v[1]));
  assert.ok(minWy<151.885 && maxWy<151.885,`白字整体位于楣板外表面 y=151.90 前方（max y=${maxWy.toFixed(4)}）`);
  const minda = white.filter(([x])=>x>674.8);
  const mx0 = Math.min(...minda.map(([x])=>x)), mx1 = Math.max(...minda.map(([x])=>x));
  assert.ok(minda.length>40 && mx1-mx0>1.45 && mx1>676.95,`英文 Minda 完整展开（x ${mx0.toFixed(2)}..${mx1.toFixed(2)}）`);

  const plaza = byName('博才楼西侧砖石广场 · 浅灰砖石广场与分缝');
  assert.ok(plaza,'缺少博才楼柱廊前浅灰砖石广场');
  const pb = meshBounds(plaza);
  assert.ok(pb.x0>=692.7 && pb.x0<=693.0 && pb.y0<=220.1 && pb.y1>=253.9 && pb.z1<.07,`砖石广场覆盖柱廊前草坪且让出 x=688 步道：${JSON.stringify(pb)}`);

  const inlay = byName('春晖广场 · 春晖广场 · 浅灰低对比方形回纹铺装');
  assert.ok(inlay && colorVerts(inlay,'#B5B3AA').length>100,'春晖广场回纹改为低对比浅灰细线');
  const hedge = byName('春晖广场 · 春晖广场 · 门廊前绿篱');
  assert.ok(hedge && meshBounds(hedge).z1<.50,`门廊前近景灌木降低不堵视线：${meshBounds(hedge).z1}`);

  const mast = byName('北区室外篮球场 · 球场高杆照明灯');
  assert.ok(mast,'缺少北区篮球场高杆照明灯');
  const mb = meshBounds(mast);
  assert.ok(mb.z1>=15.4 && colorVerts(mast,'#F0F1E4').length>=96,'高杆灯达 15.6m 且含足量灯头面板');

  let largeLiteNearXing = 0;
  for (const entry of scene.meshes) {
    if (!/^苗圃_broad_10[0-5](\.\d+)?$/.test(entry.name)) continue;
    for (const t of entry.t) {
      if (Math.hypot(t[0]-321,t[1]-141)<20 && t[4]>=1.2) largeLiteNearXing++;
    }
  }
  assert.equal(largeLiteNearXing,0,`红杏路口 20m 内不得有大冠幅低模六边形叶团树，实测 ${largeLiteNearXing}`);
});

test('北馆南移后保留正门视角，画面中心与门廊大部分面积避开树木', () => {
  const probe = makeRayProbe(scene.meshes.filter(({name})=>!name.startsWith('远景')));
  const north = atlas.places.find(({id})=>id==='north-lib');
  assert.ok(north.start.y>=64 && north.start.y<=68);
  const eye = new Vector3(north.start.x,north.start.y,north.start.z+WALK_EYE_HEIGHT);
  const {yaw,pitch} = north.walkingView;
  assert.ok(Math.abs(yaw+Math.PI/2)<.22);
  const aim = new Vector3(Math.sin(yaw),Math.cos(yaw),Math.tan(pitch)).normalize();
  const entrance = probe(eye,eye.clone().addScaledVector(aim,52));
  assert.ok(entrance?.name.includes('北馆东门'),entrance?.name);
  assert.ok(entrance.point.distanceTo(eye)>=26 && entrance.point.distanceTo(eye)<38);
  const samplePortal = (firstY,columns,heights) => Array.from({length:columns},(_,i)=>
    heights.map((z) => probe(eye,new Vector3(564.47,firstY+i,z))?.name)).flat();
  const center = samplePortal(62,5,[1.7,2.55,3.4,4.25]);
  assert.ok(center.filter((name)=>name?.includes('北馆东门')).length>=16);
  assert.ok(center.every((name)=>!name?.startsWith('苗圃')));
  const entirePortal = samplePortal(46.6,23,[1.6,2.3,3,3.7,4.4,5.1]);
  const treeHits = entirePortal.filter((name)=>name?.startsWith('苗圃'));
  assert.ok(treeHits.length/entirePortal.length<.19, `${treeHits.length} 条门廊视线被树遮挡`);
});

test('两辆车挡住横穿且南门直线路线开放', () => {
  const gate = atlas.places.find(({id})=>id==='gate');
  assert.ok(Math.abs(gate.walkingView.yaw)<.015);
  const cars = makeRayProbe(scene.meshes.filter(({name})=>name.startsWith('小汽车')));
  assert.equal(cars(new Vector3(gate.start.x,-201,.9),new Vector3(gate.start.x,-108,.9)),null);
  for (const [x,y,side] of [[613.2,-159,1],[596.7,-133,-1]]) {
    assert.equal(nav.surfaceAt(x,y),null,`${x} ${y} 停放车辆阻挡行走`);
    const z = nav.surfaceAt(610.5,y);
    assert.notEqual(z,null);
    const moved = nav.advance({x:610.5,y,z},side*17,0);
    assert.ok((x-moved.x)*side>.8,`${x} ${y} 横向靠近时在车身外停下`);
  }
});

test('金杏大道转入平视向西的步行机位，中央通行且横竖屏均看得到两列银杏', () => {
  const [place] = searchPlaces(atlas.places,'金杏大道');
  assert.equal(place.id,'ginkgo');
  assert.match(place.description,/道路南侧/);
  const silver=searchPlaces(atlas.places,'银杏大道')[0];
  assert.equal(silver.name,'智远楼南侧步行道');
  assert.ok(silver.eyeLevel && silver.start.y>0 && place.start.y<-110);
  assert.equal(searchPlaces(atlas.places,'银杏道')[0].id,'ginkgo');
  assert.ok(!route.includes(place.id));
  const driver = Object.assign(Object.create(AtlasCamera.prototype),{
    aspect:16/9, views:new Map(), home:true, mode:'orbit', motion:{},
    foot:new PerspectiveCamera(62,16/9,.12,18500), air:new PerspectiveCamera(46,16/9,.28,18500),
    drone:new PerspectiveCamera(60,16/9,.35,19000),
    controls:{enabled:true,target:new Vector3(),update() {}},
    keys:new Set(['KeyW']), taps:new Set(['KeyD']), invalidate() {},
  });
  driver.foot.up.set(0,0,1);
  driver.focus(place);
  assert.equal(driver.mode,'walk');
  assert.equal(driver.walkId,'ginkgo');
  assert.equal(driver.motion,null);
  assert.equal(driver.keys.size+driver.taps.size,0);
  assert.deepEqual(driver.position,place.start);
  assert.equal(placeLabelEligible(place,true,true),false);
  assert.equal(placeLabelEligible(place,true,false),true);
  assert.equal(driver.controls.enabled,false);
  const eye = driver.foot.position;
  const direction = driver.foot.getWorldDirection(new Vector3());
  assert.ok(direction.distanceTo(new Vector3(-1,0,0))<.005);
  assert.equal(eye.z-place.start.z,WALK_EYE_HEIGHT);
  assert.ok(Math.abs(eye.y+117)<.05 && eye.x>=605 && eye.x<=615);
  const foot = nav.advance(place.start,405-place.start.x,0);
  assert.ok(Math.abs(foot.x-405)<.02 && foot.y===place.start.y);
  const probe = makeRayProbe(scene.meshes.filter(({name})=>!name.startsWith('远景')));
  assert.equal(probe(eye,eye.clone().addScaledVector(direction,eye.x-402)),null);

  const trees = new Map(scene.meshes.filter(({name})=>name.startsWith('苗圃_ginkgo'))
    .flatMap(({t})=>t)
    .filter(([x,y])=>x>410 && x<585 && Math.abs(y+117)<13)
    .map((transform)=>[transform.slice(0,2).join(','),transform]));
  for (const [width,height] of [[1280,720],[375,812],[812,375]]) {
    driver.resize(width,height);
    driver.foot.updateMatrixWorld();
    const counts = [0,0];
    for (const [x,y,z,,,,sz] of trees.values()) {
      const target = new Vector3(x,y,z+sz*.55);
      const projected = target.clone().project(driver.foot);
      if (Math.abs(projected.x)>.92 || Math.abs(projected.y)>.92) continue;
      const hit = probe(eye,target);
      if (hit?.name.startsWith('苗圃_ginkgo') && Math.abs(hit.point.x-x)<8) counts[Number(y>eye.y)]++;
    }
    assert.ok(counts.every((count)=>count>=5), `${width}×${height} 两列可见银杏 ${counts}`);
  }
  driver.leaveWalk();
  assert.equal(driver.mode,'orbit');
  assert.equal(driver.controls.enabled,true);
  assert.deepEqual(driver.controls.target.toArray().slice(0,2),place.anchor.slice(0,2));
});

test('所有地点的步行起步方向有脚下净空与近景视锥净空', () => {
  const probe = makeRayProbe(scene.meshes.filter(({name})=>!name.startsWith('远景')));
  for (const place of atlas.places) {
    const {start,walkingView:{yaw,pitch}} = place;
    const eye = new Vector3(start.x,start.y,start.z+WALK_EYE_HEIGHT);
    assert.ok(forwardClearance(nav,start,yaw)>=5.75,`${place.name} 正前方步行`);
    for (const [turn,tilt,range] of [[0,0,6],[-.29,0,2.5],[.29,0,2.5],[0,.19,2.5],[0,-.19,2.5]]) {
      const direction = new Vector3(Math.sin(yaw+turn),Math.cos(yaw+turn),Math.tan(pitch+tilt)).normalize();
      const hit = probe(eye,eye.clone().addScaledVector(direction,range));
      assert.equal(hit,null,`${place.name} 初始画面遇到 ${hit?.name}`);
    }
  }
});

test('步行标签针对视线检测建筑遮挡，保留坐落在自身楼体的标签', () => {
  const eye = [0,0,WALK_EYE_HEIGHT];
  const target = {anchor:[20,0,4],match:'图书馆北馆'};
  const own = [19,0,8,8,0,0,13,'图书馆北馆 · 东门'];
  const lower = [8,0,1,4,0,0,2.49,'前方楼'];
  assert.equal(walkingLabelVisible(createSightlines([own]),eye,target),true);
  const withLower = createSightlines([own,lower]);
  assert.equal(withLower(eye,target.anchor,target.match),false);
  assert.equal(walkingLabelVisible(withLower,eye,target),false,'墙挡住标记下边缘即隐藏');
  const side = createSightlines([[10,.29,1,.17,0,0,5,'墙边'],own]);
  assert.equal(side(eye,target.anchor,target.match),false);
  assert.equal(walkingLabelVisible(side,eye,target),false,'建筑包围盒挡住锚点侧缘即隐藏');
  const tall = createSightlines([[8,0,3,8,.65,0,11,'旋转教学楼'],own]);
  assert.equal(walkingLabelVisible(tall,eye,target),false);
  assert.equal(walkingLabelVisible(tall,[0,0,14],{...target,anchor:[20,0,15]}),true);
  const outdoorNorth = atlas.places.find(({id})=>id==='north-lib');
  assert.ok(atlas.occluders.some((box)=>box[7]===outdoorNorth.match));
});

test('桌面和横竖屏地图点位不重叠，宿舍精选标注保留全部检索与键盘访问', () => {
  const bounds = getMapBounds(atlas.boundary);
  const ratio = bounds.w/bounds.h;
  const dorms = new Set(atlas.places.filter(({dormNumbers})=>dormNumbers).map(({id})=>id));
  for (const [vw,vh] of [[390,844],[375,812],[812,375],[1280,720]]) {
    const compact = vw<=570;
    const stageW = compact ? vw-16 : Math.min(1120,vw-48)*.7;
    const stageH = compact ? vh*.77*1.12/2.12 : vh*(vh<=490 ? .70 : .64);
    const width = Math.min(stageW,stageH*ratio);
    const height = width/ratio;
    const pinSize = compact ? 20 : 26;
    const top = 17;
    const reserved = [{x:width-100,y:height-17,w:100,h:17}];
    const settings = {width,height,pinSize,top,reserved,selected:'wuyun'};
    const pins = layoutMapPins(atlas.places,bounds,settings);
    assert.ok(pins.length>=(width<470?17:36));
    assert.ok(pins.some(({id})=>id==='wuyun'));
    assert.ok(pins.some(({id})=>id==='north-lib'));
    assert.ok(pins.some(({id})=>id==='ginkgo'));
    const visibleDorms = pins.filter(({id})=>dorms.has(id));
    assert.ok(visibleDorms.length>=1 && visibleDorms.length<=(width<470 ? 2 : 4));
    for (const [i,{box}] of pins.entries()) {
      assert.ok(box.x>=0 && box.y>=top && box.x+box.w<=width && box.y+box.h<=height);
      for (const other of [...pins.slice(i+1).map((pin)=>pin.box),...reserved]) {
        assert.ok(box.x+box.w<=other.x || other.x+other.w<=box.x ||
          box.y+box.h<=other.y || other.y+other.h<=box.y);
      }
    }
    const results = searchPlaces(atlas.places,'阶梯教室');
    assert.deepEqual(results.map(({id})=>id),['zhiyuan','huizhi']);
    assert.match(results[0].description,/进入阶梯教室.*示意/);
    const found = layoutMapPins(results,bounds,{...settings,query:true,selected:'zhiyuan'});
    assert.deepEqual(found.map(({id})=>id),['zhiyuan','huizhi']);
    assert.equal(nearestMapPin(found,'zhiyuan','ArrowDown'),'huizhi');
    assert.equal(nearestMapPin(found,'huizhi','ArrowUp'),'zhiyuan');
    const residence = searchPlaces(atlas.places,'第０７号公寓');
    const fromSearch = layoutMapPins(residence,bounds,{...settings,query:true});
    assert.deepEqual(fromSearch.map(({id})=>id),['dorm-7']);
    assert.ok(!pins.some(({id})=>id==='dorm-7'));
    const selected = layoutMapPins(atlas.places,bounds,{...settings,selected:'dorm-7'});
    assert.equal(selected[0].id,'dorm-7');
    const legacy = layoutMapPins(atlas.places,bounds,{...settings,selected:'dorm-1-3'});
    assert.equal(legacy[0].id,legacyDormIds['dorm-1-3']);
    const grouped = searchPlaces(atlas.places,'10-12栋');
    const focused = layoutMapPins(grouped,bounds,{...settings,query:true,focused:'dorm-12'});
    assert.equal(focused[0].id,'dorm-12');
    assert.equal(focused[0].anchorX,(grouped[2].anchor[0]-bounds.x)/bounds.w*width);
  }
});

test('更新后的民大路 y=122 主轴和南北支路实际通行，现有取景机位与相关飞行轨迹有净空', () => {
  const {campus} = splitExport(scene.meshes,atlas.waters);
  const probe = makeRayProbe(campus);
  const x0 = 100, x1 = 561, y = 122;
  const start = {x:x0,y,z:nav.surfaceAt(x0,y)};
  const exit = nav.advance(start,x1-x0,0);
  assert.ok(Math.abs(exit.x-x1)<.02);
  const crossStart = {x:499,y:102,z:nav.surfaceAt(499,102)};
  assert.ok(Math.abs(nav.advance(crossStart,0,42).y-144)<.02);
  const cuts=[x0,511.76,514.96,519.04,522.24,x1];
  const rise=x=>.375*Math.min(1,Math.max(0,(5.24-Math.abs(x-517))/3.2));
  for (const z of [.27,.68,1.73]) {
    for(const [i,x] of cuts.entries())if(i) {
      const prev=cuts[i-1];
      assert.equal(probe(new Vector3(prev,y,z+rise(prev)),new Vector3(x,y,z+rise(x))),null,`y=122 x=${x} z=${z}`);
    }
  }
  for (const x of [100,144,280,499,511.75,512.28,513.36,514.87,517,519.14,520.63,522.28,550,561]) {
    const hit = probe(new Vector3(x,y,.204+rise(x)),new Vector3(x,y,-.25));
    assert.ok(Math.abs(nav.surfaceAt(x,y)-.052-rise(x))<.007,`石榴籽广场纵坡 x=${x}`);
    assert.ok(hit && Math.abs(nav.surfaceAt(x,y)-hit.point.z)<.011,`民大路地面 x=${x}`);
  }

  function check(name,p,target) {
    const direction = target.clone().sub(p).normalize();
    assert.equal(probe(p,p.clone().addScaledVector(direction,1.1)),null,name+' 前向净空');
    for (const offset of [[0,0,2],[0,0,-2]]) {
      assert.equal(probe(p,p.clone().add(new Vector3(...offset))),null,name+' 竖向净空');
    }
  }
  function eye({yaw,pitch,distance,target}) {
    const unit = new Vector3(Math.sin(yaw)*Math.cos(pitch),Math.cos(yaw)*Math.cos(pitch),Math.sin(pitch));
    return target.clone().addScaledVector(unit,distance);
  }
  for (const view of scene.views) check(view.name,new Vector3(...view.eye),new Vector3(...view.target));
  const driver = {aspect:16/9,views:new Map(scene.views.map((view)=>[view.name,view]))};
  const poses = new Map();
  for (const place of atlas.places) {
    const pose = AtlasCamera.prototype.placePose.call(driver,place);
    check(place.name,eye(pose),pose.target);
    poses.set(place.id,pose);
  }
  for (const related of ['gate','south-lib','zhiyuan','pond']) {
    for (let i=0;i<=16;i++) {
      const pose = interpolateOrbit(poses.get(related),poses.get('minda'),i/16);
      check(related+'—民大路',eye(pose),pose.target);
    }
  }
});

test('可配路径产出可离线载入的单文件，坏输入保留已有文件', async (t) => {
  const directoryPath = await mkdtemp(fileURLToPath(new URL('../../work/atlas/test-',import.meta.url)));
  t.after(() => rm(directoryPath,{recursive:true,force:true}));
  const temp = join(directoryPath,'离线测试.html');
  const broken = join(directoryPath,'broken.gz');
  await writeFile(broken,'not gzip','utf8');
  const result = await assembleHtml({output:temp});
  const html = await readFile(result.output,'utf8');
  assert.equal(Buffer.byteLength(html),result.bytes);
  assert.match(html,/connect-src 'self'/);
  assert.match(html,/\.\/campus\.mp4/);
  assert.doesNotMatch(html,/<(?:script|link|img|video)\b[^>]*(?:src|href)\s*=\s*["'](?!data:)/i);
  assert.doesNotMatch(html,/<!-- (?:INLINE_[A-Z]+|SCENE_DATA|ATLAS_DATA) -->/);
  const embedded = html.match(/id="scene-data"[^>]*>([^<]+)<\/script>/)[1];
  const fingerprint = createHash('sha256').update(Buffer.from(embedded,'base64')).digest('hex');
  assert.equal(fingerprint,result.digest.scene);
  const metadata = JSON.parse(html.match(/id="atlas-data"[^>]*>([^<]+)<\/script>/)[1]);
  assert.equal(metadata.places.length,result.places);
  assert.equal(metadata.digest.report,createHash('sha256').update(report).digest('hex'));
  await assert.rejects(assembleHtml({scene:broken,output:result.output}));
  assert.equal(await readFile(result.output,'utf8'),html);
  const directory = await readdir(directoryPath);
  assert.ok(!directory.some((name)=>name.startsWith('.atlas-')));
});

test('南北区可沿三组看台的阶梯登顶，前排座椅和球门阻止穿越',()=>{
  for (const [name,u,front,back,top,chair] of [
    ['南区田径场',14.46,-48.6,-62.65,5.34,4],
    ['南区田径场',22.95,53.19,62.48,2.58,12],
    ['北区田径场',36.09,50.3,61.81,3.38,48],
  ]) {
    const {center:[x,y],angle}=atlas.features.find(f=>f.name===name);
    const c=Math.cos(angle), s=Math.sin(angle);
    const at=(a,b)=>[x+a*c-b*s,y+a*s+b*c];
    const [ax,ay]=at(u,front);
    const p={x:ax,y:ay,z:nav.surfaceAt(ax,ay)};
    const d=back-front, q=nav.advance(p,-s*d,c*d);
    assert.ok(Math.abs(q.z-top)<.015,`${name} ${u}→${back}, z=${q.z}`);
    assert.ok(Math.hypot(q.x-p.x,q.y-p.y)>Math.abs(d)-.03);
    const ret=nav.advance(q,s*d,-c*d);
    assert.ok(Math.hypot(ret.x-p.x,ret.y-p.y)<.02);
    assert.equal(nav.surfaceAt(...at(chair,Math.sign(back)*57.9)),null,name);
    assert.equal(nav.surfaceAt(...at(-53.6,0)),null,name);
  }
});


test('沿路看民大的 18 个镜头均能抵达地图上的步行点', async () => {
  const {walk}=JSON.parse(await read('../../work/film/route.json'));
  const places=new Map(atlas.places.map(p=>[p.id,p]));
  assert.equal(new Set(walk.shots.map(s=>s[1])).size,18);
  for (const [t,shotId] of walk.shots) {
    const key = legacyDormIds[shotId] ?? shotId;
    assert.ok(places.has(key),key);
    const {start,anchor}=places.get(key);
    assert.equal(nav.surfaceAt(start.x,start.y),start.z,key);
    const [x,y]=walk.path[t*walk.hz];
    // The north-library orbit pivot is in the middle of the building. Its
    // east entrance is a better point of comparison from the approach.
    const distances=[Math.hypot(x-anchor[0],y-anchor[1]),Math.hypot(x-start.x,y-start.y)];
    assert.ok(Math.min(...distances)<140,key);
  }
});


test('南门车道和金杏大道的两处人行横道方向垂直、条纹互不压叠',()=>{
  const crosswalkMeshes=scene.meshes.filter(m=>m.name.endsWith('· 斑马线'));
  assert.equal(crosswalkMeshes.length,1,'斑马线应合并为单一网格');
  const mesh=crosswalkMeshes[0];
  const bytes=Buffer.from(mesh.p,'base64');
  const triCount=bytes.length/36;
  const parent=Array.from({length:triCount},(_,i)=>i);
  const find=(i)=>parent[i]===i?i:(parent[i]=find(parent[i]));
  const owners=new Map();
  const tris=[];
  for(let t=0;t<triCount;t++){
    const base=t*36, vs=[];
    for(const off of [0,12,24]){
      const v=[Math.round(bytes.readFloatLE(base+off)*1e4),
        Math.round(bytes.readFloatLE(base+off+4)*1e4),
        Math.round(bytes.readFloatLE(base+off+8)*1e4)];
      vs.push(v);
      const key=v.join(',');
      if(owners.has(key)){const a=find(t),b=find(owners.get(key));parent[a]=b;}
      else owners.set(key,t);
    }
    tris.push(vs.map(([x,y,z])=>[x/1e4,y/1e4,z/1e4]));
  }
  const comps=new Map();
  for(let t=0;t<triCount;t++){
    const r=find(t);
    if(!comps.has(r))comps.set(r,[]);
    comps.get(r).push(t);
  }
  const hullOf=(pts)=>{
    const u=[...new Map(pts.map(p=>[`${p[0].toFixed(4)},${p[1].toFixed(4)}`,p])).values()]
      .sort((a,b)=>a[0]-b[0]||a[1]-b[1]);
    const cross=(o,a,b)=>(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]);
    const lo=[],hi=[];
    for(const p of u){while(lo.length>=2&&cross(lo[lo.length-2],lo[lo.length-1],p)<=0)lo.pop();lo.push(p);}
    for(let i=u.length-1;i>=0;i--){const p=u[i];while(hi.length>=2&&cross(hi[hi.length-2],hi[hi.length-1],p)<=0)hi.pop();hi.push(p);}
    lo.pop();hi.pop();
    return lo.concat(hi);
  };
  const stripes=[];
  for(const group of comps.values()){
    const pts3=group.flatMap(t=>tris[t]);
    const topZ=Math.max(...pts3.map(p=>p[2]));
    const hull=hullOf(pts3.map(p=>[p[0],p[1]]));
    let best=null;
    for(let i=0;i<hull.length;i++){
      const [x1,y1]=hull[i],[x2,y2]=hull[(i+1)%hull.length];
      const a=Math.atan2(y2-y1,x2-x1),c=Math.cos(a),s=Math.sin(a);
      const us=hull.map(([x,y])=>x*c+y*s),vs=hull.map(([x,y])=>-x*s+y*c);
      const area=(Math.max(...us)-Math.min(...us))*(Math.max(...vs)-Math.min(...vs));
      if(!best||area<best.area)best={area,u0:Math.min(...us),u1:Math.max(...us),v0:Math.min(...vs),v1:Math.max(...vs),c,s};
    }
    const uc=(best.u0+best.u1)/2,vc=(best.v0+best.v1)/2;
    stripes.push({cx:uc*best.c-vc*best.s,cy:uc*best.s+vc*best.c,
      w:best.u1-best.u0,d:best.v1-best.v0,topZ,hull});
  }
  assert.ok(stripes.length>=200,`斑马线条纹盒数量异常：${stripes.length}`);
  for(const s of stripes){
    assert.ok(s.topZ>.05&&s.topZ<.07,`条纹顶面应贴合沥青顶+0.012m（实测 ${s.topZ}）`);
    assert.ok(Math.max(s.w,s.d)>2.95&&Math.max(s.w,s.d)<3.05,'条纹长边应为 3.0m');
    assert.ok(Math.min(s.w,s.d)>.42&&Math.min(s.w,s.d)<.48,'条纹宽应为 0.45m');
  }
  const satOverlap=(h1,h2)=>{
    for(const poly of [h1,h2])for(let i=0;i<poly.length;i++){
      const [x1,y1]=poly[i],[x2,y2]=poly[(i+1)%poly.length],nx=-(y2-y1),ny=x2-x1;
      let min1=Infinity,max1=-Infinity,min2=Infinity,max2=-Infinity;
      for(const [x,y] of h1){const p=x*nx+y*ny;min1=Math.min(min1,p);max1=Math.max(max1,p);}
      for(const [x,y] of h2){const p=x*nx+y*ny;min2=Math.min(min2,p);max2=Math.max(max2,p);}
      if(max1<=min2+1e-5||max2<=min1+1e-5)return false;
    }
    return true;
  };
  for(let i=0;i<stripes.length;i++)for(let j=i+1;j<stripes.length;j++){
    if(Math.hypot(stripes[i].cx-stripes[j].cx,stripes[i].cy-stripes[j].cy)>8)continue;
    assert.equal(satOverlap(stripes[i].hull,stripes[j].hull),false,'条纹 OBB 不应相互压叠');
  }
  // 南门车道横道（长条沿 Y）与金杏大道横道（长条沿 X）方向垂直且均成组存在。
  const near=stripes.filter(s=>s.cx>560&&s.cx<650&&s.cy>-145&&s.cy<-105);
  const entryBars=near.filter(s=>s.d>s.w&&Math.abs(s.cy+125)<1&&s.cx>593&&s.cx<617);
  const avenueBars=near.filter(s=>s.w>s.d&&s.cy>-121.5&&s.cy<-112.5&&
    (Math.abs(s.cx-590)<4||Math.abs(s.cx-620)<4));
  assert.ok(entryBars.length>=20,`南门车道横道条纹不足（${entryBars.length}）`);
  assert.ok(avenueBars.length>=16,`金杏大道横道条纹不足（${avenueBars.length}）`);
  const lamps=scene.meshes.find(m=>m.name==='金杏大道 · 三枝庭灯').t;
  assert.equal(lamps.filter(([x,y])=>Math.abs(x-605)<20 && Math.abs(y+117)>4.8).length,4);
});

test('北区乒乓球场改为露天球场：蓝色面层球台划线围网齐全且无封闭馆结构',()=>{
  const hall=reportData.components.find(({name})=>name==='北区乒乓球场');
  assert.ok(hall && hall.kind==='landmark','report 应包含北区乒乓球场地标');
  assert.ok(Math.hypot(hall.center[0]-46.4,hall.center[1]-426.2)<.5);
  assert.ok(Math.abs(hall.width-52)<.5 && Math.abs(hall.depth-38)<.5,'露天乒乓球场尺度应收敛为 52×38');
  const bhMeshes=scene.meshes.filter(({name})=>name.startsWith('北区乒乓球场 · '));
  for (const part of ['露天场地与划线','乒乓球台与球网','周边围网与灯杆']) {
    assert.ok(bhMeshes.some(({name})=>name===`北区乒乓球场 · ${part}`),part);
  }
  assert.equal(bhMeshes.some(({name})=>/屋面|天窗|外墙|封闭/.test(name)),false,
    '露天乒乓球场不得残留屋面、天窗或外墙网格');
  const colorsOf=(entry)=>new Set(Buffer.from(entry.c,'base64').reduce((rows,_,i,a)=>i%3?rows:
    (rows.push(`${a[i]},${a[i+1]},${a[i+2]}`),rows),[]));
  const floor=bhMeshes.find(({name})=>name.endsWith('露天场地与划线'));
  assert.ok(colorsOf(floor).has('109,156,196') && colorsOf(floor).has('58,120,184'),
    '蓝色丙烯酸面层与浅蓝场地底色应同时存在');
  const tables=bhMeshes.find(({name})=>name.endsWith('乒乓球台与球网'));
  assert.ok(colorsOf(tables).has('27,71,128'),'应有深蓝乒乓球台');
  const maxZ=Math.max(...bhMeshes.map((m)=>meshBounds(m).z1));
  assert.ok(maxZ<9,'露天乒乓球场最高构件应远低于原 13m 封闭屋面');

  const place=atlas.places.find(({id})=>id==='north-pingpong');
  assert.ok(place,'缺少北区乒乓球场点位');
  assert.equal(searchPlaces(atlas.places,'乒乓球馆')[0]?.id,'north-pingpong');
  assert.equal(searchPlaces(atlas.places,'蓝厅')[0]?.id,'north-pingpong');
  assert.notEqual(nav.surfaceAt(place.start.x,place.start.y),null,'入口应站在可步行面层上');
  assert.equal(nav.surfaceAt(46.4,426.2),null,'场中心保留原步行阻挡口径');
  const map=drawFeature(atlas.features.find(({name})=>name==='北区乒乓球场'));
  assert.match(map,/data-skylights="0"/);
  assert.equal((map.match(/class="bluehall-skylight"/g)??[]).length,0,'地图不应再画 6 格天窗');
  assert.match(map,/#3a78b8/);
  const {parts}=buildingIndex(atlas);
  assert.ok(parts.has('north-pingpong'),'乒乓球场及附属应归入同一 POI');
});

test('北区真实路网：路径不穿建筑足迹，关键入口连通，西侧双幅干道不再缺失',()=>{
  const inRect=(px,py,[cx,cy],w,d,angle)=>{
    const c=Math.cos(angle),s=Math.sin(angle);
    const u=((px-cx)*c+(py-cy)*s)/(w/2), v=(-(px-cx)*s+(py-cy)*c)/(d/2);
    return Math.abs(u)<1 && Math.abs(v)<1;
  };
  const wc=reportData.components.find(({name})=>name==='风雨球场');
  const bh=reportData.components.find(({name})=>name==='北区乒乓球场');
  const nh=reportData.components.find(({name})=>name==='北区排球·羽毛球场馆');
  const bb=reportData.components.find(({name})=>name==='北区室外篮球场');
  const [bx0,by0,bx1,by1]=bb.court_bounds.map((v,i)=>v+bb.center[i%2]);
  for (const [a,b] of atlas.paths) {
    const mx=(a[0]+b[0])/2, my=(a[1]+b[1])/2;
    assert.equal(inRect(mx,my,wc.center,wc.width,wc.depth,wc.orientation),false,`路径中点穿风雨球场 ${a}-${b}`);
    assert.equal(inRect(mx,my,bh.center,bh.width,bh.depth,bh.orientation),false,`路径中点穿乒乓球场 ${a}-${b}`);
    assert.equal(insidePolygon(mx,my,nh.outline),false,`路径中点穿排球羽毛球馆 ${a}-${b}`);
    assert.ok(!(mx>bx0&&mx<bx1&&my>by0&&my<by1),`路径中点穿篮球场 ${a}-${b}`);
  }
  // 道路图：端点 3 m 内合并，端点落在它段 3 m 内也相连。
  const segs=atlas.paths.map(([a,b])=>({a,b}));
  const nodes=[];
  const nid=(pt)=>{
    for(let k=0;k<nodes.length;k++) if(Math.hypot(nodes[k][0]-pt[0],nodes[k][1]-pt[1])<=3) return k;
    nodes.push(pt); return nodes.length-1;
  };
  const ids=segs.map(({a,b})=>[nid(a),nid(b)]);
  const adj=nodes.map(()=>new Set());
  const d2seg=(p,a,b)=>{
    const ux=b[0]-a[0],uy=b[1]-a[1],L=ux*ux+uy*uy;
    const t=L?Math.max(0,Math.min(1,((p[0]-a[0])*ux+(p[1]-a[1])*uy)/L)):0;
    return Math.hypot(p[0]-a[0]-t*ux,p[1]-a[1]-t*uy);
  };
  segs.forEach(({a,b},k)=>{
    const [i,j]=ids[k]; adj[i].add(j); adj[j].add(i);
    segs.forEach((o,m)=>{
      if(m===k) return;
      const [u,v]=ids[m];
      if(d2seg(a,o.a,o.b)<=3||d2seg(b,o.a,o.b)<=3){
        adj[i].add(u);adj[i].add(v);adj[j].add(u);adj[j].add(v);
        adj[u].add(i);adj[u].add(j);adj[v].add(i);adj[v].add(j);
      }
    });
  });
  // (109,138.5) 距最近折点 (105,142) 约 5.3m，nid() 会新建孤立点；改用真实交汇折点 (105,142)。
  const start=nid([105,142]);
  assert.ok(nodes[start][0]===105&&nodes[start][1]===142&&adj[start].size>0,'BFS 起点应为真实道路交汇节点');
  const seen=new Set([start]); const stack=[start];
  while(stack.length){const cur=stack.pop();for(const nxt of adj[cur])if(!seen.has(nxt)){seen.add(nxt);stack.push(nxt);}}
  const reachable=(pt)=>nodes.some((n,k)=>seen.has(k)&&Math.hypot(n[0]-pt[0],n[1]-pt[1])<=12);
  const toe=[84.13808848216615,499.61017268592656];
  const pingpong=atlas.places.find(({id})=>id==='north-pingpong');
  const northhall=atlas.places.find(({id})=>id==='north-hall');
  assert.ok(reachable(toe),'风雨球场东北入口应连通民大路');
  assert.ok(reachable([pingpong.start.x,pingpong.start.y]),'乒乓球场入口应连通');
  assert.ok(reachable([northhall.start.x,northhall.start.y]),'排球羽毛球馆入口应连通');
  assert.ok(reachable([-28,415]),'西侧双幅干道应连通');
  const near=(pt,tol)=>atlas.paths.some(([a,b])=>Math.hypot(a[0]-pt[0],a[1]-pt[1])<tol||Math.hypot(b[0]-pt[0],b[1]-pt[1])<tol);
  assert.ok(near([-28.1,414.6],3),'机场南四路东幅应经过 (-28,415)');
  assert.ok(near([-12.3,456.5],3),'团结路西幅应经过 (-12,456)');
  assert.ok(near([-205.3,114.3],3)&&near([-212.5,129.2],3),'双幅路南端应接民大路');
  assert.ok(near([36.9,516.7],3)&&near([-12.3,456.5],3),'双幅路北端应抵达核实路网北端 (36.9,516.7)/(-12.3,456.5)');
  // Wave 4 (D4)：自由端与断档接点均须共享真实节点并落在民大路主网 BFS 内。
  const nearSeg=(pt,tol)=>atlas.paths.some(([a,b])=>{
    const ux=b[0]-a[0],uy=b[1]-a[1],l2=ux*ux+uy*uy;
    const t=l2?Math.max(0,Math.min(1,((pt[0]-a[0])*ux+(pt[1]-a[1])*uy)/l2)):0;
    return Math.hypot(pt[0]-a[0]-t*ux,pt[1]-a[1]-t*uy)<=tol;
  });
  assert.ok(nearSeg([250,230],3.6),'青春大道机位(250,230)附近应有南北沥青车行道');
  assert.ok(nearSeg([321,141.5],3.6),'红杏路口(321,141)所在东西断档应已铺通');
  for (const [pt,label] of [
    [[250,197.5],'青春大道与C28/C29共享路口'],
    [[250,352.5],'青春大道北段与横联共享节点'],
    [[394,141],'C31与教学支路1共享节点'],
    [[105,385],'兰州路北延路口节点'],
    [[393,310],'五食堂F01东北端接入节点'],
    [[395,326],'五食堂F06东北端接入节点'],
    [[368,340.58],'F01/F06干净共享节点J'],
    [[292,362.5],'六食堂楼前续路节点'],
  ]) {
    assert.ok(near(pt,0.2),`${label}应存在精确共享端点`);
    assert.ok(reachable(pt),`${label}应连通至民大路主网`);
  }
  assert.equal(atlas.paths.some(([a,b])=>
    (Math.hypot(a[0]-368,a[1]-340)<.1&&Math.hypot(b[0]-345,b[1]-353)<.1)||
    (Math.hypot(b[0]-368,b[1]-340)<.1&&Math.hypot(a[0]-345,a[1]-353)<.1)),false,
    '旧近接重叠的 F02 短腿应已清理');
});

test('30栋学生公寓：七层红砖院落体量、南立面柱廊入口与门楣标识，六食堂西立面嵌入式肯德基门店与别名检索', () => {
  const byName = (name) => scene.meshes.find((entry) => entry.name===name);
  const colorSet = (entry) => {
    const bytes = Buffer.from(entry.c,'base64'), out = new Set();
    for (let i=0;i<bytes.length;i+=3) out.add(`${bytes[i]},${bytes[i+1]},${bytes[i+2]}`);
    return out;
  };
  const d30 = reportData.components.find(({name})=>name==='30栋 · 创培空间');
  assert.ok(d30,'缺少 30栋 · 创培空间 组件');
  assert.equal(d30.kind,'dorm');
  assert.equal(d30.floors,7);
  assert.ok(Math.abs(d30.center[0]-113.89)<0.01&&Math.abs(d30.center[1]-528.21)<0.01,'30栋中心位于卫星标定位置');
  assert.ok(Math.abs(d30.width-64)<0.01&&Math.abs(d30.depth-70)<0.01,'外包络应为 64×70m');
  assert.ok(Math.abs(d30.orientation+0.5778)<0.001,'朝向应与校园网格一致');
  assert.ok(!d30.volumes||d30.volumes.length===0,'30栋只生成一个外包络');
  assert.ok(!scene.meshes.some(({name})=>/^Maker Center/.test(name)),'旧 Maker Center 网格全部移除');
  const q='30栋 · 创培空间 · ';
  const north=byName(q+'北翼七层红砖主楼'), west=byName(q+'西翼七层红砖楼'),
    east=byName(q+'东翼五层红砖楼'), south=byName(q+'南翼三层灰顶裙房'),
    portal=byName(q+'南立面红砖柱廊'), entry=byName(q+'学生公寓入口门厅'),
    sign=byName(q+'门楣 MAKER CENTER 标识'), windows=byName(q+'白色窗框与外窗'),
    ac=byName(q+'空调外机'), court=byName(q+'内天井庭院铺装与绿地'),
    pergola=byName(q+'内天井格栅采光顶'), roof=byName(q+'屋面女儿墙与楼梯间'),
    carport=byName(q+'东侧蓝灰遮阳车棚');
  assert.ok(north&&west&&east&&south&&portal&&entry&&sign&&windows&&ac&&court&&pergola&&roof&&carport,
    '缺少 30栋 的体量/柱廊/窗/空调/内院/车棚构件网格');
  const nb=meshBounds(north), wb=meshBounds(west), sb=meshBounds(south), eb=meshBounds(east);
  assert.ok(nb.z1>22&&nb.z1<25.5,'北翼七层主体约 23.1m');
  assert.ok(wb.z1>22&&wb.z1<25.5,'西翼七层主体约 23.1m');
  assert.ok(sb.z1<=11.5,'南翼三层裙房（含柱廊梁）不超高');
  assert.ok(eb.z1>15&&eb.z1<18,'东翼五层约 16.5m');
  assert.ok(colorSet(north).has('168,82,59')&&colorSet(west).has('168,82,59')&&colorSet(south).has('168,82,59'),'红砖主色未能命中 A8523B');
  assert.ok(colorSet(windows).has('242,240,234')&&colorSet(windows).has('51,69,79'),'白框 F2F0EA 与深色玻璃 33454F');
  assert.ok(colorSet(ac).has('228,226,218'),'空调外机浅灰白 E4E2DA');
  assert.ok(colorSet(sign).has('245,243,236'),'门楣白字 MAKER CENTER F5F3EC');
  const pb=meshBounds(portal);
  assert.ok(pb.z1>5.0&&pb.z1<5.6,'柱廊梁顶约 5.25m');
  const pg=meshBounds(pergola);
  assert.ok(pg.z1>9.5&&pg.z1<10.6,'内院格栅采光顶约 10m');
  assert.ok(colorSet(pergola).has('143,166,176')&&colorSet(pergola).has('214,211,200'),'格栅采光顶为浅钢灰+浅蓝灰玻璃');
  assert.ok(colorSet(carport).has('124,153,172'),'东侧车棚为蓝灰色');

  const prefix='六食堂 · 肯悦咖啡门店 · ';
  assert.ok(!byName('六食堂 · 肯德基门店红色招牌与白字')&&!byName('六食堂 · 肯德基门店玻璃门面')
    &&!byName('六食堂 · 肯德基门店基座与红色檐口'),'旧独立红色 KFC 盒子门头已移除');
  const kFront=byName(prefix+'白框玻璃门面');
  const kLight=byName(prefix+'竖向广告灯箱');
  const kDeck=byName(prefix+'木平台与灰石台阶');
  const kBoxes=byName(prefix+'KCOFFEE 花箱与绿植');
  const kUmb=byName(prefix+'红白条纹遮阳伞');
  const kSeat=byName(prefix+'金属桌椅与红色立桶');
  assert.ok(kFront&&kLight&&kDeck&&kBoxes&&kUmb&&kSeat,'缺少嵌入式门店与外摆构件网格');
  const front=meshBounds(kFront), deck=meshBounds(kDeck);
  assert.ok(front.z1>3.8&&front.z1<=4.2,'门店仅一层、止于六食堂首层檐口(4.14m)');
  assert.ok(front.x1<274&&front.x0>269,'门面贴六食堂西立面(世界 x 约 270–273.4)');
  assert.ok(deck.z1<=0.45,'门前木平台低矮(≤0.45m)');
  assert.ok(deck.x0<front.x0&&deck.x0>265,'露台仅向门外小幅外摆，不是独立凸出小楼');
  const frontColors=colorSet(kFront);
  assert.ok(frontColors.has('236,235,228')&&frontColors.has('184,167,140')&&frontColors.has('30,34,37')
    &&frontColors.has('255,255,255'),'白框玻璃门＋深色竖条 KCOFFEE 白字');
  const lightColors=colorSet(kLight);
  assert.ok(lightColors.has('200,40,44')&&lightColors.has('237,231,218')&&meshBounds(kLight).z1<=4,
    '门旁竖向堆叠红/米白广告灯箱');
  const boxColors=colorSet(kBoxes);
  assert.ok(boxColors.has('35,39,42')&&boxColors.has('244,243,238')&&boxColors.has('79,122,62'),
    '深色 KCOFFEE 白字花箱＋绿植');
  const umbColors=colorSet(kUmb);
  assert.ok(umbColors.has('201,24,29')&&umbColors.has('242,239,232'),'红白条纹遮阳伞');
  const seatColors=colorSet(kSeat);
  assert.ok(seatColors.has('201,24,29')&&meshBounds(kUmb).z1>2.5&&meshBounds(kUmb).z1<3.1,
    '红色小立桶与约 2.8m 伞高');
  const six=reportData.components.find(({name})=>name==='六食堂');
  assert.equal(six.volumes?.length,1,'仅保留一处低矮外摆包络纳入 check_site');
  const [vx,vy,vw,vd,,vz0,vz1]=six.volumes[0];
  assert.ok(vw*vd<42&&vz1-vz0<=4.2,'旧 6.85m 独立红盒子包络已收敛为外摆尺度');
  assert.ok(Math.abs(vx-269.69)<0.05&&Math.abs(vy-389.93)<0.05,'外摆包络贴合六食堂西侧门前');
  for (const term of ['肯德基','KFC','KCOFFEE','肯悦咖啡']) {
    assert.ok(searchPlaces(atlas.places,term).some(({id})=>id==='canteen-6'),term+' 命中六食堂');
  }
});
