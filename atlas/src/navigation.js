const BODY = 0.39;
export const WALK_EYE_HEIGHT = 1.68;
const WALK_CLEAR_DISTANCE = 7;
const CELL = 18;
const CHECKS = [[BODY,0],[-BODY,0],[0,BODY],[0,-BODY]];

export function insidePolygon(x, y, polygon) {
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const [ax, ay] = polygon[i], [bx, by] = polygon[j];
    if ((ay > y) !== (by > y) && x < (bx - ax) * (y - ay) / (by - ay) + ax) inside = !inside;
  }
  return inside;
}

function surfaceHeight(x, y, triangle) {
  const [ax, ay, az, bx, by, bz, cx, cy, cz] = triangle;
  const byay = by - ay, cyay = cy - ay, bxax = bx - ax, cxax = cx - ax;
  const cross = bxax * cyay - byay * cxax;
  const s = ((x - ax) * cyay - (y - ay) * cxax) / cross;
  const t = (bxax * (y - ay) - byay * (x - ax)) / cross;
  if (s < -0.00001 || t < -0.00001 || s + t > 1.00001) return null;
  return az + s * (bz - az) + t * (cz - az);
}

function grid() {
  const cells = new Map();
  return {
    put(minX, minY, maxX, maxY, value) {
      for (let x = Math.floor(minX / CELL); x <= Math.floor(maxX / CELL); x++) {
        for (let y = Math.floor(minY / CELL); y <= Math.floor(maxY / CELL); y++) {
          const key = x + ':' + y;
          if (!cells.has(key)) cells.set(key, []);
          cells.get(key).push(value);
        }
      }
    },
    at(x, y) {
      return cells.get(Math.floor(x / CELL) + ':' + Math.floor(y / CELL)) ?? [];
    },
  };
}

export function createSightlines(boxes) {
  const volumes = boxes.map(([x,y,w,d,angle,minZ,maxZ,name]) => {
    const c = Math.cos(angle), s = Math.sin(angle);
    return {x,y,c,s,w:w/2,d:d/2,minZ,maxZ,name,
      rx:(Math.abs(c)*w+Math.abs(s)*d)/2,ry:(Math.abs(s)*w+Math.abs(c)*d)/2};
  });
  return (from,to,owner='') => {
    const lx = Math.min(from[0],to[0]), hx = Math.max(from[0],to[0]);
    const ly = Math.min(from[1],to[1]), hy = Math.max(from[1],to[1]);
    const lz = Math.min(from[2],to[2]), hz = Math.max(from[2],to[2]);
    for (const {x,y,c,s,w,d,rx,ry,minZ,maxZ,name} of volumes) {
      if (lx>x+rx || hx<x-rx || ly>y+ry || hy<y-ry || lz>maxZ || hz<minZ) continue;
      if (owner && (name===owner || name.startsWith(owner+' · '))) continue;
      const ax = from[0]-x, ay = from[1]-y;
      const bx = to[0]-x, by = to[1]-y;
      const clipped = [
        [ax*c+ay*s,bx*c+by*s,-w,w], [-ax*s+ay*c,-bx*s+by*c,-d,d],
        [from[2],to[2],minZ,maxZ],
      ];
      let near = .005, far = .985;
      for (const [a,b,lo,hi] of clipped) {
        const delta = b-a;
        if (Math.abs(delta)<1e-8) {
          if (a<lo || a>hi) { near = 1; break; }
          continue;
        }
        const t0 = (lo-a)/delta, t1 = (hi-a)/delta;
        near = Math.max(near,Math.min(t0,t1));
        far = Math.min(far,Math.max(t0,t1));
        if (near>far) break;
      }
      if (near<=far) return true;
    }
    return false;
  };
}

