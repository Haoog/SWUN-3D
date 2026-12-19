import { CatmullRomCurve3, DoubleSide, MeshStandardMaterial, Vector3 } from 'three';

const wrap = (n, period) => n - Math.floor(n / period) * period;
const smooth = (a, b, x) => {
  const u = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return u * u * (3 - 2 * u);
};

function sidewalkLoop(x, south, north, radius) {
  const points = [];
  // Two tangential semicircles keep the step on the sidewalk at either turn.
  for (const [y, angle, next] of [[north, 0, south], [south, Math.PI, north]]) {
    for (let j = 0; j <= 6; j++) {
      const a = angle + j * Math.PI / 6;
      points.push([x + radius * Math.cos(a), y + radius * Math.sin(a)]);
    }
    const steps = Math.ceil(Math.abs(next - y) / 2.5);
    for (let j = 1; j < steps; j++) {
      points.push([x - radius * Math.cos(angle), y + (next - y) * j / steps]);
    }
  }
  return points;
}

// The lane edges and turning areas are measured against work/scene.gz. The
// four horizontal routes stay on the paved surfaces alongside the main axes.
const routes = [
  {
    name: '民大路广场', area: 'minda', speed: 1.23, height: .052,
    points: [[410.3,121.3],[412,117.74],[427,117.52],[452,117.50],[478,117.85],[501,117.76],
      [510,119.04],[518,119.35],[526,118.31],[540,117.52],[546.00,118.21],[547.55,122.25],
      [544.75,126.05],[531,126.51],[521,124.83],[513,124.86],[500,126.37],[484,126.62],
      [462,126.55],[437,126.21],[416,126.27],[411.8,125.18]],
    cast: [[.08,0,1.02,.02],[.31,1,.95,.27],[.425,3,1.00,.54],[.446,2,1.07,.14],
      [.62,1,1.00,.81],[.83,0,.97,.35]],
  },
  {
    name: '腾飞广场西缘', area: 'plaza', speed: 1.14, height: .067,
    points: sidewalkLoop(596.4, -96.1, -73.1, 1.02),
    cast: [[.10,3,.95,.19],[.41,0,1.04,.44],[.67,1,.96,.84]],
  },
  {
    name: '腾飞广场东缘', area: 'plaza', speed: 1.17, height: .067,
    points: sidewalkLoop(620.65, -95.55, -70.8, 1.12),
    cast: [[.15,1,1.00,.27],[.56,2,1.05,.59]],
  },
  {
    name: '南门西侧人行道', area: 'gate', speed: 1.24, height: .018,
    points: sidewalkLoop(586.47, -170.4, -150.1, 1.08),
    cast: [[.06,0,1.03,.34],[.42,2,.99,.81],[.72,1,.94,.07]],
  },
  {
    name: '南门东侧人行道', area: 'gate', speed: 1.20, height: .018,
    points: sidewalkLoop(623.92, -171.8, -149.5, 1.06),
    cast: [[.25,3,.95,.52],[.68,1,1.02,.97]],
  },
];

const lakeRoute = {
  name: '梦云湖环湖步道', area: 'lake', speed: 1.10, height: .09,
  cast: [[.045,0,1.03,.47],[.17,2,.98,.13],[.335,1,.94,.74],[.49,3,1.04,.29],
    [.645,0,1.02,.06],[.664,1,.97,.48],[.843,2,1.06,.34]],
};

export function makeWalkRoutes(lakePath) {
  const hasLake = Array.isArray(lakePath) && lakePath.length >= 12 && lakePath.length <= 320
    && lakePath.every((row) => Array.isArray(row) && row.length === 3 && row.every(Number.isFinite));
  const source = hasLake ? routes.concat({ ...lakeRoute, points: lakePath }) : routes;
  return source.flatMap(({ name, area, speed, height, points, cast }) => {
    const nodes = points.map(([x, y, z = height]) => new Vector3(x, y, z));
    const curve = new CatmullRomCurve3(nodes, true);
    curve.arcLengthDivisions = Math.max(512, nodes.length * 12);
    const length = curve.getLength();
    if (!Number.isFinite(length) || length < 5) return [];
    const center = new Vector3();
    for (const p of nodes) center.add(p);
    center.divideScalar(nodes.length);
    const radius = Math.max(...nodes.map((p) => p.distanceTo(center))) + 4;
    return [{ name, area, speed, cast, curve, length, center, radius,
      point: new Vector3(), before: new Vector3(), after: new Vector3() }];
  });
}

