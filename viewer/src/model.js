import {
  Box3, BufferAttribute, BufferGeometry, DoubleSide, Group, InstancedMesh,
  Matrix4, Mesh, MeshStandardMaterial, Quaternion, Vector3,
} from 'three';

const CELL_SIZE = 385;
const Z_AXIS = new Vector3(0, 0, 1);
const HOST_IS_LITTLE_ENDIAN = new Uint8Array(new Uint16Array([1]).buffer)[0] === 1;
const LINEAR_RGB16 = Uint16Array.from({ length: 256 }, (_, byte) => {
  const srgb = byte / 255;
  const linear = srgb <= 0.04045 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
  return Math.round(linear * 65535);
});

function base64Length(text) {
  if (typeof text !== 'string' || text.length % 4 === 1) return -1;
  const padding = text.endsWith('==') ? 2 : Number(text.endsWith('='));
  return Math.floor(text.length * 3 / 4) - padding;
}

export function validateScene(data) {
  if (!data || !Array.isArray(data.meshes) || !Array.isArray(data.views)
      || !data.views.length) {
    throw new Error('场景缺少模型或视图数据。');
  }
  let visible = false;
  data.meshes.forEach(({ name, p, c, t }, index) => {
    const positionBytes = base64Length(p);
    if (typeof name !== 'string' || positionBytes < 0 || positionBytes % 36 !== 0
        || base64Length(c) !== positionBytes / 12 || !Array.isArray(t)
        || t.some((row) => !Array.isArray(row) || row.length !== 7
          || !row.every(Number.isFinite))) {
      throw new Error(`第 ${index + 1} 个网格数据不完整。`);
    }
    visible ||= positionBytes > 0 && t.length > 0;
  });
  if (!visible) throw new Error('场景中没有可见的模型。');
  const isPoint = (value) => Array.isArray(value) && value.length === 3
    && value.every(Number.isFinite);
  for (const view of data.views) {
    if (!view || typeof view.name !== 'string' || !view.name.trim()
        || !isPoint(view.eye) || !isPoint(view.target)
        || !Number.isFinite(view.fov) || view.fov <= 0 || view.fov >= 180) {
      throw new Error('场景包含无效的视图数据。');
    }
  }
  return data;
}

function fromBase64(base64) {
  if (typeof Uint8Array.fromBase64 === 'function') return Uint8Array.fromBase64(base64);
  const decoded = atob(base64);
  const bytes = new Uint8Array(decoded.length);
  for (let i = 0; i < bytes.length; i++) bytes[i] = decoded.charCodeAt(i);
  return bytes;
}

export async function loadGzipJson(base64) {
  if (typeof DecompressionStream !== 'function') {
    throw new Error('当前浏览器无法解压场景，请用新版 Chrome、Safari 或 Firefox 打开。');
  }
  const bytes = fromBase64(base64);
  const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Response(stream).json();
}

export async function loadScene(base64) {
  return validateScene(await loadGzipJson(base64));
}

function fromFloat32(base64) {
  const bytes = fromBase64(base64);
  if (HOST_IS_LITTLE_ENDIAN && bytes.byteOffset % 4 === 0) {
    return new Float32Array(bytes.buffer, bytes.byteOffset, bytes.byteLength / 4);
  }
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  return Float32Array.from({ length: bytes.length / 4 }, (_, i) => view.getFloat32(i * 4, true));
}

function cellKey(x, y) {
  return `${Math.floor(x / CELL_SIZE)},${Math.floor(y / CELL_SIZE)}`;
}

function makeArrays(length, tagged = false) {
  return {
    surfaces: tagged ? new Uint8Array(length / 3) : null,
    positions: new Float32Array(length),
    colors: new Uint16Array(length),
    normals: new Int8Array(length),
  };
}

