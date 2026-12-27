import { createNavigation, insidePolygon, walkPose } from './src/navigation.js';
import { landmarks } from './src/places.js';
import { prepareGrounds } from './stands.mjs';

function boundaryFromPlan(source) {
  const read = (name) => {
    const line = source.match(new RegExp(String.raw`^\s*${name}\s*=\s*(\[[^\n]+\])`, 'm'))?.[1];
    if (!line) throw new Error(`src/plan.py 缺少 ${name} 校界坐标。`);
    const points = JSON.parse(line.replaceAll('(', '[').replaceAll(')', ']'));
    if (points.length < 3 || points.some((pt) => pt.length !== 2 || !pt.every(Number.isFinite))) {
      throw new Error(`校界坐标 ${name} 格式无效。`);
    }
    return points;
  };
  const south = read('S');
  const north = read('N');
  return { south, north, boundary: south.concat(north.toReversed()) };
}

const round = (value) => Number(value.toFixed(4));

function triangles(entry, filter) {
  if (!entry) return [];
  const verts = Buffer.from(entry.p, 'base64');
  const colors = Buffer.from(entry.c, 'base64');
  const result = [];
  for (const [tx,ty,tz,angle,sx,sy,sz] of entry.t) {
    const c = Math.cos(angle), s = Math.sin(angle);
    for (let i = 0, rgb = 0; i < verts.length; i += 36, rgb += 3) {
      if (filter && !filter(colors.subarray(rgb,rgb+3))) continue;
      const tri = [];
      for (let j = i; j < i+36; j += 12) {
        const x = verts.readFloatLE(j) * sx, y = verts.readFloatLE(j+4) * sy;
        tri.push(round(tx + x*c - y*s), round(ty + x*s + y*c), round(tz + verts.readFloatLE(j+8)*sz));
      }
      result.push(tri);
    }
  }
  return result;
}

const top = (tri) => (tri[3]-tri[0])*(tri[7]-tri[1]) - (tri[4]-tri[1])*(tri[6]-tri[0]) > 0.00005;

function loopsOf(tris) {
  const edges = new Map();
  for (const tri of tris) {
    const pts = [0,3,6].map((i) => tri.slice(i,i+2).join(','));
    for (let i = 0; i < 3; i++) {
      const start = pts[i], end = pts[(i+1)%3], key = [start,end].sort().join('/');
      if (edges.has(key)) edges.delete(key);
      else edges.set(key,[start,end]);
    }
  }
  const next = new Map(edges.values());
  const loops = [];
  while (next.size) {
    const initial = next.keys().next().value;
    const outline = [];
    let cursor = initial;
    do {
      if (!next.has(cursor)) throw new Error('找不到可闭合的网格轮廓。');
      outline.push(cursor.split(',').map(Number));
      const following = next.get(cursor);
      next.delete(cursor);
      cursor = following;
    } while (cursor!==initial);
    loops.push(outline);
  }
  return loops;
}

function xyBounds(points) {
  const x = points.map(([x])=>x), y = points.map(([,y])=>y);
  return [Math.min(...x),Math.min(...y),Math.max(...x),Math.max(...y)];
}

function trianglePoints(tris) {
  return tris.flatMap((tri) => [tri.slice(0,2),tri.slice(3,5),tri.slice(6,8)]);
}


function water(name, entry, tris, retained=false) {
  const level = (tri) => tri[2] === tri[5] && tri[5] === tri[8];
  let horizontal = tris.filter((tri) => top(tri) && level(tri));
  if (!horizontal.length) {
    horizontal = tris.filter(level).map((tri) => [...tri.slice(0,3),...tri.slice(6),...tri.slice(3,6)]).filter(top);
  }
  const height = Math.max(...horizontal.map((tri) => tri[2]));
  const outlines = loopsOf(horizontal.filter((tri) => tri[2] === height));
  if (outlines.length!==1) throw new Error(`${name}缺少独立、闭合的水面。`);
  const [edge] = outlines;
  const [x0,y0,x1,y1] = xyBounds(edge);
  return {name, mesh:entry.name, retained, height, edge, bounds:[x0,y0,x1,y1],
    center:[(x0+x1)/2,(y0+y1)/2,height], radius:Math.hypot(x1-x0,y1-y0)/2};
}

