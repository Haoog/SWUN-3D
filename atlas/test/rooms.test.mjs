import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, mkdtemp, readFile, rm, copyFile } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';
import { gunzipSync } from 'node:zlib';
import { PerspectiveCamera, Vector3 } from 'three';
import { assembleHtml, defaults } from '../build.mjs';
import { AtlasCamera } from '../src/camera.js';
import { createRoomCache, createRoomNavigation, roomEntries, ROOM_EYE_HEIGHT, validateRoom } from '../src/rooms.js';
import { makeRayProbe } from './rays.mjs';
import { searchPlaces, landmarks } from '../src/places.js';

const data = JSON.parse(await readFile(join(defaults.rooms,'rooms.json'),'utf8'));
const reading = validateRoom(data.find(({id})=>id==='reading'),'reading');
const lecture = validateRoom(data.find(({id})=>id==='lecture'),'lecture');
const readScene = async (id) => JSON.parse(gunzipSync(await readFile(join(defaults.rooms,id+'.gz'))));

test('弧窗阅览室入口与检索归北馆，南馆地点介绍仅跳转北馆', async () => {
  assert.equal(roomEntries.reading.placeId,'north-lib');
  assert.equal(roomEntries.reading.building,'图书馆北馆');
  assert.equal(roomEntries.lecture.placeId,'zhiyuan');
  assert.ok(Object.values(roomEntries).every(({placeId})=>placeId!=='south-lib'));
  assert.deepEqual(searchPlaces(landmarks,'弧窗阅览室').map(({id})=>id),['north-lib']);
  const html = await readFile(new URL('../index.html',import.meta.url),'utf8');
  assert.match(html,/id="north-library-link"[^>]*>前往图书馆北馆<\/button>/);
  const script = await readFile(new URL('../src/main.js',import.meta.url),'utf8');
  assert.match(script,/north-library-link'\)\.hidden = active\.id!==['"]south-lib/);
  assert.match(script,/selectPlace\(roomEntries\.reading\.placeId\)/);
});

test('阅览室可走进主通道和书架侧廊，桌椅、门后和墙边有碰撞', () => {
  const nav = createRoomNavigation(reading);
  const foot = {x:0,y:-7.05,z:0};
  const far = nav.advance(foot,0,13);
  assert.ok(Math.abs(far.y-5.95)<.001);
  assert.equal(far.x,0);
  assert.equal(far.z,0);
  const shelfSide = nav.advance({x:0,y:5.75,z:0},-6.3,0);
  assert.ok(Math.abs(shelfSide.x+6.3)<.02);
  const rearward = nav.advance(shelfSide,0,-10);
  assert.ok(rearward.y<-4.2);
  const desks = nav.advance({x:0,y:-4.46,z:0},8,0);
  assert.ok(desks.x<1.3 && desks.x>.9);
  assert.ok(nav.advance(foot,0,-10).y>reading.bounds[1]+.282);
  assert.throws(()=>validateRoom({...reading,spawn:[3,-4.4,0]},'reading'));
  assert.throws(()=>validateRoom({...reading,look:[0,-7.05,2]},'reading'));
});

test('阶梯教室能从最后一排到讲台再返回，侧通道也可上下', () => {
  const nav = createRoomNavigation(lecture);
  const [x,y,z] = lecture.spawn;
  let p = {x,y,z};
  for (const step of [1.68,1.4,1.12,.84,.56,.28,.14,0,.156]) {
    assert.ok(lecture.steps.some((row)=>row[4]===step) || step===0,step);
  }
  const stair = nav.advance(p,0,-6);
  assert.ok(stair.z>.7 && stair.z<1.1);
  const apron = nav.advance(stair,0,-10);
  assert.ok(apron.y>-8.04 && apron.y<-7.8);
  assert.equal(apron.z,.156);
  const rear = nav.advance(apron,0,15.4);
  assert.ok(rear.y>7.2);
  assert.equal(rear.z,1.68);
  const side = nav.advance({x:7.22,y:7.7,z:1.68},0,-15);
  assert.ok(side.y<-7);
  assert.equal(side.z,0);
  assert.equal(nav.surfaceAt(3,-3.68),null);
  assert.equal(nav.surfaceAt(4.48,-8.383),null);
});

test('两份室内网格的入口、全部原始拍摄机位与路线地面留有净空', async () => {
  const probes = [
    [reading,[[0,-7.05],[0,-4],[0,1],[0,5.7],[-6.3,5.45],[-6.3,-3.55]]],
    [lecture,[[.05,7.58],[0,6.1],[0,4.2],[0,1.6],[0,-1.4],[0,-4.3],[0,-7.66],[7.21,1.8]]],
  ];
  for (const [meta,route] of probes) {
    const data = await readScene(meta.id);
    const probe = makeRayProbe(data.meshes);
    const nav = createRoomNavigation(meta);
    const entrance = new Vector3(...meta.spawn);
    entrance.z += ROOM_EYE_HEIGHT;
    const views = [{name:'交互入口',eye:entrance.toArray(),target:meta.look},...data.views];
    for (const {name,eye,target} of views) {
      const p = new Vector3(...eye);
      const focus = new Vector3(...target).sub(p).normalize();
      assert.ok(nav.surfaceAt(p.x,p.y)!==null,name+' 俯视位置可通行');
      assert.equal(probe(p,p.clone().addScaledVector(focus,.65)),null,name+' 前向净空');
      for (const [x,y,z] of [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]]) {
        assert.equal(probe(p,p.clone().addScaledVector(new Vector3(x,y,z),.14)),null,name+' 相机近裁剪区');
      }
    }
    for (const [x,y] of route) {
      const z = nav.surfaceAt(x,y);
      assert.notEqual(z,null,`${meta.id} route ${x},${y}`);
      const floor = probe(new Vector3(x,y,z+1.61),new Vector3(x,y,z-.16));
      assert.ok(floor && Math.abs(floor.point.z-z)<.029,`${meta.id} floor ${x},${y}`);
    }
  }
});

