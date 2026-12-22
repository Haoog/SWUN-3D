import {
  BoxGeometry, CylinderGeometry, Group, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial,
  SphereGeometry,
  Quaternion, Vector3,
} from 'three';

// These details are intentionally small and shared. They sit on top of the
// exported campus geometry so the public web build gains readable scale cues
// without turning every roof or curb into a separate draw call.
const Z_AXIS = new Vector3(0, 0, 1);

const materials = {
  curb: new MeshStandardMaterial({color:'#9c9b92', roughness:.92, metalness:0}),
  roof: new MeshStandardMaterial({color:'#6f7674', roughness:.84, metalness:.05}),
  vent: new MeshStandardMaterial({color:'#394345', roughness:.78, metalness:.12}),
  facade: new MeshStandardMaterial({color:'#8e9896', roughness:.76, metalness:.08}),
  facadeBand: new MeshStandardMaterial({color:'#a5a49a', roughness:.88, metalness:0}),
  canopy: new MeshStandardMaterial({color:'#c9c7bb', roughness:.88, metalness:.02}),
  support: new MeshStandardMaterial({color:'#565e5d', roughness:.72, metalness:.12}),
};

const understoryMaterials = [
  new MeshStandardMaterial({color:'#466e42', roughness:.96}),
  new MeshStandardMaterial({color:'#5a7d48', roughness:.96}),
  new MeshStandardMaterial({color:'#6b864d', roughness:.96}),
];

const hash = (text) => {
  let value = 2166136261;
  for (let i = 0; i < text.length; i++) value = Math.imul(value ^ text.charCodeAt(i), 16777619);
  return (value >>> 0) / 4294967296;
};

function localPoint(x, y, angle, u, v, z) {
  const c = Math.cos(angle), s = Math.sin(angle);
  return [x + u * c - v * s, y + u * s + v * c, z];
}

function instances(geometry, material, rows, {castShadow = false} = {}) {
  if (!rows.length) return null;
  const mesh = new InstancedMesh(geometry, material, rows.length);
  const matrix = new Matrix4();
  const position = new Vector3();
  const scale = new Vector3();
  const quaternion = new Quaternion();
  rows.forEach((row, index) => {
    position.set(...row.position);
    quaternion.setFromAxisAngle(Z_AXIS, row.angle ?? 0);
    scale.set(...row.size);
    mesh.setMatrixAt(index, matrix.compose(position, quaternion, scale));
  });
  mesh.instanceMatrix.needsUpdate = true;
  mesh.computeBoundingBox();
  mesh.computeBoundingSphere();
  mesh.castShadow = castShadow;
  mesh.receiveShadow = true;
  return mesh;
}

function addEntryCanopy(group, x, y, width, depth, angle, height) {
  const point = localPoint(x, y, angle, 0, -depth / 2 - .62, height);
  const canopy = new Mesh(new BoxGeometry(Math.min(11.5, Math.max(4.4, width * .24)), 1.25, .16), materials.canopy);
  canopy.position.set(...point);
  canopy.rotation.z = angle;
  canopy.castShadow = true;
  canopy.receiveShadow = true;
  group.add(canopy);
  const supportHeight = Math.max(1.8, height - .15);
  for (const u of [-Math.min(4.2, width * .09), Math.min(4.2, width * .09)]) {
    const postPoint = localPoint(x, y, angle, u, -depth / 2 - .07, supportHeight / 2);
    const post = new Mesh(new CylinderGeometry(.045, .06, supportHeight, 6), materials.support);
    post.position.set(...postPoint);
    post.castShadow = true;
    group.add(post);
  }
}

