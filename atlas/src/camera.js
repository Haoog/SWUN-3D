import { MathUtils, PerspectiveCamera, Vector3 } from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { ROOM_EYE_HEIGHT } from './rooms.js';
import { WALK_EYE_HEIGHT, insidePolygon } from './navigation.js';

const {clamp, lerp} = MathUtils;
const visibilityByCamera = new WeakMap();

export const REAL_OBSERVATION_EYE_HEIGHT = 3.2;
export const REAL_OBSERVATION_MIN_DISTANCE = 32;
export const REAL_OBSERVATION_MAX_DISTANCE = 180;
const REAL_OBSERVATION_TARGET_HEIGHT = 2.15;

export function walkingSightlines(camera) {
  return visibilityByCamera.get(camera);
}
const OVERVIEW_TARGET = new Vector3(344,171,12);
const WALK_CODES = new Set(['KeyW','KeyA','KeyS','KeyD','ShiftLeft','ShiftRight',
  'ArrowLeft','ArrowRight','ArrowUp','ArrowDown']);
const FLIGHT_CODES = new Set([...WALK_CODES,'KeyQ','KeyE']);
const MIN_Z = 45, MAX_Z = 360;
const viewNames = {
  gate:'南大门', lake:'梦云湖', zhiyuan:'智远楼', plaza:'腾飞广场',
  minda:'民大路广场', 'north-track':'北区运动场', 'south-track':'南区运动场', island:'湖心圆台',
};
const closeDistances = { gate:110, plaza:152, lake:170, island:81, minda:192, shiliuzi:39, northeast:44, chunhui:58, auditorium:61, zhiyuan:137, covered:122,
  'south-track':225,'north-track':254,pond:112,'east-grove':104,'south-lib':165,'north-lib':180,theatre:150 };

function direction(yaw,pitch) {
  const z = Math.sin(pitch), horizontal = Math.cos(pitch);
  return new Vector3(Math.sin(yaw)*horizontal,Math.cos(yaw)*horizontal,z);
}

export function orbitPose(target, eye, fov) {
  const offset = eye.clone().sub(target);
  const distance = Math.max(0.01, offset.length());
  return {target:target.clone(), yaw:Math.atan2(offset.x,offset.y),
    pitch:Math.asin(clamp(offset.z/distance,-1,1)),distance,fov};
}

export function interpolateOrbit(from,to,t) {
  const turn = Math.atan2(Math.sin(to.yaw-from.yaw),Math.cos(to.yaw-from.yaw));
  const travel = from.target.distanceTo(to.target);
  const smooth = x => x*x*x*(10+x*(-15+6*x));
  // Near facades, rise above the eaves before turning. Carry the extra
  // altitude in the camera vector so its horizontal arc stays unchanged.
  const eyeZ = p=>p.target.z+Math.sin(p.pitch)*p.distance;
  const scale = Math.min(1, (travel+Math.abs(turn)*32+Math.abs(from.distance-to.distance))/38);
  const takeoff = .164 * scale * clamp((54-eyeZ(from))/17,0,1);
  const landing = .164 * scale * clamp((54-eyeZ(to))/17,0,1);
  const ease = smooth(clamp((t-takeoff)/(1-takeoff-landing),0,1));
  const lift = Math.sin(Math.PI*ease) * Math.min(175,travel*.18);
  const target = from.target.clone().lerp(to.target,ease);
  let pitch=lerp(from.pitch,to.pitch,ease);
  let distance=Math.exp(lerp(Math.log(from.distance),Math.log(to.distance),ease))+lift;
  const gain = scale * smooth(clamp(Math.min(t,1-t)/.205,0,1));
  const up = Math.max(0,51-target.z-distance*Math.sin(pitch))*gain;
  if (up>0) {
    const h=distance*Math.sin(pitch)+up, r=distance*Math.cos(pitch);
    pitch=Math.atan2(h,r);
    distance=Math.hypot(h,r);
  }
  return {target,yaw:from.yaw+turn*ease,pitch,distance,fov:lerp(from.fov,to.fov,ease)};
}