export function createNavigation(atlas) {
  const terrain = grid();
  const gardenBridges = grid();
  const banks = grid();
  const obstacles = grid();
  const blocksSight = createSightlines(atlas.occluders ?? []);
  for (const [x, y, width, depth, angle, ellipse] of atlas.solids) {
    const c = Math.cos(angle), s = Math.sin(angle);
    const hw = width / 2 + BODY, hd = depth / 2 + BODY;
    const rx = Math.abs(hw * c) + Math.abs(hd * s);
    const ry = Math.abs(hw * s) + Math.abs(hd * c);
    obstacles.put(x - rx, y - ry, x + rx, y + ry, (px, py) => {
      const dx = px - x, dy = py - y;
      const u = (dx*c+dy*s)/hw, v = (-dx*s+dy*c)/hd;
      return ellipse ? u*u+v*v < 1 : Math.abs(u)<1 && Math.abs(v)<1;
    });
  }
  for (const [x,y,rx,ry,side] of atlas.flowerbeds) {
    const a = rx+BODY, b = ry+BODY;
    obstacles.put(x-a,y-b,x+a,y+b,(px,py) =>
      side*(px-x)> -BODY && ((px-x)/a)**2+((py-y)/b)**2<1);
  }
  for (const [x,y,radius] of atlas.trees) {
    const r = radius + BODY;
    obstacles.put(x-r,y-r,x+r,y+r,(px,py) => (px-x) ** 2 + (py-y) ** 2 < r * r);
  }
  function putSurface(index, triangle, minimum=-Infinity) {
    const xs = [triangle[0], triangle[3], triangle[6]];
    const ys = [triangle[1], triangle[4], triangle[7]];
    index.put(Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys),{triangle,minimum});
  }
  for (const triangle of atlas.walkSurfaces) putSurface(terrain,triangle);
  for (const {surface} of atlas.gardenCrossings) {
    for (const triangle of surface) putSurface(gardenBridges,triangle);
  }
  for (const {slope,minimum} of atlas.banks) {
    for (const triangle of slope) putSurface(banks,triangle,minimum);
  }

  function highest(index,x,y) {
    let height = null;
    let blocked = false;
    for (const {triangle,minimum} of index.at(x,y)) {
      const z = surfaceHeight(x,y,triangle);
      if (z===null) continue;
      if (z<minimum) blocked = true;
      else height = height===null ? z : Math.max(height,z);
    }
    return {height,blocked};
  }
  const waters = atlas.waters.map(({edge}) => ({
    edge,
    minX: Math.min(...edge.map(([x]) => x)), maxX: Math.max(...edge.map(([x]) => x)),
    minY: Math.min(...edge.map(([,y]) => y)), maxY: Math.max(...edge.map(([,y]) => y)),
  }));
  function groundAt(x, y) {
    if (!insidePolygon(x,y,atlas.boundary)) return null;
    // Keep pedestrians on the deck. The open approach ramps at either end are vehicle space.
    if (y > 107.7 && y < 136.3 && (x < 95.6 || x > 562.4)) return null;
    const deck = highest(gardenBridges,x,y).height;
    const path = highest(terrain,x,y).height;
    if (deck!==null && path!==null) return Math.max(deck,path);
    if (deck!==null || path!==null) return deck ?? path;
    if (waters.some(({edge,minX,maxX,minY,maxY}) =>
      x > minX && x < maxX && y > minY && y < maxY && insidePolygon(x,y,edge))) return null;
    const bank = highest(banks,x,y);
    if (bank.height!==null) return bank.height;
    return bank.blocked ? null : .055;
  }

  function surfaceAt(x,y) {
    if (obstacles.at(x,y).some((hits) => hits(x,y))) return null;
    const z = groundAt(x,y);
    if (z === null) return null;
    // On the raised span, the walker's shoulders stay between the modeled rails.
    const onSpan = z>.155 && highest(gardenBridges,x,y).height!==null;
    for (const [dx,dy] of CHECKS) {
      if (onSpan && highest(gardenBridges,x+dx,y+dy).height===null) return null;
      const sample = groundAt(x+dx, y+dy);
      if (sample === null || Math.abs(sample - z) > 0.34) return null;
    }
    return z;
  }

  function spawn(x,y) {
    for (let ring = 0; ring <= 22; ring++) {
      const points = ring === 0 ? 1 : Math.max(12, ring * 5);
      for (let i = 0; i < points; i++) {
        const angle = i / points * Math.PI * 2;
        const px = x + ring * 0.9 * Math.cos(angle);
        const py = y + ring * 0.9 * Math.sin(angle);
        const z = surfaceAt(px,py);
        if (z !== null && CHECKS.every(([dx,dy]) => surfaceAt(px+dx,py+dy) !== null)) {
          return { x:px, y:py, z };
        }
      }
    }
    return null;
  }

  function advance(current, dx, dy) {
    let {x,y,z} = current;
    const steps = Math.max(1, Math.ceil(Math.hypot(dx,dy) / 0.27));
    const sx = dx / steps, sy = dy / steps;
    function step(px,py) {
      const height = surfaceAt(px,py);
      if (height === null || Math.abs(height - z) > 0.34) return false;
      x = px; y = py; z = height;
      return true;
    }
    for (let i = 0; i < steps; i++) {
      if (!step(x+sx,y+sy)) {
        if (sx !== 0) step(x+sx,y);
        if (sy !== 0) step(x,y+sy);
      }
    }
    return { x,y,z };
  }

  return { groundAt, surfaceAt, spawn, advance, blocksSight };
}

