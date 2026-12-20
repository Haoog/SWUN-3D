import { Vector3 } from 'three';
import { categories, featured } from './places.js';
import { icon } from './icons.js';
import { walkingSightlines } from './camera.js';

function overlaps(a,b,pad=0) {
  return a.x < b.x+b.w+pad && a.x+a.w+pad > b.x
    && a.y < b.y+b.h+pad && a.y+a.h+pad > b.y;
}

const offsets = [[0,-1],[-.55,-1],[.55,-1],[0,-2],[-.92,-2],[.92,-2],
  [-.72,-.2],[.72,-.2],[0,1],[-.55,1],[.55,1],[0,-3]];

export function placeLabels(sorted, reserved, width, height, limit) {
  const results = [];
  const dorms = [];
  for (const entry of sorted) {
    if (results.length >= limit) break;
    const {x,y,w,h} = entry;
    const dorm = entry.place?.dormNumbers;
    if (dorm && (dorms.length >= (width<650 ? 2 : 3) ||
        dorms.some(other=>Math.hypot(other.x-x,other.y-y)<64))) continue;
    if (results.some(({box}) => overlaps(box,{x:x-5,y:y-5,w:10,h:10}))) continue;
    for (const [dx,dy] of offsets) {
      const box = {
        x: Math.round(x-w/2+dx*(w+8)), y: Math.round(y+(dy>0 ? 15 : dy*(h+13))),
        w,h,
      };
      if (box.x < 9 || box.y < 8 || box.x+box.w > width-9 || box.y+box.h > height-8) continue;
      if (reserved.some((other) => overlaps(box,other,7))) continue;
      if (results.some(({box:other}) => overlaps(box,other,5))) continue;
      const obscuresAnchor = results.some(({x:ox,y:oy}) => overlaps(box,{x:ox-6,y:oy-6,w:12,h:12}));
      if (obscuresAnchor) continue;
      results.push({...entry,box});
      if (dorm) dorms.push(entry);
      break;
    }
  }
  return results;
}

export function walkingLabelVisible(blocksSight,eye,{anchor,match}) {
  if (!blocksSight) return true;
  if (blocksSight(eye,anchor,match)) return false;
  const [x,y,z] = anchor;
  if (blocksSight(eye,[x,y,z-.7],match)) return false;
  const dx = x-eye[0], dy = y-eye[1];
  const margin = .55/Math.max(1,Math.hypot(dx,dy));
  return !blocksSight(eye,[x+dy*margin,y-dx*margin,z],match)
    && !blocksSight(eye,[x-dy*margin,y+dx*margin,z],match);
}

export function placeLabelEligible(place,active,walking,range=Infinity) {
  if (active) return !(place.eyeLevel && walking);
  return !place.dormNumbers || range <= (walking ? 85 : 180);
}

export function labelLimit(mode,width,distance) {
  const narrow = width<650;
  if (mode==='walk') return narrow ? 4 : 6;
  if (distance>530) return narrow ? 3 : 6;
  return narrow ? 4 : 8;
}

export function createLabels(container, places, onSelect) {
  const viewport = container.parentElement;
  const occluders = '.masthead, .sightline, .mini-map, .navigation, .walk-pad, .tour-progress, #lighting, #more';
  const major = new Set(featured);
  const project = new Vector3();
  const world = new Vector3();
  const coarse = matchMedia('(pointer: coarse)');
  let reserved = [];
  let enabled = true;
  let observation = false;
  const marks = places.map((place) => {
    const group = categories[place.category];
    const mark = document.createElement('div');
    mark.className = 'world-marker';
    mark.style.setProperty('--mark',group.color);
    mark.innerHTML = `<span class="stem"></span><span class="dot"></span>
      <button type="button" class="marker-button">${icon(place.icon ?? group.icon)}</button>`;
    const button = mark.querySelector('button');
    button.append(document.createTextNode(place.name));
    button.addEventListener('click',() => onSelect(place.id));
    container.append(mark);
    mark.hidden = true;
    return { place, mark, button, stem:mark.querySelector('.stem') };
  });

  function measure() {
    const rect = viewport.getBoundingClientRect();
    reserved = [...viewport.querySelectorAll(occluders)].filter((el) => el.getClientRects().length)
      .map((el) => el.getBoundingClientRect())
      .map(({left,top,width,height}) => ({x:left-rect.left,y:top-rect.top,w:width,h:height}));
  }

  function setEnabled(next) {
    enabled = next;
    container.hidden = !enabled;
    if (!enabled) marks.forEach(({mark}) => { mark.hidden = true; });
  }

  function setObservation(next) {
    observation = next;
    if (observation) marks.forEach(({mark}) => { mark.hidden = true; });
  }

  function draw(camera,selected,mode,width,height,distance) {
    if (!enabled || observation) {
      marks.forEach(({mark}) => { mark.hidden = true; });
      return;
    }
    const narrow = width<650;
    const walking = mode==='walk';
    const overview = !walking && distance>530;
    const candidates = [];
    const blocksSight = walking ? walkingSightlines(camera) : null;
    const eye = blocksSight ? camera.position.toArray() : null;
    camera.updateMatrixWorld();
    for (const item of marks) {
      const {place,button} = item;
      const active = selected===place.id;
      world.fromArray(place.anchor);
      const range = world.distanceTo(camera.position);
      if (!placeLabelEligible(place,active,walking,range)) continue;
      if (!active && (walking && range>170 || overview && !major.has(place.id))) continue;
      if (walking && range<6) continue;
      project.copy(world).project(camera);
      if (Math.abs(project.x)>.985 || Math.abs(project.y)>.98 || project.z< -1 || project.z>1) continue;
      if (!walkingLabelVisible(blocksSight,eye,place)) continue;
      const x = (project.x+1)*width/2, y = (1-project.y)*height/2;
      if (reserved.some(({x:bx,y:by,w,h}) => x>bx && x<bx+w && y>by && y<by+h)) continue;
      const w = 38 + Array.from(place.name).length * 13;
      const h = coarse.matches ? 36 : 31;
      button.setAttribute('aria-pressed',String(active));
      candidates.push({...item,x,y,w,h,
        far:!active && range>(walking?90:420),
        rank:(active?4000:0)+(major.has(place.id)?800:0)-range/6});
    }
    candidates.sort((a,b) => b.rank-a.rank);
    const placed = placeLabels(candidates,reserved,width,height,labelLimit(mode,width,distance));
    const visible = new Set(placed.map(({mark}) => mark));
    marks.forEach(({mark}) => { if (!visible.has(mark)) mark.hidden = true; });
    for (const {mark, button, stem, box, x, y, rank, far} of placed) {
      mark.hidden = false;
      mark.classList.toggle('world-marker-far', Boolean(far));
      mark.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0)`;
      mark.style.zIndex = String(Math.max(1,Math.min(250,Math.round(rank))));
      button.style.left = `${box.x-x}px`;
      button.style.top = `${box.y-y}px`;
      const dx = box.x+box.w/2-x;
      const dy = (box.y<y ? box.y+box.h : box.y)-y;
      stem.style.height = `${Math.hypot(dx,dy)}px`;
      stem.style.transform = `rotate(${Math.atan2(-dx,dy)}rad)`;
    }
  }

  return { draw, measure, setEnabled, setObservation };
}
