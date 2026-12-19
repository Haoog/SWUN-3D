export const roomEntries = {
  reading: { placeId:'north-lib', building:'图书馆北馆', button:'进入阅览室', title:'弧窗阅览室' },
  lecture: { placeId:'zhiyuan', building:'智远楼', button:'进入阶梯教室', title:'阶梯教室' },
};

export const ROOM_EYE_HEIGHT = 1.64;
const BODY = .29;
const MAX_RISE = .295;
const MAX_STRIDE = .14;

const tuple = (value,length) => Array.isArray(value) && value.length===length && value.every(Number.isFinite);
const rectangle = (value,length) => tuple(value,length) && value[0]<value[2] && value[1]<value[3];

export function createRoomNavigation({bounds,blocks,steps}) {
  const [left,front,right,back] = bounds;

  function surfaceAt(x,y) {
    if (x<left+BODY || x>right-BODY || y<front+BODY || y>back-BODY) return null;
    for (const [x0,y0,x1,y1] of blocks) {
      // Rounded expansion gives the walker clearance around furniture corners.
      const dx = x-Math.min(x1,Math.max(x0,x));
      const dy = y-Math.min(y1,Math.max(y0,y));
      if (dx*dx+dy*dy < BODY*BODY) return null;
    }
    let height = 0;
    for (const [x0,y0,x1,y1,z] of steps) {
      if (x>=x0 && x<=x1 && y>=y0 && y<=y1) height = Math.max(height,z);
    }
    return height;
  }

  function advance(current,dx,dy) {
    let {x,y,z} = current;
    const strideCount = Math.max(1,Math.ceil(Math.hypot(dx,dy)/MAX_STRIDE));
    const sx = dx/strideCount, sy = dy/strideCount;
    function step(px,py) {
      const next = surfaceAt(px,py);
      if (next===null || Math.abs(next-z)>MAX_RISE) return false;
      x = px; y = py; z = next;
      return true;
    }
    for (let i=0; i<strideCount; i++) {
      if (step(x+sx,y+sy)) continue;
      if (sx) step(x+sx,y);
      if (sy) step(x,y+sy);
    }
    return {x,y,z};
  }

  return { surfaceAt, advance };
}

export function validateRoom(meta,id) {
  if (!meta || meta.id!==id || typeof meta.name!=='string' || !meta.name.trim() ||
      typeof meta.intro!=='string' || !meta.intro.trim() || !rectangle(meta.bounds,4) ||
      !tuple(meta.spawn,3) || !tuple(meta.look,3) ||
      !Array.isArray(meta.blocks) || !meta.blocks.every((item)=>rectangle(item,4)) ||
      !Array.isArray(meta.steps) || !meta.steps.every((item)=>rectangle(item,5) && item[4]>=0)) {
    throw new Error('rooms.json 的名称、起点、朝向或碰撞数据无效。');
  }
  const [x,y,z] = meta.spawn;
  const standing = createRoomNavigation(meta).surfaceAt(x,y);
  const pointing = Math.hypot(meta.look[0]-x,meta.look[1]-y);
  if (standing===null || Math.abs(standing-z)>.035 || pointing<.15) {
    throw new Error('rooms.json 的步行起点不在可用的地面上。');
  }
  return { ...meta, spawn:[x,y,standing] };
}

export function createRoomCache(load, instantiate) {
  let version = 0;
  let cached;
  return {
    async open(entry) {
      const ticket = ++version;
      if (cached?.id===entry.id) return cached.value;
      cached?.value.dispose();
      cached = undefined;
      const data = await load(entry);
      if (ticket!==version) return null;
      const value = instantiate(entry,data);
      cached = {id:entry.id,value};
      return value;
    },
    cancel() { version++; },
  };
}