const fixtures = [
  ['体育馆',71,50], ['室内运动中心',72,70], ['风雨球场',68.1,41.7],
  ['智远楼',86,43], ['图书馆南馆与钟塔',121.8,42.9], ['图书馆北馆',165.5,44],
];
const details = [
  [605,-182,8.1,7.9,0,true], [633,-182,10.35,5.6,0], [577,-182,10.35,5.6,0],
  [605.25,-189.10,3.52,1.15,0],
  ...[-1,1].flatMap((s)=>[[605+s*15.1,-182,4.0,1.8,0],[605+s*17.45,-182,1.38,1.45,0]]),
  ...[-15.34,-68.77].flatMap((y)=>[-1,1].flatMap((side)=>[-1,0,1].map((i)=>[470+i*5.10,y+side*2.656,.38,.57,0]))),
  ...[-1,1].flatMap((s)=>[[470+s*11.2,-90.25,6.65,15,0],
    ...[-1,1].flatMap((r)=>Array.from({length:5},(_,i)=>[470+s*(15.168+i*10.63),-42+r*6.896,9.50,7.26,0]))]),
  [556.5,-38.4,24.32,8.1,0], [568.5,-80,4.4,30,0],
  [605,-62,6.2,6.2,0,true], [605,-102,5,3.5,0], [622.62,-53.5,5.6,5.6,0], [280,-40.2,9.18,9.18,0],
  [44.1,-147.1,70.8,57.4,0],
  ...[-1,1].flatMap(s=>[[517,122+s*5.46,2.70,2.98,0],[517,122+s*9.08,1.49,2.82,0]]),
  [768.03,-107.88,5.56,2.38,0,true],
  [548.525,171.665,11.05,17.81,0],
  ...[523.7,540.77].flatMap(x=>[177.215,179.705].map(y=>[x,y,.47,.48,0])),
  [624,260.74,3.96,3.74,0],
  ...[-1,1].flatMap(s=>[-1,1].flatMap(t=>[
    [624+s*29.805,251+t*15.5,22.3,12.41,0],
    [624+s*15.98,251+t*15.14,11.4,2.4,-s*t*1.065],
  ])),
  ...[-1,1].flatMap(s=>[-7.14,-3.04,3.04,7.14].map(x=>{
    const r=(9.04**2+4.75**2)/9.50, edge=Math.sqrt(r*r-x*x);
    return [624+s*x,251-s*38+s*(11.19+edge-r+4.75),.84,1.04,Math.atan2(-x,edge)];
  })),
  [761,152.27,2.34,1.58,0],
  // Folded timber rails. The two gaps beside the pavilion are its entries.
  [454.63325,240.50334,10.48837,0.32,0.08674],
  [459.57284,244.16231,6.43461,0.32,1.65946],
  [459.00681,247.96627,1.32394,0.32,2.00946],
  [462.11172,251.66017,1.32153,0.32,-0.26688],
  [476.12921,252.6425,26.86001,0.32,0.08623],
  [455.86675,238.49666,12.59842,0.32,0.08674],
  [461.76399,243.29791,8.54466,0.32,1.65946],
  [461.56006,248.18955,1.31913,0.32,1.30325],
  [462.33245,249.1067,1.32153,0.32,0.43933],
  [476.31058,250.54433,26.86001,0.32,0.08623],
  // At the pavilion the traversable legs arrive from the south and leave east.
  ...[[0,1.304,3.1,.51],[-1.304,0,.51,3.1],...[1,-1].flatMap(i=>[1,-1].map(j=>[1.51*i,1.51*j,.356,.356]))]
    .map(([u,v,w,d])=>{
      const a=Math.atan2(2.55,29.5), c=Math.cos(a), s=Math.sin(a);
      return [460.1+u*c-v*s,250.2+u*s+v*c,w,d,a];
    }),
  ...[-1,1].flatMap(s=>[4.8,7.53,10.26].map((v,i)=>[761+s*v,152.47+.11*i,.94,.94,0,true])),
  ...[-8.85,-4.55,4.55,8.85].map(d=>[761+d,155.88,.85,.86,0]),
  ...[-1,1].flatMap(s=>[-8.2,-2.2,3.8,9.8,15.8,21.8].map(v=>[712.7+s*6.56,239+v,.72,.72,0])),
  ...[-1,1].flatMap(s=>Array.from({length:11},(_,i)=>[734+s*4.3,197+i*8,.61,.57,0])),
  ...[-1,1].flatMap(s=>[[836,122+s*15.22,2.41,2.74,0],[836,122+s*27.81,1.80,1.93,0],
    [834.95,122+s*30.19,4.45,3.21,0],[836.15,122+s*16.98,.54,1.61,0],
    [842.56,122+s*18.984,11.52,1.30,0],[821.57,122+s*18.355,27,.08,0],
    ...[24.44,25.68,26.92].map(y=>[836,122+s*y,1.71,.22,0])]),
];
const lawnKinds = new Set(['篮球场', '网球场', '南区田径场', '北区田径场']);

