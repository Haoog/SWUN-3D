import {
  Color, DirectionalLight, HemisphereLight, PointLight, Scene, SpotLight,
} from 'three';
import { createModel } from '../../viewer/src/model.js';
import { createRoomNavigation } from './rooms.js';

function warmFixture(scene, position, target, intensity) {
  const light = new SpotLight('#ffe7c4',intensity,11,1.07,.82,2);
  light.position.set(...position);
  light.target.position.set(...target);
  scene.add(light,light.target);
}

export function createRoomScene(meta,data) {
  const {group} = createModel(data);
  data.meshes.length = 0;
  const scene = new Scene();
  scene.background = new Color('#b7d4e0');
  scene.add(group);
  const reading = meta.id==='reading';
  scene.add(new HemisphereLight('#deeaff','#b8a388',reading ? 1.55 : 1.39));

  const sunlight = new DirectionalLight('#fff0d6',reading ? 2.4 : 2.15);
  sunlight.position.set(...(reading ? [21,15,7.3] : [-20,7,6.4]));
  sunlight.target.position.set(0,-.3,.65);
  sunlight.castShadow = true;
  const shadow = sunlight.shadow;
  shadow.camera.left = -15;
  shadow.camera.right = 15;
  shadow.camera.top = 12;
  shadow.camera.bottom = -12;
  shadow.camera.near = .2;
  shadow.camera.far = 49;
  shadow.camera.up.set(0,0,1);
  shadow.camera.updateProjectionMatrix();
  shadow.mapSize.set(1536,1536);
  shadow.intensity = .73;
  shadow.radius = 1.7;
  shadow.bias = -.00013;
  shadow.normalBias = .025;
  scene.add(sunlight,sunlight.target);

  const windowFill = new PointLight('#d6e7ff',30,17,2);
  windowFill.position.set(...(reading ? [7.9,5.8,3.15] : [-6.8,1.8,3.8]));
  scene.add(windowFill);
  if (reading) {
    warmFixture(scene,[-4.7,-2.7,3.49],[-4.1,-2.0,.63],32);
    warmFixture(scene,[4.2,2.8,3.49],[4.0,2.4,.66],29);
    warmFixture(scene,[.2,-5.8,4.06],[.3,-3.0,.56],22);
  } else {
    warmFixture(scene,[.2,-6.6,4.44],[.0,-7.44,1.1],49);
    warmFixture(scene,[3.8,2.31,4.42],[3.6,2.1,1.72],30);
    warmFixture(scene,[-3.15,4.4,4.46],[-2.7,4.2,1.88],24);
  }

  return {
    meta,
    scene,
    cameraFov:data.views[0].fov,
    nav:createRoomNavigation(meta),
    exposure:reading ? 1.055 : 1.10,
    dispose() {
      const geometries = new Set();
      const materials = new Set();
      group.traverse((object) => {
        if (!object.isMesh) return;
        geometries.add(object.geometry);
        materials.add(object.material);
        if (object.isInstancedMesh) object.dispose();
      });
      for (const geometry of geometries) geometry.dispose();
      for (const material of materials) material.dispose();
      sunlight.dispose();
      scene.clear();
    },
  };
}