export function forwardClearance(nav,start,yaw,range=WALK_CLEAR_DISTANCE) {
  const sin = Math.sin(yaw), cos = Math.cos(yaw);
  const [x,y,z] = [start.x,start.y,start.z];
  let h = z;
  for (let distance=.25; distance<=range; distance+=.25) {
    const px = x+distance*sin, py = y+distance*cos;
    const next = nav.surfaceAt(px,py);
    if (next===null || Math.abs(h-next)>.27) return distance-.25;
    h = next;
  }
  return range;
}

// Select an open approach near the authored stop, staying as close as possible
// to its intended point and facing. The rendered landmark anchor need not be the walk target.
export function walkPose(nav,preferred,target) {
  const [x,y] = preferred;
  const headings = [0,-.19,.19,-.36,.36,-.58,.58,-.82,.82,-1.10,1.10];
  let best;
  function consider(px,py,shift) {
    const z = nav.surfaceAt(px,py);
    if (z===null) return;
    const start = {x:px,y:py,z};
    const [tx,ty,tz] = target;
    const angle = Math.atan2(tx-px,ty-py);
    const distance = Math.hypot(tx-px,ty-py);
    const pitch = Math.max(-.13,Math.min(.24,Math.atan2(tz-z-WALK_EYE_HEIGHT,Math.max(4,distance))));
    const eye = [px,py,z+WALK_EYE_HEIGHT];
    for (const offset of headings) {
      const yaw = angle+offset;
      const open = forwardClearance(nav,start,yaw);
      if (open<5.75) continue;
      const edge = [px+Math.sin(yaw)*6,py+Math.cos(yaw)*6,eye[2]+Math.tan(pitch)*6];
      if (nav.blocksSight(eye,edge)) continue;
      const score = shift*.72 + Math.abs(offset)*15 + (WALK_CLEAR_DISTANCE-open)*4;
      if (!best || best.score>score) best = {start,yaw,pitch,score};
      if (offset===0) break;
    }
  }
  consider(x,y,0);
  for (let radius=2; radius<=30 && (best?.score ?? Infinity)>radius*.72; radius+=2) {
    const count = radius<=6 ? 12 : 20;
    for (let i=0; i<count; i++) {
      const angle = i/count*Math.PI*2;
      consider(x+radius*Math.cos(angle),y+radius*Math.sin(angle),radius);
    }
  }
  if (!best) return null;
  const {start,yaw,pitch} = best;
  return {start,walkingView:{yaw,pitch}};
}