function featureFor(component) {
  const { name, center, orientation, kind, width, depth, outline, skylights, teal } = component;
  const fixture = fixtures.find(([label]) => name === label);
  if (!fixture && !lawnKinds.has(name) && !kind) return null;
  if (lawnKinds.has(name)) return { name, center, angle: orientation, kind: 'field' };
  return { name, center, angle: orientation ?? 0, kind: kind ?? 'landmark',
    width: width ?? fixture[1], depth: depth ?? fixture[2], ellipse: name === '北区学术报告厅',
    ...(outline ? { outline } : {}), ...(skylights ? { skylights } : {}), ...(teal ? { teal } : {}) };
}

function groundObstacles(entry, roundObstacle=false) {
  return entry.t.flatMap((transform) => {
    const base = triangles({...entry,t:[transform]}).flatMap((tri) => [0,3,6]
      .filter((i) => tri[i+2]<1.6).map((i) => tri.slice(i,i+2)));
    if (!base.length) return [];
    const xs = base.map(([x])=>x), ys = base.map(([,y])=>y);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    return [[(x0+x1)/2,(y0+y1)/2,x1-x0,y1-y0,0,roundObstacle]];
  });
}

function parkedCarObstacles(entry) {
  const faces = triangles({...entry,t:[[0,0,0,0,1,1,1]]});
  const [x0,y0,x1,y1] = xyBounds(trianglePoints(faces));
  const height = Math.max(...faces.flatMap((tri)=>[tri[2],tri[5],tri[8]]));
  return entry.t.filter(([,,z]) => z>-.18)
    .map(([x,y,z,angle,sx,sy,sz]) => {
      const a = (x0+x1)/2*sx, b = (y0+y1)/2*sy;
      const c = Math.cos(angle), s = Math.sin(angle);
      return [x+a*c-b*s,y+a*s+b*c,(x1-x0)*Math.abs(sx),(y1-y0)*Math.abs(sy),angle,z,z+height*sz,entry.name];
    });
}

const landmarkHeights = {
  '智远楼':26.23, '智远楼 · 西侧附楼':11.12, '图书馆南馆与钟塔':24, '图书馆北馆':25.4,
  '体育馆':15.04, '室内运动中心':14.08, '风雨球场':16.2,
  '北区乒乓球场':13.2, '北区排球·羽毛球场馆':9.3,
};

function buildingOccluders(features, report) {
  const heights = new Map(report.components.map(({name,floors}) => [name,floors]));
  return features.filter(({kind})=>kind!=='field')
    .map(({name,center,width,depth,angle}) => [
      ...center,width,depth,angle,name==='风雨球场'?11.0:0,landmarkHeights[name] ?? (heights.get(name) ?? 3)*3.45+.7,name,
    ]);
}

function rgb(a,b,c) {
  return (color) => Math.abs(color[0]-a) < 3 && Math.abs(color[1]-b) < 3 && Math.abs(color[2]-c) < 3;
}

const gardenWater = [
  ['映月潭','映月潭 · 水面','映月潭 · 自然石岸与草坡'],
  ['南门东侧曲水下段','南门东侧 · 曲水下段水面','南门东侧 · 曲水下段草岸'],
  ['南门东侧桥下曲水','南门东侧 · 曲水桥下水面','南门东侧 · 曲水桥下草岸'],
];