function writeTriangles(arrays, start, vertices, faceColors, transform, reverse = false, surfaceOf = null) {
  const [tx, ty, tz, angle, sx, sy, sz] = transform;
  const cosine = Math.cos(angle);
  const sine = Math.sin(angle);
  const { positions, colors, normals } = arrays;
  for (let i = 0, colorIndex = 0; i < vertices.length; i += 9, colorIndex += 3) {
    const first = start + i;
    if (arrays.surfaces && surfaceOf) {
      const tag = surfaceOf(faceColors[colorIndex], faceColors[colorIndex+1], faceColors[colorIndex+2]);
      const offset = first / 3;
      arrays.surfaces[offset] = arrays.surfaces[offset+1] = arrays.surfaces[offset+2] = tag;
    }
    for (let corner = 0; corner < 3; corner++) {
      const source = i + (reverse && corner > 0 ? 3 - corner : corner) * 3;
      const out = first + corner * 3;
      const x = vertices[source] * sx;
      const y = vertices[source + 1] * sy;
      positions[out] = tx + x * cosine - y * sine;
      positions[out + 1] = ty + x * sine + y * cosine;
      positions[out + 2] = tz + vertices[source + 2] * sz;
      colors[out] = LINEAR_RGB16[faceColors[colorIndex]];
      colors[out + 1] = LINEAR_RGB16[faceColors[colorIndex + 1]];
      colors[out + 2] = LINEAR_RGB16[faceColors[colorIndex + 2]];
    }
    const ax = positions[first + 3] - positions[first];
    const ay = positions[first + 4] - positions[first + 1];
    const az = positions[first + 5] - positions[first + 2];
    const bx = positions[first + 6] - positions[first];
    const by = positions[first + 7] - positions[first + 1];
    const bz = positions[first + 8] - positions[first + 2];
    const nx = ay * bz - az * by;
    const ny = az * bx - ax * bz;
    const nz = ax * by - ay * bx;
    const length = Math.sqrt(nx * nx + ny * ny + nz * nz);
    const factor = length > 0 ? 127 / length : 0;
    for (let out = first; out < first + 9; out += 3) {
      normals[out] = Math.round(nx * factor);
      normals[out + 1] = Math.round(ny * factor);
      normals[out + 2] = length > 0 ? Math.round(nz * factor) : 127;
    }
  }
}

function geometryFrom(arrays) {
  const geometry = new BufferGeometry();
  if (arrays.surfaces) geometry.setAttribute('surfaceType', new BufferAttribute(arrays.surfaces, 1));
  geometry.setAttribute('position', new BufferAttribute(arrays.positions, 3));
  geometry.setAttribute('color', new BufferAttribute(arrays.colors, 3, true));
  geometry.setAttribute('normal', new BufferAttribute(arrays.normals, 3, true));
  geometry.computeBoundingBox();
  const box = geometry.boundingBox;
  if (![...box.min, ...box.max].every(Number.isFinite)) {
    throw new Error('模型网格中有无法显示的坐标。');
  }
  geometry.computeBoundingSphere();
  return geometry;
}

function staticCell(vertices, transform, mode) {
  const [tx, ty, , angle, sx, sy] = transform;
  const x = vertices[0] * sx;
  const y = vertices[1] * sy;
  return `${mode}/${cellKey(tx + x * Math.cos(angle) - y * Math.sin(angle),
    ty + x * Math.sin(angle) + y * Math.cos(angle))}`;
}

export function shadowMode(name) {
  if (/水面|池面|湖水|游泳池水面|游泳池浅色池面/.test(name)) return 'none';
  if (/^苗圃_/.test(name)) return 'both';
  if (/体育馆|风雨球场|田径场|看台|图书馆|明德楼|慧智楼|博[识才学闻]楼|行政楼|报告厅|食堂|校医院|医院|后勤服务大厅|宿舍|住宅|敬文园|剧场|琴韵楼|心韵楼|神韵楼|舞韵楼|同辉堂|群言堂|智远楼|建筑学院|南大门|东北门|纪念门|桥亭|桥墩|民族团结碑|双鹰/.test(name)) return 'both';
  return 'receive';
}

function addMesh(group, mesh, bbox, mode = 'receive') {
  mesh.castShadow = mode === 'both';
  mesh.receiveShadow = mode !== 'none';
  group.add(mesh);
  bbox.union(mesh.isInstancedMesh ? mesh.boundingBox : mesh.geometry.boundingBox);
}

