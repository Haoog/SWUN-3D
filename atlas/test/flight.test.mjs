import test from 'node:test';
import assert from 'node:assert/strict';
import { PerspectiveCamera, Vector3 } from 'three';
import { AtlasCamera } from '../src/camera.js';
import { Tour } from '../src/tour.js';

test('校界、升降、加速和退出清理',()=>{
  const c = Object.assign(Object.create(AtlasCamera.prototype),{
    mode:'orbit', home:true, air:new PerspectiveCamera(), drone:new PerspectiveCamera(),
    boundary:[[470,-160],[500,-160],[500,-140],[470,-140]],
    controls:{target:new Vector3(),update(){}}, keys:new Set(), taps:new Set(), invalidate(){},
  });
  c.enterFlight();
  c.turnFlight(-c.heading,.5);
  c.key('KeyW',true);
  c.update(100);
  const y=c.drone.position.y;
  c.update(150);
  const normal=c.drone.position.y-y;
  c.key('ShiftRight',true);
  c.update(200);
  assert.ok(c.drone.position.y-y>3*normal);
  c.key('KeyE',true,true);
  for(let i=5;i<110;i++) c.update(i*50);
  assert.equal(c.drone.position.z,360);
  assert.ok(c.drone.position.y<=-140);
  c.key('KeyE',false,true);
  c.key('KeyQ',true);
  for(let i=110;i<250;i++) c.update(i*50);
  assert.equal(c.drone.position.z,45);
  c.leaveFlight();
  assert.equal(c.mode,'orbit');
  assert.equal(c.keys.size+c.taps.size,0);
  assert.equal(c.controls.enabled,true);
});

test('暂停保留时钟，变速、换线和首尾循环',()=>{
  const t = new Tour();
  t.tick(0); t.tick(100);
  t.pause(true);
  t.tick(5000);
  assert.equal(t.elapsed,100);
  t.speed=2;
  t.pause(false);
  t.tick(6000); t.tick(6100);
  assert.equal(t.elapsed,300);
  t.choose('study');
  assert.equal(t.progress,0);
  t.step(-1);
  assert.equal(t.place,t.stops.at(-1));
  t.tick(0);
  for(let i=1;i<=31;i++) t.tick(100*i);
  assert.equal(t.place,'huizhi');
  assert.equal(t.progress,0);
});