export function overviewPose(aspect, top=false) {
  const portrait = aspect < 0.88;
  const target = OVERVIEW_TARGET.clone();
  if (portrait && !top) target.set(435,100,9);
  if (!portrait && !top && aspect>1.48) target.set(401,125,9);
  const distance = top ? Math.max(1150,1160/Math.max(0.44,aspect))
    : (portrait ? 1050 : Math.max(aspect>1.48 ? 1052:1120,1370/aspect));
  return {target, yaw:top ? Math.PI : (aspect>1.48?2.66:2.57), pitch:top ? 1.552 : (portrait ? .43 : .44),
    distance, fov:portrait ? 60 : (aspect < 1.22 ? 55 : 52)};
}

export function observationPose(place, aspect=1) {
  const [x,y] = place.anchor;
  const start = place.start ?? {x,y,z:0};
  const ground = Number.isFinite(start.z) ? start.z : 0;
  const toPlace = place.walkingView?.yaw ?? Math.atan2(x-start.x,y-start.y);
  const target = new Vector3(x,y,ground+REAL_OBSERVATION_TARGET_HEIGHT);
  const eyeZ = ground+REAL_OBSERVATION_EYE_HEIGHT;
  const sourceDistance = Math.hypot(start.x-x,start.y-y);
  const vertical = eyeZ-target.z;
  const minimumHorizontal = Math.sqrt(Math.max(0,REAL_OBSERVATION_MIN_DISTANCE**2-vertical**2));
  const maximumHorizontal = Math.sqrt(Math.max(0,REAL_OBSERVATION_MAX_DISTANCE**2-vertical**2));
  const horizontal = clamp(sourceDistance || REAL_OBSERVATION_MIN_DISTANCE,
    minimumHorizontal,maximumHorizontal);
  const eye = target.clone().add(new Vector3(
    Math.sin(toPlace+Math.PI)*horizontal,
    Math.cos(toPlace+Math.PI)*horizontal,
    vertical,
  ));
  return orbitPose(target,eye,aspect<.85 ? 53 : 49);
}

export class AtlasCamera {
  constructor(canvas, navigation, views, invalidate, onInteract, reduced, boundary) {
    this.canvas = canvas;
    this.navigation = navigation;
    this.invalidate = invalidate;
    this.onInteract = onInteract;
    this.reduced = reduced;
    this.aspect = 1;
    this.views = new Map(views.map((view) => [view.name,view]));
    this.mode = 'orbit';
    this.qaActive = false;
    this.air = new PerspectiveCamera(48,1,0.2,19000);
    this.boundary = boundary;
    this.drone = new PerspectiveCamera(60,1,.35,19000);
    this.drone.up.set(0,0,1);
    this.foot = new PerspectiveCamera(65,1,0.12,18500);
    visibilityByCamera.set(this.foot,navigation.blocksSight);
    this.air.up.set(0,0,1);
    this.foot.up.set(0,0,1);
    this.keys = new Set();
    this.taps = new Set();
    this.timing = 0;
    this.controls = new OrbitControls(this.air,canvas);
    this.controls.minDistance = 24;
    this.controls.maxDistance = 2800;
    this.controls.minPolarAngle = 0.018;
    this.controls.maxPolarAngle = 1.51;
    this.controls.rotateSpeed = 0.55;
    this.controls.panSpeed = 0.68;
    this.controls.screenSpacePanning = false;
    this.controls.zoomSpeed = 0.78;
    this.controls.maxTargetRadius = 950;
    this.controls.cursor.copy(OVERVIEW_TARGET);
    this.controls.addEventListener('change', () => {
      if (!this.programmatic) this.invalidate();
    });
    this.controls.addEventListener('start', () => {
      if (this.mode === 'orbit') this.interact();
    });
    this.apply(overviewPose(1));
    this.home = true;
    this.bindPointer();
  }

  get camera() { return this.mode === 'fly' ? this.drone : this.mode === 'walk' ? this.foot : this.air; }

  resize(width,height) {
    this.aspect = width / height;
    for (const camera of [this.air,this.foot,this.drone]) {
      camera.aspect = this.aspect;
      camera.updateProjectionMatrix();
    }
    this.frameFoot();
    if (this.mode === 'orbit' && this.home) {
      const target = overviewPose(this.aspect,this.topView);
      if (this.motion) this.motion.to = target;
      else this.apply(target);
    } else if (this.mode === 'orbit' && this.observing && this.observationPlace) {
      const target = observationPose(this.observationPlace,this.aspect);
      if (this.motion) this.motion.to = target;
      else this.apply(target);
    }
    this.invalidate();
  }

