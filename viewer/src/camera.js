import { MathUtils, MOUSE, OrthographicCamera, PerspectiveCamera, TOUCH, Vector3 } from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const UP = new Vector3(0, 0, 1);
const DEFAULT_DIRECTION = new Vector3(-0.66, -0.83, 0.77).normalize();
const LOW_ELEVATION = -0.34;
const HIGH_ELEVATION = 1.55;
const { clamp, degToRad, lerp } = MathUtils;

function directionAngles(direction) {
  return {
    azimuth: Math.atan2(direction.x, direction.y),
    elevation: clamp(Math.asin(clamp(direction.z, -1, 1)), LOW_ELEVATION, HIGH_ELEVATION),
  };
}

function directionFrom({ azimuth, elevation }) {
  const horizontal = Math.cos(elevation);
  return new Vector3(horizontal * Math.sin(azimuth), horizontal * Math.cos(azimuth),
    Math.sin(elevation));
}

function viewCorners(bounds) {
  const { min, max } = bounds;
  const corners = [];
  for (const x of [min.x, max.x]) {
    for (const y of [min.y, max.y]) {
      for (const z of [min.z, max.z]) corners.push(new Vector3(x, y, z));
    }
  }
  return corners;
}

function frustumDistance(span, fov) {
  return span / (2 * Math.tan(degToRad(fov / 2)));
}

function visibleSpan(distance, fov) {
  return distance * 2 * Math.tan(degToRad(fov / 2));
}

export class CampusCamera {
  constructor(canvas, bounds, invalidate) {
    this.center = bounds.getCenter(new Vector3());
    this.sceneSize = Math.max(bounds.getSize(new Vector3()).length(), 40);
    this.corners = viewCorners(bounds);
    this.invalidate = invalidate;
    this.aspect = 1;
    this.orthographic = new OrthographicCamera();
    this.perspective = new PerspectiveCamera();
    this.orthographic.up.copy(UP);
    this.perspective.up.copy(UP);
    this.orthographic.position.copy(this.center)
      .addScaledVector(DEFAULT_DIRECTION, this.sceneSize * 1.25);
    this.camera = this.orthographic;

    this.controls = new OrbitControls(this.camera, canvas);
    this.controls.cursor.copy(this.center);
    this.controls.target.copy(this.center);
    this.controls.minDistance = 2.5;
    this.controls.maxDistance = this.sceneSize * 36;
    this.controls.maxTargetRadius = this.sceneSize * 1.65;
    this.controls.minPolarAngle = Math.PI / 2 - HIGH_ELEVATION;
    this.controls.maxPolarAngle = Math.PI / 2 - LOW_ELEVATION;
    this.controls.minZoom = 0.42;
    this.controls.maxZoom = 32;
    this.controls.zoomSpeed = 0.78;
    this.controls.rotateSpeed = 0.59;
    this.controls.panSpeed = 0.82;
    this.controls.enableDamping = false;
    this.controls.addEventListener('change', () => {
      if (this.updating) return;
      this.modified = true;
      this.invalidate();
    });
  }

  resize(width, height) {
    this.aspect = width / height;
    this.perspective.aspect = this.aspect;
    this.perspective.updateProjectionMatrix();
    this.frameOrtho(this.orthographic.top - this.orthographic.bottom);
    if (this.motion && this.selection.isOverview) {
      this.motion.to = this.destination();
    } else if (this.selection?.isOverview && !this.modified) {
      this.apply(this.destination(), true);
    }
  }

  destination() {
    const { view, isOverview } = this.selection;
    const target = new Vector3().fromArray(view.target);
    const offset = new Vector3().fromArray(view.eye).sub(target);
    const distance = offset.length();
    const direction = distance > 0.01 ? offset.normalize() : DEFAULT_DIRECTION;
    const angles = directionAngles(direction);
    if (!isOverview) {
      const fov = clamp(view.fov, 12, 100);
      return { target, ...angles, fov, span: visibleSpan(Math.max(3, distance), fov) };
    }

    target.copy(this.center);
    const forward = directionFrom(angles);
    const right = new Vector3().crossVectors(UP, forward).normalize();
    const screenUp = new Vector3().crossVectors(forward, right);
    let widest = 0;
    let tallest = 0;
    const relative = new Vector3();
    for (const corner of this.corners) {
      relative.copy(corner).sub(target);
      widest = Math.max(widest, Math.abs(relative.dot(right)));
      tallest = Math.max(tallest, Math.abs(relative.dot(screenUp)));
    }
    const span = Math.max(12, 2 * widest / (this.aspect * 0.84),
      2 * tallest / 0.77);
    return { target, ...angles, span, fov: 11 };
  }

  currentPose() {
    const target = this.controls.target.clone();
    const offset = this.camera.position.clone().sub(target);
    const distance = offset.length();
    const angles = directionAngles(distance > 0 ? offset.normalize() : DEFAULT_DIRECTION);
    if (this.camera.isOrthographicCamera) {
      const span = (this.camera.top - this.camera.bottom) / this.camera.zoom;
      return { target, ...angles, span, fov: 11 };
    }
    return { target, ...angles, span: visibleSpan(distance, this.camera.fov), fov: this.camera.fov };
  }