function prepareGardens(meshes) {
  const byName = (text) => meshes.find(({name}) => name.includes(text));
  const waters = [], banks = [];
  for (const [label,surface,bank] of gardenWater) {
    const mesh = byName(surface);
    if (!mesh) continue;
    const lake = water(label,mesh,triangles(mesh));
    waters.push(lake);
    const stairs = triangles(byName(bank)).filter(top);
    if (!stairs.length) throw new Error(`${label}缺少岸坡网格。`);
    banks.push({slope:stairs,minimum:lake.height+.10});
  }
  const bridges = meshes.filter(({name}) => /(?:映月潭.*折桥|南门东侧.*小桥)桥面/.test(name))
    .map((entry) => ({name:entry.name,surface:triangles(entry).filter(top)}));
  if (waters.length && (waters.length!==gardenWater.length || bridges.length!==2)) {
    throw new Error('园林场景缺少部分水面或桥面，请使用同一轮完整导出。');
  }
  const paths = meshes.filter(({name}) => /(?:映月潭|南门[东西]侧).*石板铺装/.test(name))
    .flatMap((entry) => triangles(entry).filter(top));
  if (!waters.length) {
    const pond = byName('映月潭');
    const surface = triangles(pond,rgb(84,153,154));
    if (surface.length) waters.push(water('映月潭',pond,surface,true));
    paths.push(...triangles(pond,rgb(213,177,135)).filter(top));
  }
  return { waters, banks, bridges, paths };
}

function prepareCourts(meshes) {
  const locations = [];
  const surfaces = [];
  const barriers = [];
  for (const mesh of meshes.filter(({name}) => /北区.*(?:篮球场|网球场).*球场基层与分色/.test(name))) {
    const name = mesh.name.split(' · 球场基层与分色')[0];
    const faces = triangles(mesh).filter(top);
    const ceiling = Math.max(...faces.map((tri) => tri[2]));
    const boundaries = loopsOf(faces.filter((tri) => tri[2]===ceiling && tri[5]===ceiling && tri[8]===ceiling));
    if (!boundaries.length) throw new Error(`${name}缺少球场面层。`);
    const cells = boundaries.map(xyBounds);
    const [left,front,right,back] = xyBounds(trianglePoints(faces));
    const x0 = left+.12, x1 = right-.12, y0 = front+.12, y1 = back-.12;
    const columns = [...new Set(cells.map(([l,,r])=>round((l+r)/2)))].sort((a,b)=>a-b);
    const mid = (y0+y1)/2;
    const rows = [...new Set(cells.map(([,f,,b])=>round((f+b)/2)))].sort((a,b)=>a-b);
    const rowGaps = rows.slice(1).map((r,i)=>(rows[i]+r)/2);
    let start;
    if (name.includes('网球场')) {
      const gap = Math.floor((columns.length-1)/2);
      const gate = (columns[gap]+columns[gap+1])/2;
      for (const y of [y0,y1]) {
        for (const [a,b] of [[x0,gate-1.15],[gate+1.15,x1]]) barriers.push([(a+b)/2,y,b-a,.08,0]);
      }
      const edges = [y0, ...rowGaps.flatMap((g)=>[g-1.40,g+1.40]), y1];
      for (const x of [x0,x1]) {
        for (let i=0;i<edges.length;i+=2) {
          const a=edges[i], b=edges[i+1];
          barriers.push([x,(a+b)/2,.08,b-a,0]);
        }
      }
      start = [gate,y1+2.1];
    } else {
      // athletics._bank: south gate at OUTDOOR_BASKET_SOUTH_OPENING_X=39.5 (middle
      // column axis), side openings at OUTDOOR_BASKET_SIDE_OPENING_YS=(197,228)
      // (row gaps), half_gap=OUTDOOR_BASKET_GATE_HALF=2.0; north fence is solid.
      const halfGap = 2.0;
      const southGate = columns[Math.floor(columns.length/2)];
      for (const [a,b] of [[x0,southGate-halfGap],[southGate+halfGap,x1]]) {
        if (b>a) barriers.push([(a+b)/2,y0,b-a,.08,0]);
      }
      barriers.push([(x0+x1)/2,y1,x1-x0,.08,0]);
      const edges = [y0, ...rowGaps.flatMap((g)=>[g-halfGap,g+halfGap]), y1];
      for (const x of [x0,x1]) {
        for (let i=0;i<edges.length;i+=2) {
          const a=edges[i], b=edges[i+1];
          if (b>a) barriers.push([x,(a+b)/2,.08,b-a,0]);
        }
      }
      start = [southGate,y0-2.1];
    }
    if (name.includes('网球场')) {
      for (const [l,f,r,b] of cells) barriers.push([(l+r)/2,(f+b)/2,r-l+.24,.07,0]);
    } else {
      for (const [l,f,r,b] of cells) for (const side of [-1,1]) {
        barriers.push([(l+r)/2,(f+b)/2+side*15.22,.43,.55,0]);
      }
    }
    locations.push({name,center:[(x0+x1)/2,mid],start,bounds:[x0,y0,x1,y1],cells});
    surfaces.push(...faces);
  }
  const deck=meshes.find(({name})=>name.includes('北区风雨球场基座'));
  if (deck) {
    const [x,y,,angle]=deck.t[0];
    const c=Math.cos(angle),s=Math.sin(angle);
    const windBox=(u,v,w,d,ellipse=false)=>barriers.push([x+c*u-s*v,y+s*u+c*v,w,d,angle,ellipse]);
    // Fence half-extents come from the exported fence mesh so they never drift.
    const fenceMesh=meshes.find(({name})=>name.includes('风雨球场拦球围栏与开敞入口'));
    let fx=30.7, fy=18.5;
    if (fenceMesh) {
      const pts=trianglePoints(triangles(fenceMesh));
      fx=Math.max(...pts.map(([px,py])=>Math.abs(c*(px-x)+s*(py-y))));
      fy=Math.max(...pts.map(([px,py])=>Math.abs(-s*(px-x)+c*(py-y))));
    }
    const gate=2.35;
    for (const side of [-1,1]) {
      for (const u of [-25,-15,-5,5,15,25]) windBox(u,side*fy,.88,.88,true);
      for (const u of [-21.9,-7.3,7.3,21.9]) windBox(u,side*15.22,.43,.55);
    }
    for (const bx of [-14.6,14.6]) for (const by of [-15.3,15.3]) windBox(bx,by,3.0,.5);
    // NE long side and both short ends stay open; the SW long side is closed.
    windBox(-(fx+gate)/2,fy,fx-gate,.10);
    windBox((fx+gate)/2,fy,fx-gate,.10);
    windBox(0,-fy,2*fx,.10);
    for (const sx of [-fx,fx]) {
      windBox(sx,-(fy+gate)/2,.10,fy-gate);
      windBox(sx,(fy+gate)/2,.10,fy-gate);
    }
  }
  return { locations, surfaces, barriers };
}