function addInstances(group, bounds, entry, vertices, colors, material, surfaceOf) {
  const buckets = new Map();
  const geometries = new Map();
  const matrix = new Matrix4();
  const position = new Vector3();
  const quaternion = new Quaternion();
  const scale = new Vector3();
  const splitByCell = entry.t.length >= 220;

  for (const transform of entry.t) {
    const [x, y, , , sx, sy, sz] = transform;
    // Bake reflections into vertex positions. Instance matrices use nonnegative scales.
    const signs = [sx < 0 ? -1 : 1, sy < 0 ? -1 : 1, sz < 0 ? -1 : 1];
    const signKey = signs.join(',');
    const key = splitByCell ? `${signKey}/${cellKey(x, y)}` : signKey;
    if (!buckets.has(key)) buckets.set(key, { signKey, signs, transforms: [] });
    buckets.get(key).transforms.push(transform);
  }
  for (const { signKey, signs, transforms } of buckets.values()) {
    if (!geometries.has(signKey)) {
      const arrays = makeArrays(vertices.length, Boolean(surfaceOf));
      writeTriangles(arrays, 0, vertices, colors, [0, 0, 0, 0, ...signs],
        signs[0] * signs[1] * signs[2] < 0, surfaceOf);
      geometries.set(signKey, geometryFrom(arrays));
    }
    const mesh = new InstancedMesh(geometries.get(signKey), material, transforms.length);
    mesh.name = entry.name;
    transforms.forEach(([x, y, z, angle, sx, sy, sz], i) => {
      position.set(x, y, z);
      quaternion.setFromAxisAngle(Z_AXIS, angle);
      // A positive epsilon avoids a singular normal matrix on flattened instances.
      scale.set(Math.max(Math.abs(sx), 1e-8), Math.max(Math.abs(sy), 1e-8),
        Math.max(Math.abs(sz), 1e-8));
      mesh.setMatrixAt(i, matrix.compose(position, quaternion, scale));
    });
    mesh.instanceMatrix.needsUpdate = true;
    mesh.computeBoundingBox();
    mesh.computeBoundingSphere();
    addMesh(group, mesh, bounds, shadowMode(entry.name));
  }
}

export function createModel(data, { classify } = {}) {
  const group = new Group();
  group.name = '西南民族大学航空港校区';
  const bounds = new Box3();
  const material = new MeshStandardMaterial({
    side: DoubleSide,
    shadowSide: DoubleSide,
    vertexColors: true,
    flatShading: true,
    roughness: 0.89,
  });
  const cells = new Map();
  for (const entry of data.meshes) {
    if (!entry.p || !entry.t.length) continue;
    const vertices = fromFloat32(entry.p);
    const surfaceOf = classify?.(entry.name);
    if (entry.t.length > 1) {
      addInstances(group, bounds, entry, vertices, fromBase64(entry.c), material, surfaceOf);
    } else {
      const mode = shadowMode(entry.name);
      const key = staticCell(vertices, entry.t[0], mode);
      if (!cells.has(key)) cells.set(key, { length: 0, entries: [], mode });
      const cell = cells.get(key);
      cell.length += vertices.length;
      cell.entries.push({ vertices, colors: entry.c, transform: entry.t[0], surfaceOf });
    }
  }
  for (const { length, entries, mode } of cells.values()) {
    const arrays = makeArrays(length, Boolean(classify));
    let cursor = 0;
    for (const { vertices, colors, transform, surfaceOf } of entries) {
      const reversed = transform[4] * transform[5] * transform[6] < 0;
      writeTriangles(arrays, cursor, vertices, fromBase64(colors), transform, reversed, surfaceOf);
      cursor += vertices.length;
    }
    const mesh = new Mesh(geometryFrom(arrays), material);
    mesh.name = '校园固定几何';
    addMesh(group, mesh, bounds, mode);
  }
  return { group, bounds, views: data.views };
}