  select(view, isOverview, animate) {
    this.selection = { view, isOverview };
    this.modified = false;
    const to = this.destination();
    if (!animate) {
      this.motion = null;
      this.apply(to, isOverview);
    } else {
      this.motion = { from: this.currentPose(), to, start: performance.now(), duration: 640 };
    }
    this.invalidate();
  }

  interrupt() {
    if (!this.motion) return;
    this.motion = null;
    this.modified = true;
    this.invalidate();
  }

  update(now) {
    if (!this.motion) return;
    const { from, to, start, duration } = this.motion;
    const linear = clamp((now - start) / duration, 0, 1);
    if (linear === 1) {
      this.motion = null;
      this.apply(to, this.selection.isOverview);
      return;
    }

    const smooth = linear * linear * (3 - 2 * linear);
    const turn = Math.atan2(Math.sin(to.azimuth - from.azimuth), Math.cos(to.azimuth - from.azimuth));
    this.apply({
      target: from.target.clone().lerp(to.target, smooth),
      azimuth: from.azimuth + turn * smooth,
      elevation: lerp(from.elevation, to.elevation, smooth),
      span: Math.exp(lerp(Math.log(from.span), Math.log(to.span), smooth)),
      fov: lerp(from.fov, to.fov, smooth),
    }, false);
    this.invalidate();
  }

  frameOrtho(span) {
    const half = span / 2;
    this.orthographic.left = -half * this.aspect;
    this.orthographic.right = half * this.aspect;
    this.orthographic.top = half;
    this.orthographic.bottom = -half;
    this.orthographic.updateProjectionMatrix();
  }

  apply(pose, orthographic) {
    const { target, span, fov } = pose;
    const camera = orthographic ? this.orthographic : this.perspective;
    const distance = orthographic ? this.sceneSize * 1.36 : frustumDistance(span, fov);
    this.camera = camera;
    this.controls.object = camera;
    if (orthographic) {
      camera.zoom = 1;
      camera.near = 0.5;
      camera.far = this.sceneSize * 4.0;
      this.frameOrtho(span);
    } else {
      camera.fov = fov;
      camera.updateProjectionMatrix();
    }

    this.updating = true;
    camera.position.copy(target).addScaledVector(directionFrom(pose), distance);
    this.controls.target.copy(target);
    this.controls.update();
    this.updating = false;
  }

  zoom(factor) {
    this.interrupt();
    const camera = this.camera;
    if (camera.isOrthographicCamera) {
      const { minZoom, maxZoom } = this.controls;
      camera.zoom = clamp(camera.zoom * factor, minZoom, maxZoom);
      camera.updateProjectionMatrix();
    } else {
      const offset = camera.position.clone().sub(this.controls.target);
      const { minDistance, maxDistance } = this.controls;
      offset.setLength(clamp(offset.length() / factor, minDistance, maxDistance));
      camera.position.copy(this.controls.target).add(offset);
    }
    this.controls.update();
    this.modified = true;
    this.invalidate();
  }

  keyboardMove(x, y, pan) {
    this.interrupt();
    const camera = this.camera;
    const target = this.controls.target;
    const offset = camera.position.clone().sub(target);
    if (pan) {
      const right = new Vector3().setFromMatrixColumn(camera.matrixWorld, 0);
      const vertical = new Vector3().setFromMatrixColumn(camera.matrixWorld, 1);
      const pose = this.currentPose();
      const delta = right.multiplyScalar(x * pose.span * 0.065)
        .addScaledVector(vertical, y * pose.span * 0.065);
      target.add(delta);
      camera.position.add(delta);
    } else {
      const distance = offset.length();
      const angles = directionAngles(offset.normalize());
      angles.azimuth -= x * 0.095;
      angles.elevation = clamp(angles.elevation + y * 0.075, LOW_ELEVATION, HIGH_ELEVATION);
      camera.position.copy(target).addScaledVector(directionFrom(angles), distance);
    }
    this.controls.update();
    this.modified = true;
    this.invalidate();
  }

  setDragMode(pan) {
    this.controls.mouseButtons.LEFT = pan ? MOUSE.PAN : MOUSE.ROTATE;
    this.controls.touches.ONE = pan ? TOUCH.PAN : TOUCH.ROTATE;
  }

  prepareFrame(fog) {
    const camera = this.camera;
    const displacement = camera.position.clone().sub(this.controls.target);
    const distance = displacement.length();
    if (camera.isPerspectiveCamera) {
      const near = Math.max(0.36, distance / 85);
      const far = Math.max(near + 100, distance + this.sceneSize * 3.25);
      if (camera.near !== near || camera.far !== far) {
        camera.near = near;
        camera.far = far;
        camera.updateProjectionMatrix();
      }
    }
    fog.near = distance + this.sceneSize * 0.072;
    fog.far = fog.near + this.sceneSize * 1.50;
    return Math.atan2(displacement.x, -displacement.y);
  }
}