  bindPointer() {
    const canvas = this.canvas;
    canvas.addEventListener('pointerdown',(event) => {
      if (this.mode === 'orbit' || this.drag || (event.pointerType==='mouse' && event.button!==0)) return;
      this.drag = { id:event.pointerId, x:event.clientX, y:event.clientY };
      canvas.setPointerCapture(event.pointerId);
      canvas.focus({ preventScroll:true });
      this.interact();
    });
    canvas.addEventListener('pointermove',(event) => {
      if (this.drag?.id !== event.pointerId || this.mode === 'orbit') return;
      const dx = event.clientX-this.drag.x, dy = event.clientY-this.drag.y;
      this.drag.x = event.clientX; this.drag.y = event.clientY;
      if (this.mode==='fly') this.turnFlight(-dx*.0044,dy*.0041);
      else {
        this.yaw -= dx*.0044;
        this.pitch = clamp(this.pitch+dy*.0041,-1.23,1.23);
        this.updateWalkPose();
      }
      this.invalidate();
    });
    for (const event of ['pointerup','pointercancel','lostpointercapture']) {
      canvas.addEventListener(event,({pointerId}) => {
        if (this.drag?.id===pointerId) this.drag = null;
      });
    }
    canvas.addEventListener('contextmenu',(event) => event.preventDefault());
  }

  interact() {
    this.leaveQaPose();
    this.motion = null;
    this.home = false;
    this.onInteract();
  }

  setOrbitPolarLimits(qa=false) {
    this.controls.minPolarAngle = qa ? .0001 : .018;
    this.controls.maxPolarAngle = qa ? Math.PI - .0001 : 1.51;
  }

  leaveQaPose() {
    if (!this.qaActive) return;
    this.qaActive = false;
    this.setOrbitPolarLimits(false);
    if (this.mode === 'orbit') this.controls.enabled = true;
  }

  clearKeys() {
    this.keys.clear();
    this.taps.clear();
    this.timing = 0;
    if (this.drag) {
      const {id} = this.drag;
      this.drag = null;
      if (this.canvas.hasPointerCapture(id)) this.canvas.releasePointerCapture(id);
    }
  }

  frameFoot() {
    this.foot.near = this.room ? .032 : .12;
    this.foot.far = this.room ? 155 : 18500;
    this.foot.fov = this.room ? this.room.cameraFov + (this.aspect < .85 ? 9 : 2) : (this.aspect < .85 ? 69 : 62);
    this.foot.updateProjectionMatrix();
  }

  key(code, pressed, touch=false, repeat=false) {
    const codes = this.mode==='fly' ? FLIGHT_CODES : this.mode==='walk' ? WALK_CODES : null;
    if (!codes?.has(code)) return false;
    const set = touch ? this.taps : this.keys;
    if (!pressed) set.delete(code);
    else if (!repeat) {
      if (!this.keys.size && !this.taps.size) this.timing = 0;
      set.add(code);
      this.invalidate();
    }
    return true;
  }

  placePose(place) {
    const [x,y,z] = place.anchor;
    const target = new Vector3(x,y,Math.min(16,z*.45));
    let distance = closeDistances[place.id] ?? (118+z*2);
    let yaw = 2.72, pitch = place.category==='sport' ? .69 : .49;
    const source = this.views.get(viewNames[place.id]);
    if (source) {
      const [ex,ey,ez] = source.eye;
      const [tx,ty,tz] = source.target;
      yaw = Math.atan2(ex-tx,ey-ty);
      pitch = clamp(Math.atan2(ez-tz,Math.hypot(ex-tx,ey-ty))+.09,.28,.73);
    }
    if (place.id==='island') pitch = .31;
    if (place.id==='shiliuzi') { yaw=1.67; pitch=.139; target.z=5.6; }
    if (place.id==='auditorium') { yaw=1.97; pitch=.23; target.z=6.2; }
    if (place.id==='northeast') { yaw=1.32; pitch=.195; target.z=3.3; }
    if (place.id==='chunhui') { yaw=.16; pitch=.59; target.z=4.9; }
    if (place.id==='lake') pitch = .40;
    if (place.id==='gate') pitch = .26;
    if (this.aspect < .95) distance *= 1.16;
    return {target,yaw,pitch,distance,fov:this.aspect<.85 ? 53 : 46};
  }