test('进入、退出和室内复位使用同一运动控制，并清除残留输入', () => {
  const navigation = {advance:(p)=>p};
  const camera = Object.assign(Object.create(AtlasCamera.prototype),{
    navigation, keys:new Set(['KeyW']), taps:new Set(['KeyD']), canvas:{hasPointerCapture:()=>false},
    mode:'walk', position:{x:501,y:122,z:.05}, eyeZ:1.72,yaw:.75,pitch:.18,walkId:'minda',
    foot:new PerspectiveCamera(), controls:{enabled:false},aspect:16/9, invalidate:()=>{},
  });
  camera.foot.up.set(0,0,1);
  camera.enterRoom({meta:lecture,nav:createRoomNavigation(lecture),cameraFov:52});
  assert.equal(camera.keys.size+camera.taps.size,0);
  assert.deepEqual(camera.position,{x:.05,y:7.58,z:1.68});
  const originalYaw = camera.yaw;
  camera.key('KeyW',true,false,true);
  assert.equal(camera.keys.size,0,'忽略切换前已按住的键所发出的重复事件');
  camera.key('KeyW',true);
  for (let time=100;time<820;time+=16) camera.update(time);
  assert.ok(camera.position.y<6.4);
  camera.resetRoomCamera();
  assert.equal(camera.yaw,originalYaw);
  assert.deepEqual(camera.position,{x:.05,y:7.58,z:1.68});
  camera.key('KeyA',true,true);
  camera.exitRoom();
  assert.deepEqual(camera.position,{x:501,y:122,z:.05});
  assert.equal(camera.eyeZ,1.72);
  assert.equal(camera.yaw,.75);
  assert.equal(camera.pitch,.18);
  assert.equal(camera.walkId,'minda');
  assert.equal(camera.navigation,navigation);
  assert.equal(camera.keys.size+camera.taps.size,0);
  assert.equal(camera.foot.near,.12);

  camera.mode = 'orbit';
  camera.home = true;
  camera.controls.enabled = true;
  camera.air = new PerspectiveCamera();
  camera.air.position.set(569,115,48);
  camera.controls.target = new Vector3(501,122,4);
  camera.enterRoom({meta:reading,nav:createRoomNavigation(reading),cameraFov:54});
  camera.exitRoom();
  assert.equal(camera.mode,'orbit');
  assert.equal(camera.controls.enabled,true);
  assert.deepEqual(camera.air.position.toArray(),[569,115,48]);
  assert.deepEqual(camera.controls.target.toArray(),[501,122,4]);
});