export function walkPoint(route, metres, out) {
  const { length, curve, point, before, after } = route;
  const u = wrap(metres, length) / length;
  const margin = .08 / length;
  curve.getPointAt(u, point);
  curve.getPointAt(wrap(u - margin, 1), before);
  curve.getPointAt(wrap(u + margin, 1), after);
  const dx = after.x - before.x, dy = after.y - before.y;
  out.x = point.x;
  out.y = point.y;
  // Follow the granite approach slabs at the base of the paired red pillars.
  const apron = route.area==='minda' ? Math.max(0,Math.min(1,(5.24-Math.abs(point.x-517))/3.2)) : 0;
  out.z = point.z + apron * .375;
  out.heading = Math.atan2(dy, dx);
  out.slope = Math.atan2(after.z - before.z, Math.hypot(dx, dy));
}

export function createWalkers(assets, lakePath, compact, makeStudent, pose) {
  if (!assets.length) return null;
  // The film canopy is a single shell. It must also be lit from underneath
  // at walking eye level. Opaque and alpha-hashed meshes still draw once.
  const material = new MeshStandardMaterial({ vertexColors: true, roughness: .88, side: DoubleSide });
  const routes = makeWalkRoutes(lakePath);
  const actors = routes.flatMap((route) => route.cast.map(([offset, style, scale, phase], i) => {
    const asset = assets[style % assets.length];
    const mesh = makeStudent(asset.geometry, material, `${route.name} · 步行同学 ${i + 1}`, scale);
    return { route, scale, phase, mesh, asset, sample: {}, travel: 0, start: offset * route.length,
      stride: 1.44 * (1 + .025 * (style - 1.5)), rest: asset.rest, poseTime: null, poseWet: -1 };
  }));
  const range = compact ? 235 : 264;
  let lastTime = null, rain = 0;

  function step(seconds, animate, wetRain, eye, visible, placeShadow) {
    const target = wetRain ? 1 : 0;
    if (!animate || lastTime === null) rain = target;
    else {
      const delta = Math.max(0, Math.min(.25, seconds - lastTime));
      rain = target ? Math.min(1, rain + delta / .84) : Math.max(0, rain - delta / .56);
    }
    lastTime = seconds;
    for (const { geometry, dry } of assets) {
      const count = rain > .01 ? geometry.index.count : dry;
      if (geometry.drawRange.count !== count) geometry.setDrawRange(0, count);
    }

    let shown = 0;
    let routeInRange = false, lastRoute;
    for (const actor of actors) {
      const { route, mesh, sample, scale, asset } = actor;
      if (route !== lastRoute) {
        lastRoute = route;
        const { center, radius } = route;
        routeInRange = visible(center.x, center.y, center.z + 1, radius, range + radius);
      }
      mesh.visible = false;
      if (!routeInRange) continue;
      actor.travel = actor.start + seconds * route.speed;
      walkPoint(route, actor.travel, sample);
      if (!visible(sample.x, sample.y, sample.z + 1.10 * scale, 1.28 * scale, range)) continue;

      const distance = Math.hypot(eye.x - sample.x, eye.y - sample.y, eye.z - (sample.z + 1.23 * scale));
      const fade = smooth(1.65, 4.1, distance);
      if (fade < .015) continue;
      if (fade < 1) {
        if (!actor.fadeMaterial) {
          actor.fadeMaterial = material.clone();
          actor.fadeMaterial.alphaHash = true;
        }
        actor.fadeMaterial.opacity = fade;
        mesh.material = actor.fadeMaterial;
      } else mesh.material = material;
      mesh.visible = true;
      const ground = sample.z + .003;
      if (actor.positionTime !== seconds) {
        mesh.position.set(sample.x, sample.y, ground);
        mesh.rotation.z = sample.heading;
        actor.positionTime = seconds;
      }
      const held = asset.dry < mesh.geometry.index.count ? rain : 0;
      const poseTime = animate ? seconds : null;
      if (actor.poseTime !== poseTime || actor.poseWet !== held) {
        pose(actor, !animate, held);
        actor.poseTime = poseTime;
        actor.poseWet = held;
      }
      placeShadow(shown++, sample, scale, fade);
    }
    return shown;
  }

  return { actors, step };
}