  apply({target,yaw,pitch,distance,fov}) {
    this.programmatic = true;
    this.air.fov = fov;
    this.air.near = Math.max(.28,distance*.028);
    this.air.updateProjectionMatrix();
    this.controls.target.copy(target);
    this.air.position.copy(target).addScaledVector(direction(yaw,pitch),distance);
    this.controls.update();
    this.programmatic = false;
  }

  setQaPose({x,y,z=1.65,yaw=0,pitch=0,hfov=100,look=80}) {
    if (this.room) return false;
    const yawRad = yaw * Math.PI / 180, pitchRad = pitch * Math.PI / 180;
    const eye = new Vector3(x,y,z);
    const target = eye.clone().addScaledVector(direction(yawRad,pitchRad),clamp(look,24,2800));
    const vertical = 2*Math.atan(Math.tan(clamp(hfov,30,120)*Math.PI/360)/this.aspect)*180/Math.PI;
    this.mode = 'orbit';
    this.controls.enabled = false;
    this.clearKeys();
    this.motion = null;
    this.home = false;
    this.observing = false;
    this.observationPlace = null;
    this.qaActive = true;
    this.setOrbitPolarLimits(true);
    this.apply(orbitPose(target,eye,clamp(vertical,20,110)));
    this.air.position.copy(eye);
    this.controls.target.copy(target);
    this.air.up.set(0,0,1);
    this.air.lookAt(target);
    this.air.near = .15;
    this.air.updateProjectionMatrix();
    this.air.updateMatrixWorld();
    this.invalidate();
    return true;
  }

  fly(to, animate=true) {
    this.leaveQaPose();
    if (this.mode==='fly') this.leaveFlight();
    this.mode = 'orbit';
    this.controls.enabled = true;
    this.clearKeys();
    const from = orbitPose(this.controls.target,this.air.position,this.air.fov);
    const distance = from.target.distanceTo(to.target);
    const duration = Math.min(2000,1130+distance*1.35);
    if (animate && !this.reduced.matches) this.motion = {from,to,start:performance.now(),duration};
    else {
      this.motion = null;
      this.apply(to);
    }
    this.invalidate();
  }

  reset(top=false,animate=true) {
    this.observing = false;
    this.observationPlace = null;
    this.home = true;
    this.topView = top;
    this.fly(overviewPose(this.aspect,top),animate);
  }

  observe(place,animate=true) {
    if (!place || this.room) return;
    if (this.mode==='fly') this.leaveFlight();
    else if (this.mode==='walk') this.leaveWalk();
    this.observing = true;
    this.observationPlace = place;
    this.home = false;
    this.fly(observationPose(place,this.aspect),animate);
  }

  resetObservation(animate=true) {
    this.observing = false;
    this.observationPlace = null;
    this.reset(false,animate);
  }

  focus(place,animate=true) {
    this.home = false;
    if (place.eyeLevel) this.enterWalk(place);
    else this.fly(this.placePose(place),animate);
  }

  leaveWalk() {
    this.leaveQaPose();
    this.mode = 'orbit';
    this.controls.enabled = true;
    this.clearKeys();
    this.invalidate();
  }

  enterFlight(place) {
    if (this.room) return;
    this.leaveQaPose();
    const eye = this.drone.position;
    const target = this.controls.target;
    const inside = p => insidePolygon(p.x,p.y,this.boundary);
    if (place) {
      const [x,y,z] = place.anchor;
      // Approach perimeter landmarks from the campus side.
      const offset = new Vector3(344-x,171-y,0).normalize().multiplyScalar(106);
      eye.set(x,y,84).add(offset);
      if (!inside(eye)) eye.set(x,y,84);
      this.heading = Math.atan2(x-eye.x,y-eye.y);
      this.tilt = -Math.atan2(eye.z-z*.45,Math.hypot(x-eye.x,y-eye.y));
    } else if (this.mode==='walk') {
      eye.set(this.position.x,this.position.y,MIN_Z);
      this.heading = this.yaw;
      this.tilt = -.48;
    } else if (!this.home && inside(this.air.position)) {
      eye.copy(this.air.position);
      eye.z = clamp(eye.z,MIN_Z,MAX_Z);
      this.heading = Math.atan2(target.x-eye.x,target.y-eye.y);
      this.tilt = -Math.atan2(eye.z-target.z,Math.hypot(target.x-eye.x,target.y-eye.y));
    } else if (!this.home && inside(target)) {
      return this.enterFlight({anchor:target.toArray()});
    } else {
      eye.set(485,-151,225);
      this.heading = -.38;
      this.tilt = -.61;
    }
    this.clearKeys();
    this.home = false;
    this.motion = null;
    this.mode = 'fly';
    this.controls.enabled = false;
    this.turnFlight(0,0);
    this.invalidate();
  }