export function validateExport(scene) {
  const point = (value) => Array.isArray(value) && value.length===3 && value.every(Number.isFinite);
  if (!Array.isArray(scene?.meshes) || !scene.meshes.length || !Array.isArray(scene.views) || !scene.views.length) {
    throw new Error('场景缺少模型或视图数据。');
  }
  for (const {name,p,c,t} of scene.meshes) {
    if (typeof name!=='string' || typeof p!=='string' || typeof c!=='string' || p.length%48
        || p.length/12!==c.length || !Array.isArray(t)
        || t.some((row) => !Array.isArray(row) || row.length!==7 || !row.every(Number.isFinite))) {
      throw new Error(`场景含无效网格：${name}。`);
    }
  }
  for (const {name,eye,target,fov} of scene.views) {
    if (typeof name!=='string' || !name.trim() || !point(eye) || !point(target)
        || !Number.isFinite(fov) || fov<=0 || fov>=180) throw new Error('场景含无效取景机位。');
  }
  return scene;
}

function dormLandmarks(components) {
  // Use the exact report names for picking. Side wings and repeated names belong to the same POI.
  const blocks = new Map();
  for (const part of components) {
    if (part.kind!=='dorm') continue;
    const numbered = part.name.match(/^(\d+(?:、\d+)*)栋(?: · (.+))?$/);
    const south = part.name.match(/^(敬文园南楼 ([AB])) · /);
    if (!numbered && !south) continue;
    const numbers = numbered ? numbered[1].split('、').map(Number) : [];
    const id = 'dorm-' + (south ? 'jingwen-south-'+south[2].toLowerCase() : numbers.join('-'));
    if (!blocks.has(id)) blocks.set(id,{id,dormNumbers:numbers,parts:[]});
    const block = blocks.get(id);
    block.parts.push(part);
    if (part.name.endsWith(' · 连楼') ||
        (numbers.length===1 && !/(?:侧楼| 北楼| 东廊| 转角| 回廊)$/.test(part.name))) {
      block.roof = part;
      block.residence = south?.[1] ?? (numbers.length===1 ? numbered[2] : '');
    }
  }
  return [...blocks.values()].map(({id,dormNumbers,parts,roof,residence}) => {
    const area = dormNumbers[0]>=15 ? '北区' : '南区';
    const number = dormNumbers.length ? dormNumbers.join('、')+'栋' : '';
    const name = !number ? residence : !residence || /^[南北]区.+栋$/.test(residence)
      ? area+number : number+' · '+residence;
    const {center:[x,y],floors,depth} = roof;
    const court = !number || dormNumbers.length>1 || dormNumbers[0]===30;
    // Give ordinary dorm façades a little more breathing room in the default
    // walk view. Courtyard groups keep their wider authored approach.
    const is30 = dormNumbers.length===1 && dormNumbers[0]===30;
    // 30栋南立面斜向面对风雨球场，世界 -Y 偏移会落到东南角外；起点放在南门廊正前方通道上。
    const start = is30 ? [102,483] : [x,y-depth/2-(court ? 25 : 15)];
    const baseAliases = `${area}宿舍 ${area}生活区 学生宿舍楼 学生公寓楼 ${residence?.replaceAll(' ','') ?? ''}`;
    return {
      id,name,category:'life',icon:'buildings',dormNumbers,
      match:roof.name,featureNames:[...new Set(parts.map(part=>part.name))],
      anchor:[x,y,round(floors*3.15+2)],start,walkLook:[x,y,8],
      aliases:is30 ? `${baseAliases} 敬文园北楼 创培空间 Maker Center 创客中心 30栋学生公寓` : baseAliases,
      description:dormNumbers.length>1 ? '南区13、14栋共用一组楼体，地图联合标注，步行从院内开始。'
        : is30 ? '30栋学生公寓，又称创培空间（敬文园北楼）。红砖七层主体配白色窗框与空调外机，南侧红砖列柱门廊接灰石台阶与扶手；楼内创培空间（Maker Center）保留门楣标识。'
        : `${name}位于${area}生活区。步行起点在${court?'院内':'楼前'}，面向楼体。`,
    };
  });
}

