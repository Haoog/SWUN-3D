import {
  BoxGeometry, CylinderGeometry, Group, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial,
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
  canopy: new MeshStandardMaterial({color:'#c9c7bb', roughness:.88, metalness:.02}),
  support: new MeshStandardMaterial({color:'#565e5d', roughness:.72, metalness:.12}),
};

const hash = (text) => {
  let value = 2166136261;
  for (let i = 0; i < text.length; i++) value = Math.imul(value ^ text.charCodeAt(i), 16777619);
  return (value >>> 0) / 4294967296;
};

function localPoint(x, y, angle, u, v, z) {
  const c = Math.cos(angle), s = Math.sin(angle);
  return [x + u * c - v * s, y + u * s + v * c, z];
}

function instances(geometry, material, rows) {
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
  mesh.castShadow = true;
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

export function createRealismDetails(scene, atlas) {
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
  const entryCanopies = new Set(['南大门', '智远楼', '图书馆北馆', '图书馆南馆与钟塔', '新星剧场',
    '南区行政楼', '北区行政楼', '明德楼 · 西翼', '慧智楼 · 西翼']);
  for (const row of atlas.occluders ?? []) {
    const [x, y, width, depth, angle, , top, name] = row;
    if (!Number.isFinite(top) || top < 12 || width < 28 || depth < 12) continue;
    if (/田径场|篮球场|网球场|足球场|体育馆|风雨球场|宿舍|住宅/.test(name)) continue;
    const seed = hash(name);
    const u = (seed - .5) * width * .46;
    const v = (hash(`${name}-v`) - .5) * depth * .34;
    const point = localPoint(x, y, angle, u, v, top + .36);
    const roofSize = Math.min(2.6, Math.max(1.2, width * .018));
    equipment.push({position:point, angle, size:[roofSize, roofSize * .58, .55]});
    const ventPoint = localPoint(x, y, angle, u + roofSize * .6, v, top + .72);
    vents.push({position:ventPoint, angle, size:[.18, roofSize * .36, .55]});
    if (entryCanopies.has(name)) addEntryCanopy(group, x, y, width, depth, angle, Math.min(4.6, top * .18 + 1.1));
  }
  const equipmentMesh = instances(new BoxGeometry(1, 1, 1), materials.roof, equipment);
  const ventMesh = instances(new BoxGeometry(1, 1, 1), materials.vent, vents);
  if (equipmentMesh) group.add(equipmentMesh);
  if (ventMesh) group.add(ventMesh);

  scene.add(group);
  return group;
}