  turnFlight(yaw,pitch) {
    this.heading += yaw;
    this.tilt = clamp(this.tilt+pitch,-1.51,1.23);
    this.drone.lookAt(direction(this.heading,this.tilt).add(this.drone.position));
  }

  leaveFlight() {
    this.leaveQaPose();
    const eye = this.drone.position;
    const pitch = clamp(-this.tilt,.18,1.5);
    const distance = eye.z/Math.sin(pitch);
    const target = direction(this.heading,-pitch).multiplyScalar(distance).add(eye);
    this.apply(orbitPose(target,eye,this.drone.fov));
    this.leaveWalk();
  }

  enterWalk(place, restore=false) {
    this.leaveQaPose();
    this.motion = null;
    this.mode = 'walk';
    this.controls.enabled = false;
    this.clearKeys();
    if (place.eyeLevel) {
      this.home = false;
      this.apply(this.placePose(place));
    }
    if (!restore || !this.position || this.walkId!==place.id) {
      this.position = {...place.start};
      const [x,y] = place.anchor;
      const dx = x-this.position.x, dy = y-this.position.y;
      this.yaw = place.walkingView?.yaw ?? (Math.hypot(dx,dy)>3 ? Math.atan2(dx,dy) : .05);
      this.pitch = place.walkingView?.pitch ?? .025;
      this.walkId = place.id;
    }
    this.eyeZ = this.position.z + WALK_EYE_HEIGHT;
    this.updateWalkPose();
    this.invalidate();
  }

  enterRoom(room) {
    if (this.room) return;
    this.leaveQaPose();
    this.beforeRoom = {
      mode:this.mode, navigation:this.navigation, position:this.position, eyeZ:this.eyeZ,
      yaw:this.yaw, pitch:this.pitch, walkId:this.walkId,
    };
    this.motion = null;
    this.clearKeys();
    this.room = room;
    this.mode = 'walk';
    this.controls.enabled = false;
    this.navigation = room.nav;
    this.frameFoot();
    this.resetRoomCamera();
  }

  resetRoomCamera() {
    if (!this.room) return;
    const {spawn:[x,y,z],look:[tx,ty,tz]} = this.room.meta;
    this.clearKeys();
    this.position = {x,y,z};
    this.eyeZ = z+ROOM_EYE_HEIGHT;
    this.yaw = Math.atan2(tx-x,ty-y);
    this.pitch = clamp(Math.atan2(tz-this.eyeZ,Math.hypot(tx-x,ty-y)),-1.23,1.23);
    this.updateWalkPose();
    this.invalidate();
  }

  exitRoom() {
    if (!this.room) return;
    this.leaveQaPose();
    this.clearKeys();
    this.room = null;
    Object.assign(this,this.beforeRoom);
    this.beforeRoom = null;
    this.controls.enabled = this.mode==='orbit';
    this.frameFoot();
    if (this.mode==='walk') this.updateWalkPose();
    this.invalidate();
  }

  updateWalkPose() {
    const {x,y} = this.position;
    this.foot.position.set(x,y,this.eyeZ);
    this.foot.lookAt(direction(this.yaw,this.pitch).add(this.foot.position));
  }

  zoom(factor) {
    if (this.mode!=='orbit') return;
    this.interact();
    const pose = orbitPose(this.controls.target,this.air.position,this.air.fov);
    pose.distance = clamp(pose.distance/factor,this.controls.minDistance,this.controls.maxDistance);
    this.apply(pose);
    this.invalidate();
  }