export function createRealismDetails(scene, atlas, {compact=false} = {}) {
  const group = new Group();
  group.name = '现实感精修细节';

  const curbs = [];
  for (const path of atlas.paths ?? []) {
    const [[x0, y0], [x1, y1], width] = path;
    const length = Math.hypot(x1 - x0, y1 - y0);
    if (!Number.isFinite(width) || width < 6.2 || length < 16) continue;
    const angle = Math.atan2(y1 - y0, x1 - x0);
    const nx = -Math.sin(angle), ny = Math.cos(angle);
    const offset = width / 2 + .52;
    const z = .095;
    for (const side of [-1, 1]) {
      curbs.push({
        position: [(x0 + x1) / 2 + nx * offset * side, (y0 + y1) / 2 + ny * offset * side, z],
        angle,
        size: [length, .16, .14],
      });
    }
  }
  const curbMesh = instances(new BoxGeometry(1, 1, 1), materials.curb, curbs);
  if (curbMesh) group.add(curbMesh);

  const equipment = [];
  const vents = [];
  const facadeUnits = [];
  const facadeBands = [];
  const understory = [[], [], []];
  const entryCanopies = new Set(['南大门', '智远楼', '图书馆北馆', '图书馆南馆与钟塔', '新星剧场',
    '南区行政楼', '北区行政楼', '明德楼 · 西翼', '慧智楼 · 西翼']);
  for (const row of atlas.occluders ?? []) {
    const [x, y, width, depth, angle, , top, name] = row;
    if (!Number.isFinite(top) || top < 12 || width < 28 || depth < 12) continue;
    if (/田径场|篮球场|网球场|足球场|体育馆|风雨球场|宿舍|住宅/.test(name)) continue;
    const seed = hash(name);
    const u = (seed - .5) * width * .46;
    const v = (hash(`${name}-v`) - .5) * depth * .34;
    const equipmentStyle = Math.floor(hash(`${name}-roof-style`) * 3);
    const roofSize = Math.min(2.8, Math.max(1.05, width * (.016 + equipmentStyle * .002)));
    const roofAngle = angle + (hash(`${name}-roof-angle`) - .5) * .18;
    const point = localPoint(x, y, roofAngle, u, v, top + .31);
    const equipmentSize = equipmentStyle === 0
      ? [roofSize, roofSize * .58, .5]
      : equipmentStyle === 1
        ? [roofSize * .72, roofSize * .92, .43]
        : [roofSize * .86, roofSize * .52, .72];
    equipment.push({position:point, angle:roofAngle, size:equipmentSize});
    if (!compact && equipmentStyle === 2) {
      const auxiliaryPoint = localPoint(x, y, roofAngle, u - roofSize * .62, v + roofSize * .5, top + .2);
      equipment.push({position:auxiliaryPoint, angle:roofAngle + .28, size:[roofSize * .42, roofSize * .34, .3]});
    }
    const ventPoint = localPoint(x, y, roofAngle, u + roofSize * .6, v + (equipmentStyle === 1 ? roofSize * .35 : 0), top + .61);
    vents.push({position:ventPoint, angle:roofAngle, size:[.16 + equipmentStyle * .035, roofSize * (.25 + equipmentStyle * .08), .42 + equipmentStyle * .12]});
    if (width>38 && depth>16 && top>14) {
      const frontZ = Math.min(top*.34, 8.1);
      const frontU = (hash(`${name}-ac`)-.5)*width*.58;
      const frontPoint = localPoint(x, y, angle, frontU, -depth/2-.16, frontZ);
      facadeUnits.push({position:frontPoint, angle, size:[.72,.18,.42]});
      if (top>22) {
        const upperPoint = localPoint(x, y, angle, -frontU*.55, -depth/2-.16, Math.min(top*.61, 14.2));
        facadeUnits.push({position:upperPoint, angle, size:[.62,.16,.36]});
      }
      const floorCount = Math.min(compact ? 3 : 4, Math.max(1, Math.floor((top - 3.2) / 3.25)));
      for (let floor=1; floor<=floorCount; floor++) {
        const z = 3.05 + floor * 3.18;
        if (z > top - .52) break;
        const inset = .72 + hash(`${name}-band-${floor}`) * .11;
        facadeBands.push({
          position: localPoint(x, y, angle, 0, -depth / 2 - .045, z),
          angle,
          size: [width * inset, .11, .075],
        });
        if (!compact && width > 58 && floor % 2 === 0) {
          facadeBands.push({
            position: localPoint(x, y, angle, 0, depth / 2 + .045, z + .035),
            angle,
            size: [width * .62, .09, .06],
          });
        }
      }
    }
    if (entryCanopies.has(name)) addEntryCanopy(group, x, y, width, depth, angle, Math.min(4.6, top * .18 + 1.1));
  }
  const equipmentMesh = instances(new BoxGeometry(1, 1, 1), materials.roof, equipment);
  const ventMesh = instances(new BoxGeometry(1, 1, 1), materials.vent, vents);
  const facadeMesh = instances(new BoxGeometry(1, 1, 1), materials.facade, facadeUnits);
  const facadeBandMesh = instances(new BoxGeometry(1, 1, 1), materials.facadeBand, facadeBands);
  if (equipmentMesh) group.add(equipmentMesh);
  if (ventMesh) group.add(ventMesh);
  if (facadeMesh) group.add(facadeMesh);
  if (facadeBandMesh) group.add(facadeBandMesh);

  for (const [index, [x, y, scale]] of (atlas.trees ?? []).entries()) {
    if (index % (compact ? 11 : 8) !== 0 || !Number.isFinite(x) || !Number.isFinite(y)) continue;
    if (x<250 || x>420 || y<-120 || y>80) continue;
    const treeSeed = hash(`${x}-${y}-${index}`);
    const radius = .3 + Math.min(.38, Math.max(0, scale||0)*.24);
    const materialIndex = Math.floor(treeSeed*understoryMaterials.length);
    understory[materialIndex].push({
      position:[x + (treeSeed-.5)*1.8,y + (hash(`${x}-${y}-v`)-.5)*1.8,.22],
      size:[radius*(1.05 + treeSeed*.42),radius*(.82 + treeSeed*.25),.48 + radius*(.55 + treeSeed*.28)],
    });
    if (!compact && treeSeed > .46) {
      const companionSeed = hash(`${x}-${y}-companion`);
      understory[(materialIndex + 1) % understoryMaterials.length].push({
        position:[x + (companionSeed-.5)*2.15,y + (hash(`${x}-${y}-companion-v`)-.5)*2.1,.18],
        size:[radius*.72,radius*.58,.34 + radius*.48],
      });
    }
  }
  const shrubGeometry = new SphereGeometry(1, 7, 4);
  for (const [index, rows] of understory.entries()) {
    const shrubs = instances(shrubGeometry, understoryMaterials[index], rows);
    if (shrubs) group.add(shrubs);
  }

  scene.add(group);
  return group;
}