export function prepareAtlas(scene, report, planSource, digest) {
  if (!Array.isArray(report?.components) || !Array.isArray(report.paths) || !Array.isArray(report.footprints)) {
    throw new Error('report.json 缺少 components、paths 或 footprints。');
  }
  for (const {name,center,orientation} of report.components) {
    if (typeof name !== 'string' || center?.length !== 2 || !center.every(Number.isFinite)
      || (orientation !== undefined && !Number.isFinite(orientation))) {
      throw new Error('report.json 含无效的地物坐标。');
    }
  }
  const ground = boundaryFromPlan(planSource);
  // Split the teaching blocks at their walk-through bays. The footprint,
  // navigation and sightline tests then all agree about what is open.
  const features = report.components.map(featureFor).filter(Boolean).flatMap(part=>{
    const wing=(x,y,w,d)=>({...part,center:[x,y],width:w,depth:d,angle:0});
    if (part.name==='博才楼') return [wing(711,210.7,18,35.4),wing(712.1,267.45,22.6,10.6),wing(711,278.875,18,12.25)];
    if (part.name==='博识楼') return [wing(724.75,165,52.5,20),wing(797.25,165,52.5,20)];
    if (part.name==='博识楼 · 纵向连廊') return [];
    return [part];
  });
  for (const [name,x,y,width,depth] of report.footprints) {
    if (/^博[闻学]楼 · [东西]折翼$/.test(name)) features.push({name,center:[x,y],width,depth,angle:0,kind:'academic'});
  }
  const plazaObstacles = scene.meshes.flatMap((entry) => {
    if (/弧形浮雕屏|石脚木座椅/.test(entry.name)) return groundObstacles(entry);
    if (/双头步行灯|三枝庭灯|南缘路锥/.test(entry.name)) return groundObstacles(entry,true);
    if (entry.name.includes('双斗果皮箱')) return groundObstacles(entry);
    return [];
  });
  // The canteen glazing cantilevers over the doorways. Keep the roof
  // footprint for the map but let visitors reach the actual ground-floor doors.
  const recessed = new Set(['五食堂','六食堂']);
  const overhangs = [], porches = [];
  for (const {name,center:[x,y],width:w,depth:d,angle:a} of features.filter(f=>recessed.has(f.name))) {
    const c=Math.cos(a), s=Math.sin(a);
    const box=(u,v,W,D)=>[x+c*u-s*v,y+s*u+c*v,W,D,a];
    const six=name==='六食堂', cut=six?2:Math.min(3.25,.23*d), f=-d/2;
    const back=box(0,cut*.5,w,d-cut);
    porches.push(back);
    overhangs.push([...back,0,six?12.94:12.63,name]);
    if(six) {
      const half=w*.364, pitch=(2*half-.84)/3;
      for(const side of [-1,1]) {
        porches.push(box(side*(w/2+half)*.5,f+(cut+.58)*.5,w/2-half,cut-.58),
          box(side*(half-.28),f-.35,.09,2.08));
      }
      for(const k of [-1.5,-.5,.5,1.5]) porches.push(box(k*pitch,f+.65,.89,.89));
    } else {
      porches.push(box(w/2-.195,f+cut/2,.39,cut));
      for(let i=0;i<8;i++) porches.push(box((i-3.5)*(w-6.8)/8,f+.68,.78,.78));
    }
  }
  const indoor=report.components.find(({name})=>name==='室内运动中心');
  if (indoor?.volumes?.length) {
    for(const v of indoor.volumes) {
      porches.push(v.slice(0,5));
      overhangs.push([...v,indoor.name]);
    }
    recessed.add(indoor.name);
  }
  const stands = prepareGrounds(features);
  const courts = prepareCourts(scene.meshes);
  const vehicles = scene.meshes.filter(({name,p})=>/^小汽车[_ ·]/.test(name) && p).flatMap(parkedCarObstacles);
  const northernStone = scene.meshes.filter(({name})=>name.includes('北馆东门 · 镌字立石')).flatMap((entry)=>groundObstacles(entry));
  const occluders = buildingOccluders(features.filter(f=>!indoor?.volumes?.length||f.name!==indoor.name),report).map(row=> {
    if (recessed.has(row[7])) row[5]=row[7]==='五食堂'?3.38:3.86;
    return row;
  }).concat(overhangs,stands.occluders,vehicles,[
    [517,122,2.35,13,0,6.23,11.69,'石榴籽广场'],
    [532.235,178.46,21.79,3.47,0,3.69,7.49,'北区两楼连廊'],
    [548.525,171.665,11.05,17.81,0,0,9.7,'北区学术报告厅'],
    [624,216,18.08,27.3,0,6.86,19.1,'博学楼'],
    [624,286,18.08,27.3,0,6.86,19.1,'博闻楼'],
    [712.7,245.275,14.4,33.75,0,3.4,21.7,'博才楼'],
    [761,160,20.08,10.,0,6.46,14.8,'博识楼'],
    [734,239,9.96,100.,0,3.4,14.8,'博识楼 · 纵向连廊'],
    [559,24.75,7.65,35.55,0,4.77,10.02,'图书馆南北馆连廊'],
    [537.4,-12,14.85,5.26,0,4.86,8.85,'明德楼至南馆连廊'],
    [549.4,-64,38.4,2.65,0,4.27,5.7,'双堂过街连廊'],
    [470,-15.34,20.82,5.9,0,3.81,14.27,'明德楼'],
    [470,-68.77,20.82,5.9,0,3.81,14.27,'慧智楼'],
    [556.5,-38.4,24.32,8.1,0,0,13.68,'图书馆南馆与钟塔'],
  ]);
  const solids = features.filter(({kind,name}) => kind !== 'field' && name !== '风雨球场' && !recessed.has(name))
    .map(({center,width,depth,angle,ellipse}) => [...center, width, depth, angle, ellipse]).concat(details,porches,stands.solids,plazaObstacles,courts.barriers,northernStone,vehicles.map((box)=>box.slice(0,5)));
  if (solids.some((box) => !box.slice(0,5).every(Number.isFinite) || box[2] <= 0 || box[3] <= 0)) {
    throw new Error('建筑碰撞尺寸无效。');
  }
  const paths = report.paths.filter((row) => row.length === 3 && row[0]?.length === 2
    && row[1]?.length === 2 && row.flat().every(Number.isFinite) && row[2] > 0);
  if (paths.length !== report.paths.length) throw new Error('report.json 含无效道路。');
  const allTrees = scene.meshes.filter(({name}) =>
    /^(?:苗圃|乔木|树木)/.test(name) && !/bush|灌木|地被/i.test(name))
    .flatMap(({t}) => t.map(([x,y,,,sx]) => [x,y,Math.max(0.22, Math.min(0.61, Math.abs(sx)*0.38))]));
  const trees = allTrees.filter(([x,y]) => insidePolygon(x,y,ground.boundary));
  const main = scene.meshes.find(({name}) => /梦云湖\s*·\s*梦云湖水面/.test(name))
    ?? scene.meshes.find(({name}) => /梦云湖.*水面/.test(name));
  if (!main) throw new Error('场景缺少可识别的梦云湖水面。');
  const gardens = prepareGardens(scene.meshes);
  const waters = [water('梦云湖',main,triangles(main)),...gardens.waters];
  const bridges = scene.meshes.filter(({name}) => /栈桥.*(?:桥面|岸坡)/.test(name))
    .map((entry) => ({name:entry.name, surface:triangles(entry).filter(top)}));
  const centralDecks = scene.meshes.filter(({name}) => /圆台(?:石砌台基|同心铺地)|环湖(?:石板)?步道|民族团结碑广场与连接步道|跨区步行空间|平层步行轴|北区风雨球场基座|风雨球场篮球运动面(?:灰蓝|蓝)底红边|春晖广场 · 灰白石板铺装|博识楼 · 入口前庭 · 入口灰石铺面/.test(name));
  const walkSurfaces = [...bridges.flatMap(({surface}) => surface), ...centralDecks.flatMap((entry) => triangles(entry).filter(top))]
    .filter((tri) => Math.min(tri[2],tri[5],tri[8]) > 0.03);
  walkSurfaces.push(...gardens.paths,...courts.surfaces,...stands.surfaces);
  for (const entry of scene.meshes.filter(({name}) => /五食堂 · 砖石基座与柱廊铺地|六食堂 · 入口灰石台阶/.test(name))) {
    walkSurfaces.push(...triangles(entry).filter(t=>top(t)&&Math.max(t[2],t[5],t[8])<.41));
  }
  if (bridges.length < 3 || centralDecks.length < 2) throw new Error('栈桥或湖心圆台几何不完整。');

  const trianglesInScene = scene.meshes.reduce((sum,{p,t}) => sum + Math.floor(p.length/48)*t.length,0);
  const newGarden = scene.meshes.some(({name}) => name.includes('两翼半圆花坛'));
  const flowerbeds = [-1,1].map((side) => newGarden
    ? [605+side*21.45,-150.28,26.5*.94,26.5,side]
    : [605+side*18,-173,22,22,side]);
  const atlas = { digest, ...ground, features, solids, occluders, flowerbeds, paths, trees, walkSurfaces,
    riverCrossings:bridges, gardenCrossings:gardens.bridges, gardenPaths:gardens.paths,
    banks:gardens.banks, courts:courts.locations, waters, trianglesInScene };
  const nav = createNavigation(atlas);
  const places = [...landmarks,...dormLandmarks(report.components)].flatMap((place) => {
    const court = courts.locations.find(({name})=>name===place.court);
    const freshPond = gardens.waters.some(({name,retained})=>name==='映月潭' && !retained);
    if (place.optional && !(place.court ? court : freshPond)) return [];
    const matching = place.match && report.components.filter(({name}) => name === place.match || name.startsWith(place.match+' · '));
    if (matching && !matching.length) throw new Error(`report.json 找不到点位 ${place.name} 对应的地物。`);
    const anchor = court ? [...court.center,3] : place.anchor.slice();
    const base = court ? [court.start[0],court.start[1]+(court.name.includes('网球场')?3.1:0)] : place.start.slice();
    if (freshPond && place.id==='pond') {
      anchor.splice(0,3,460.1,250.2,.4);
      base.splice(0,2,443.75,238.35);
    }
    if (!court && place.name==='南区8栋') base[0]+=10;
    if (matching?.length === 1) {
      const [x,y] = matching[0].center;
      const dx = x - anchor[0], dy = y - anchor[1];
      const moved = Math.hypot(dx,dy);
      if (moved >= 8 && moved < 100) {
        anchor[0] = x; anchor[1] = y;
        base[0] += dx; base[1] += dy;
      }
    }
    if (!insidePolygon(anchor[0],anchor[1],atlas.boundary)) throw new Error(`点位超出校界：${place.name}。`);
    const target = court ? [court.start[0],court.center[1],2.55]
      : place.walkLook ?? [anchor[0] + ((court?.name ?? place.name)==='南区8栋' ? 14 : 0),anchor[1],Math.max(1,anchor[2]*.43)];
    const pose = walkPose(nav,base,target);
    if (!pose) throw new Error(`找不到 ${place.name} 附近视线开阔的步行起点。`);
    return [{ ...place, name:court?.name ?? place.name, anchor, ...pose }];
  });
  return { ...atlas, places };
}