  keyboardOrbit(code,shift) {
    const moves = {ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,1],ArrowDown:[0,-1]};
    const move = moves[code];
    if (!move || this.mode!=='orbit') return false;
    this.interact();
    const pose = orbitPose(this.controls.target,this.air.position,this.air.fov);
    const [x,y] = move;
    if (shift) {
      const scale = pose.distance*.058;
      pose.target.addScaledVector(new Vector3().setFromMatrixColumn(this.air.matrixWorld,0),x*scale);
      const forward = this.air.position.clone().sub(pose.target).setZ(0).normalize();
      pose.target.addScaledVector(forward,-y*scale);
    } else {
      pose.yaw -= x*.087;
      pose.pitch = clamp(pose.pitch+y*.074,.066,1.552);
    }
    this.apply(pose);
    this.invalidate();
    return true;
  }

  update(now,tourElapsed) {
    if (this.mode==='orbit') {
      if (this.motion) {
        const {from,to,start,duration} = this.motion;
        const t = clamp((tourElapsed ?? now-start)/duration,0,1);
        this.apply(interpolateOrbit(from,to,t));
        if (t===1) this.motion = null;
        return t < 1;
      }
      const near = Math.max(.28,this.air.position.distanceTo(this.controls.target)*.028);
      if (Math.abs(this.air.near-near)>.01) {
        this.air.near = near;
        this.air.updateProjectionMatrix();
      }
      return false;
    }
    const held = (key) => Number(this.keys.has(key)||this.taps.has(key));
    const x = held('KeyD')-held('KeyA'), y = held('KeyW')-held('KeyS');
    const turn = held('ArrowRight')-held('ArrowLeft'), tilt = held('ArrowUp')-held('ArrowDown');
    const dt = this.timing ? Math.min(.061,(now-this.timing)/1000) : .015;
    this.timing = now;
    if (this.mode==='fly') {
      const z = held('KeyE')-held('KeyQ');
      if (turn || tilt) this.turnFlight(turn*dt*1.36,tilt*dt*.90);
      if (x || y || z) {
        const p = this.drone.position;
        const distance = dt*(held('ShiftLeft')||held('ShiftRight') ? 115 : 38)/Math.hypot(x,y,z);
        const c = Math.cos(this.heading), s = Math.sin(this.heading);
        const nx = p.x+(s*y+c*x)*distance, ny = p.y+(c*y-s*x)*distance;
        // Slide along a boundary instead of trapping both horizontal axes.
        if (insidePolygon(nx,ny,this.boundary)) p.set(nx,ny,p.z);
        else if (insidePolygon(nx,p.y,this.boundary)) p.x = nx;
        else if (insidePolygon(p.x,ny,this.boundary)) p.y = ny;
        p.z = clamp(p.z+z*distance,MIN_Z,MAX_Z);
      }
      return Boolean(x||y||z||turn||tilt);
    }
    if (turn || tilt) {
      this.yaw += turn*dt*1.36;
      this.pitch = clamp(this.pitch+tilt*dt*.90,-1.23,1.23);
    }
    if (x || y) {
      const sprint = held('ShiftLeft')||held('ShiftRight');
      const speed = this.room ? (sprint ? 3.1 : 2.0) : (sprint ? 10.5 : 5.6);
      const distance = dt*speed/Math.hypot(x,y);
      const dx = Math.sin(this.yaw)*y + Math.cos(this.yaw)*x;
      const dy = Math.cos(this.yaw)*y - Math.sin(this.yaw)*x;
      this.position = this.navigation.advance(this.position,dx*distance,dy*distance);
    }
    const desired = this.position.z+(this.room ? ROOM_EYE_HEIGHT : WALK_EYE_HEIGHT);
    const settling = Math.abs(this.eyeZ-desired)>.004;
    this.eyeZ = settling ? lerp(this.eyeZ,desired,Math.min(1,dt*16)) : desired;
    this.updateWalkPose();
    return Boolean(x||y||turn||tilt||settling);
  }

  mapPoint() {
    if (this.mode==='fly') return [this.drone.position.x,this.drone.position.y,this.heading];
    if (this.mode==='walk') return [this.position.x,this.position.y,this.yaw];
    const {x,y} = this.controls.target;
    return [x,y,Math.atan2(x-this.air.position.x,y-this.air.position.y)];
  }

  distance() {
    if (this.mode==='fly') return this.drone.position.z/Math.max(.48,-Math.sin(this.tilt));
    return this.mode==='walk' ? 0 : this.air.position.distanceTo(this.controls.target);
  }
}