test('室内模型缓存只保留一间，取消加载不会切入室内', async () => {
  let settle;
  let loads = 0, created = 0, disposed = 0;
  const cache = createRoomCache(
    (entry) => { loads++; return entry.id==='reading' ? Promise.resolve(entry) : new Promise((resolve)=>{settle=resolve;}); },
    (entry) => { created++; return {id:entry.id,dispose() {disposed++;}}; },
  );
  const first = await cache.open(reading);
  assert.equal(await cache.open(reading),first);
  assert.equal(loads,1);
  const pending = cache.open(lecture);
  cache.cancel();
  settle(lecture);
  assert.equal(await pending,null);
  assert.equal(created,1);
  assert.equal(disposed,0,'取消加载时不应提前销毁已缓存的旧室内');
  const retry = cache.open(lecture);
  settle(lecture);
  assert.equal((await retry).id,'lecture');
  assert.equal(created,2);
  assert.equal(disposed,1,'切换到新室内后再销毁旧室内');
});

test('室内 gzip、散列和元数据内嵌，缺一间或全部缺失时仍能打包室外', async (t) => {
  const fixtureRoot = await mkdtemp(fileURLToPath(new URL('../../work/atlas/rooms-test-',import.meta.url)));
  t.after(() => rm(fixtureRoot,{recursive:true,force:true}));
  const completeOutput = join(fixtureRoot,'complete.html');
  const complete = await assembleHtml({output:completeOutput});
  assert.equal(complete.rooms,2);
  const html = await readFile(completeOutput,'utf8');
  const atlas = JSON.parse(html.match(/id="atlas-data"[^>]*>([^<]+)<\/script>/)[1]);
  assert.equal(atlas.rooms.length,2);
  for (const room of atlas.rooms) {
    const element = html.match(new RegExp(`id="room-${room.id}-data"[^>]*>([^<]+)<\\/script>`));
    assert.ok(element,room.id);
    const packed = Buffer.from(element[1],'base64');
    assert.equal(createHash('sha256').update(packed).digest('hex'),room.sha256);
    assert.deepEqual(packed,await readFile(join(defaults.rooms,room.id+'.gz')));
  }
  const partial = join(fixtureRoot,'partial');
  await mkdir(partial);
  await Promise.all(['rooms.json','reading.gz'].map((file)=>copyFile(join(defaults.rooms,file),join(partial,file))));
  const oneRoom = await assembleHtml({rooms:partial,output:join(fixtureRoot,'partial.html')});
  assert.equal(oneRoom.rooms,1);
  assert.equal(oneRoom.places,complete.places);
  assert.match(oneRoom.notices[0],/lecture\.gz/);
  const noRooms = await assembleHtml({rooms:join(fixtureRoot,'absent'),output:join(fixtureRoot,'outdoor.html')});
  assert.equal(noRooms.rooms,0);
  assert.equal(noRooms.places,complete.places);
  assert.equal(noRooms.digest.scene,complete.digest.scene);
  assert.match(noRooms.notices[0],/rooms\.json/);
  const fallback = await readFile(noRooms.output,'utf8');
  assert.doesNotMatch(fallback,/<script id="room-(?:reading|lecture)-data"/);
});
