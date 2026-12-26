import { categories, featured, legacyDormIds, searchPlaces } from './places.js';
import { icon } from './icons.js';

const points = (coordinates) => coordinates.map(([x,y]) => `${x},${-y}`).join(' ');
const poly = (coordinates, fill, more = '') => `<polygon points="${points(coordinates)}" fill="${fill}" ${more}/>`;
const num = (value) => Math.round(value * 100) / 100;

export function getMapBounds(boundary) {
  const xs = boundary.map(([x]) => x), ys = boundary.map(([,y]) => y);
  return {
    x: Math.min(...xs) - 46, y: -Math.max(...ys) - 36,
    w: Math.max(...xs) - Math.min(...xs) + 92, h: Math.max(...ys) - Math.min(...ys) + 94,
  };
}

function building({width,depth,ellipse}) {
  if (ellipse) return `<ellipse rx="${width/2}" ry="${depth/2}"/>`;
  return `<rect x="${-width/2}" y="${-depth/2}" width="${width}" height="${depth}" rx="1.3"/>`;
}

export function drawFeature(feature) {
  const {name,kind,center:[x,y],angle,width,depth} = feature;
  const transform = `translate(${x} ${-y}) rotate(${num(-(angle ?? 0)*180/Math.PI)})`;
  let contents;
  if (name === '风雨球场') {
    const cells = [-21.9,-7.3,7.3,21.9].map((u) =>
      `<rect class="windcourt-cell" x="${u-6.5}" y="-14" width="13" height="28" rx=".35"/>`).join('');
    const strips = [-25,-15,-5,5,15,25].map((u) =>
      `<rect class="windcourt-strip" x="${u-0.95}" y="-19" width="1.9" height="38" rx=".3"/>`).join('');
    contents = `<g class="windcourt-map" data-court-count="4" data-strip-count="6">
      <rect x="${-width/2}" y="${-depth/2}" width="${width}" height="${depth}" rx="1.2" fill="#decab0" opacity=".95" stroke="#c9b795"/>
      <rect x="-29.2" y="-17.5" width="58.4" height="35" rx=".8" fill="#ae5a4a" opacity=".9"/>
      <g fill="#536575" stroke="#d7dfe1" stroke-width=".45">${cells}</g>
      <g fill="#aebab2" stroke="#6d7770" stroke-width=".4" opacity=".9">${strips}</g>
      <path d="M-29.2 0H29.2 M-21.9-14V14 M-7.3-14V14 M7.3-14V14 M21.9-14V14"
        fill="none" stroke="#d7dfe1" stroke-width=".42"/>
      <path d="M-30.7-18.5H-2.35 M2.35-18.5H30.7 M-30.7 18.5H30.7 M-30.7-18.5V-2.35 M-30.7 2.35V18.5 M30.7-18.5V-2.35 M30.7 2.35V18.5"
        fill="none" stroke="#5c6b52" stroke-width=".65" stroke-dasharray="1.4 1.1"/>
    </g>`;
  } else if (name === '北区排球·羽毛球场馆') {
    const localOutline = (feature.outline ?? []).map(([px,py]) => [px-x,py-y]);
    const sky = (feature.skylights ?? []).map(([sx,sy,w,d,a]) => {
      const rot = a ? ` rotate(${num(-a*180/Math.PI)})` : '';
      return `<g transform="translate(${num(sx-x)} ${num(y-sy)})${rot}"><rect class="northhall-skylight" x="${-w/2}" y="${-d/2}" width="${w}" height="${d}" rx=".3"/></g>`;
    }).join('');
    const tealPoly = (feature.teal ?? []).map(([px,py]) => [px-x,py-y]);
    contents = `<g class="northhall-map" data-skylights="${(feature.skylights ?? []).length}">
      <polygon points="${points(localOutline)}" fill="#8ca5b3" stroke="#e3ebef" stroke-width="1.3" stroke-linejoin="round"/>
      <g fill="#6a747b" stroke="#dce5ea" stroke-width=".4">${sky}</g>
      ${tealPoly.length ? `<polygon points="${points(tealPoly)}" fill="#3fb4a0" stroke="#dde8e5" stroke-width=".6"/>` : ''}
      <polygon points="${points(localOutline)}" fill="none" stroke="#e3ebef" stroke-width="1.1"/>
    </g>`;
  } else if (name === '北区乒乓球场') {
    const sky = [-15,15].flatMap((sx) => [-18,0,18].map((sy) =>
      `<rect class="bluehall-skylight" x="${sx-7}" y="${-sy-4}" width="14" height="8" rx=".4"/>`)).join('');
    contents = `<g class="bluehall-map" data-skylights="6">
      <rect x="${-width/2}" y="${-depth/2}" width="${width}" height="${depth}" rx="1.2" fill="#5e7898" stroke="#4f6885"/>
      <g fill="#5e707e" stroke="#dde4e8" stroke-width=".4">${sky}</g>
    </g>`;
  } else if (name.includes('田径场')) {
    contents = `<rect x="-91" y="-49" width="182" height="98" rx="48" fill="#bb7c69" stroke="#f8e4cd" stroke-width="2"/>
      <rect x="-82" y="-39" width="164" height="78" rx="39" fill="#8bb176" stroke="#d8b79d" stroke-width="1.8"/>
      <rect x="-54" y="-33" width="108" height="66" fill="#91b67a" stroke="#e5eed6" stroke-width="1.1"/>
      <path d="M0-33v66M-54-13h14v26h-14M54-13H40v26h14" fill="none" stroke="#e5eed6" stroke-width="1"/>
      <circle r="8.8" fill="none" stroke="#e5eed6" stroke-width="1.1"/>`;
  } else if (kind === 'field') {
    const color = name === '网球场' ? '#6d98a2' : '#87a899';
    contents = `<rect x="-8" y="-14" width="16" height="28" rx="1" fill="${color}" stroke="#e5ead8" stroke-width="1.1"/>
      <path d="M-8 0H8" stroke="#e5ead8" stroke-width=".8"/>`;
  } else {
    const color = {dorm:'#acb6a6',residence:'#bdc3b2',canteen:'#ceb49b',landmark:'#b69479',
      academic:'#c3ae98',office:'#9daead',hall:'#bc9b86'}[kind] ?? '#b6bbaa';
    contents = `<g fill="${color}" stroke="#6476658c" stroke-width="1">${building(feature)}</g>`;
  }
  return `<g transform="${transform}">${contents}</g>`;
}

function mapArt(atlas, bounds, detailed) {
  const road = (width,filter) => atlas.paths.filter(filter)
    .map(([a,b,w]) => `<polyline points="${points([a,b])}" stroke-width="${Math.max(1, w*width)}"/>`).join('');
  const paths = `<g fill="none" stroke-linejoin="round" stroke-linecap="round">
    <g stroke="#6b837862">${road(.95, ([,,w]) => w > 4)}</g>
    <g stroke="#edf0e1">${road(.58, ([,,w]) => w <= 16)}</g>
    <g stroke="#879890">${road(.66, ([,,w]) => w > 16)}</g>
  </g>`;
  const trees = atlas.trees.filter((_, i) => i%(detailed ? 2 : 6) === 0)
    .map(([x,y], i) => `<circle cx="${num(x)}" cy="${num(-y)}" r="${2+i%3}" fill="${i%3===0 ? '#7c9e75' : '#97b384'}" opacity=".64"/>`).join('');
  const waters = atlas.waters.map(({edge}) => poly(edge,'#76a8a0','stroke="#b2ccab" stroke-width="4" stroke-linejoin="round"')).join('');
  const artCourt = ({name,cells,outline,bounds:[x0,y0,x1,y1]}) => {
    const color = name.includes('篮球场') ? '#56846b' : '#616d97';
    return `<g fill="${color}" stroke="#e6eadc" stroke-width="1">
      ${poly(outline ?? [[x0,y0],[x1,y0],[x1,y1],[x0,y1]],outline?'#a65f52':color,'opacity=".65" stroke="#547b83"')}
      ${cells.map(([l,f,r,b])=>`<rect x="${l}" y="${-b}" width="${r-l}" height="${b-f}" rx=".7"/>
        <path d="M${l} ${-(b+f)/2}H${r}"/>`).join('')}
    </g>`;
  };
  const decks = [...atlas.riverCrossings,...atlas.gardenCrossings].flatMap(({surface}) => surface);
  if (!atlas.gardenCrossings.length) decks.push(...atlas.gardenPaths);
  const crossing = decks.map((tri) => `M${tri[0]} ${-tri[1]}L${tri[3]} ${-tri[4]} ${tri[6]} ${-tri[7]}Z`).join('');
  const title = detailed ? `<g fill="#526b5b" font-family="sans-serif" font-size="17" letter-spacing="3">
      <text x="53" y="-480" transform="rotate(-58 53 -480)">北区</text>
      <text x="-162" y="94">南区</text>
      <text x="417" y="227" letter-spacing="4">大件路文星段</text>
    </g>
    <g transform="translate(-218 -586)" fill="#315848" font-family="sans-serif" font-size="16" text-anchor="middle">
      <path d="M0-24 8-3 0-8-8-3Z"/><text y="17">北区</text>
    </g>
    <g transform="translate(785 -615)" fill="#415c4a" font-family="sans-serif" font-size="14" text-anchor="middle">
      <path d="M-50-4v8m0-4H50m0-4v8" fill="none" stroke="#4d6655" stroke-width="1.8"/><text y="21">100 米</text>
    </g>` : '';
  return `<svg viewBox="${bounds.x} ${bounds.y} ${bounds.w} ${bounds.h}" aria-hidden="true">
    <rect x="${bounds.x}" y="${bounds.y}" width="${bounds.w}" height="${bounds.h}" fill="#e8edde"/>
    ${poly(atlas.boundary,'#c9d9b6','stroke="#829e80" stroke-width="2.2" stroke-linejoin="round"')}
    <rect x="-170" y="-135.5" width="1018" height="27" rx="2" fill="#82948a"/>
    <path d="M-170-122H848" stroke="#edf0dd" stroke-dasharray="8 6" fill="none" stroke-width="1.2"/>
    <rect x="96" y="-136" width="466" height="28" rx="2" fill="#d6c0a6" stroke="#a69e85" stroke-width="1"/>
    ${paths}
    ${trees}
    ${atlas.features.map(drawFeature).join('')}
    ${atlas.courts.map(artCourt).join('')}
    <g fill="#e6e5d9" stroke="#a4adae" stroke-width="2">
      <rect x="17" y="122" width="50" height="22"/><rect x="17" y="151" width="50" height="22"/>
    </g>
    ${waters}
    <path d="${crossing}" fill="#e5d3b4" stroke="#e5d3b4" stroke-width=".28"/>
    <circle cx="331" cy="46" r="10" fill="#dec9ae" stroke="#f0e2cc" stroke-width="1"/>
    <circle cx="605" cy="76" r="18" fill="none" stroke="#ba9c82" stroke-width="3"/>
    <rect x="579" y="190" width="52" height="7" rx="1.5" fill="#9b7863" transform="rotate(0 605 193)"/>
    ${title}
    <g class="map-current" opacity="0">
      <circle r="${detailed ? 11 : 29}" fill="#263f30" stroke="#f5e7ab" stroke-width="${detailed ? 3 : 7}"/>
      <path d="m0-24 10 22-10-5-10 5Z" fill="#faf1bd" stroke="#294334" stroke-width="2" transform="scale(${detailed ? 1 : 2.1})"/>
    </g>
  </svg>`;
}

const mapPriority = new Set(featured);
const overviewDorms = ['dorm-1','dorm-22','dorm-11','dorm-17'];
const clamp = (value,lo,hi) => Math.min(hi,Math.max(lo,value));

function separated(a,b,padding) {
  return a.x+a.w+padding<=b.x || b.x+b.w+padding<=a.x ||
    a.y+a.h+padding<=b.y || b.y+b.h+padding<=a.y;
}

// Use the plan's actual CSS pixel size. Some pins share only a few pixels on a phone.
export function layoutMapPins(places,bounds,{
  width,height,pinSize,selected='',focused='',query=false,reserved=[],top=0,bottom=height,
}) {
  const narrow = width<470;
  const maxCount = query ? places.length : narrow ? 22 : places.length;
  const spacing = narrow ? 8 : 7;
  const padding = pinSize/2+7;
  const left = padding, right = width-padding;
  const upper = top+padding, lower = bottom-padding;
  if (right<left || lower<upper) return [];
  const offsetLimit = query ? 45 : narrow ? 25 : 38;
  const dormPins = overviewDorms.slice(0,narrow ? 2 : overviewDorms.length);
  selected = legacyDormIds[selected] ?? selected;
  const geometries = places.flatMap((place,i) => {
    const priority = place.id===focused ? 400 : place.id===selected ? 300
      : mapPriority.has(place.id) ? 200 : dormPins.includes(place.id) ? 100 : 0;
    if (!query && place.dormNumbers && priority===0) return [];
    const [wx,wy] = place.anchor;
    return [{
      id:place.id,
      x:(wx-bounds.x)/bounds.w*width, y:(-wy-bounds.y)/bounds.h*height,
      priority,i,
    }];
  }).sort((a,b)=>b.priority-a.priority || a.i-b.i);
  const layout = [];
  for (const point of geometries) {
    if (layout.length>=maxCount) break;
    const rings = Math.ceil(offsetLimit/7);
    let chosen;
    for (let ring=0; ring<=rings && !chosen; ring++) {
      const count = ring ? 12 : 1;
      const radius = Math.min(offsetLimit,ring*7);
      for (let i=0; i<count; i++) {
        const angle = i/count*Math.PI*2-Math.PI/2;
        const x = clamp(point.x+radius*Math.cos(angle),left,right);
        const y = clamp(point.y+radius*Math.sin(angle),upper,lower);
        if (point.priority<300 && Math.hypot(x-point.x,y-point.y)>offsetLimit+.001) continue;
        const box = {x:x-pinSize/2,y:y-pinSize/2,w:pinSize,h:pinSize};
        if (reserved.some((rect)=>!separated(box,rect,5))) continue;
        if (layout.some((other)=>!separated(box,other.box,spacing))) continue;
        chosen = {id:point.id,x,y,anchorX:point.x,anchorY:point.y,box};
        break;
      }
    }
    if (chosen) layout.push(chosen);
  }
  return layout;
}

export function nearestMapPin(layout,id,key) {
  const origin = layout.find((pin)=>pin.id===id);
  if (!origin) return undefined;
  const moves = {ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
  const [ux,uy] = moves[key] ?? [0,0];
  let best = Infinity, answer;
  for (const candidate of layout) {
    const dx = candidate.x-origin.x, dy = candidate.y-origin.y;
    const along = dx*ux+dy*uy;
    if (along<=1) continue;
    const across = dy*ux-dx*uy;
    const score = along + 2.8*Math.abs(across);
    if (score<best) { best = score; answer = candidate.id; }
  }
  return answer;
}

export function createMaps(atlas, onSelect, getEvidence = () => ({label:'模型近似', tone:'approximate'})) {
  const compact = document.querySelector('#mini-plan');
  const large = document.querySelector('#large-plan');
  const index = document.querySelector('#index-list');
  const search = document.querySelector('#search');
  const status = document.querySelector('#search-status');
  const bounds = getMapBounds(atlas.boundary);
  compact.innerHTML = mapArt(atlas,bounds,false);
  large.innerHTML = mapArt(atlas,bounds,true);
  large.style.setProperty('--map-ratio',bounds.w/bounds.h);
  const heading = [compact,large].map((el) => el.querySelector('.map-current'));
  const markerLayer = document.createElement('div');
  markerLayer.className = 'map-points';
  markerLayer.setAttribute('role','group');
  markerLayer.setAttribute('aria-label','地图地点，使用方向键浏览');
  large.append(markerLayer);
  const connectors = document.createElementNS('http://www.w3.org/2000/svg','svg');
  connectors.setAttribute('aria-hidden','true');
  Object.assign(connectors.style,{position:'absolute',inset:'0',width:'100%',height:'100%',pointerEvents:'none'});
  markerLayer.append(connectors);
  const pins = new Map(), ids = new Map();
  let active = '', roving = '', frame = 0, layout = [];
  let matches = atlas.places;
  let listButtons = new Map();
  for (const place of atlas.places) {
    const button = document.createElement('button');
    const group = categories[place.category];
    button.type = 'button';
    button.className = 'map-pin';
    button.title = place.name;
    button.setAttribute('aria-label',place.name);
    button.style.setProperty('--mark',group.color);
    button.hidden = true;
    button.tabIndex = -1;
    button.innerHTML = icon(place.icon ?? group.icon);
    button.addEventListener('click',() => onSelect(place.id));
    markerLayer.append(button);
    pins.set(place.id,button);
    ids.set(button,place.id);
  }

  function scheduleLayout() {
    if (!frame) frame = requestAnimationFrame(drawPins);
  }

  function setTabstop(id) {
    pins.get(roving)?.setAttribute('tabindex','-1');
    roving = id ?? '';
    pins.get(roving)?.setAttribute('tabindex','0');
  }

  function drawPins() {
    frame = 0;
    const rect = large.getBoundingClientRect();
    const {width,height} = rect;
    if (!width || !height) return;
    const stage = large.parentElement.getBoundingClientRect();
    const dialog = large.closest('dialog');
    const head = dialog?.querySelector('.dialog-head')?.getBoundingClientRect();
    const reserved = [...(dialog?.querySelectorAll('.map-source, .map-index') ?? [])].map((element) => {
      const r = element.getBoundingClientRect();
      return {x:r.left-rect.left,y:r.top-rect.top,w:r.width,h:r.height};
    });
    const sample = pins.values().next().value;
    const computed = sample ? getComputedStyle(sample) : null;
    const pinSize = Math.max(parseFloat(computed?.width)||0,parseFloat(computed?.height)||0,20);
    const focused = ids.get(document.activeElement) ?? document.activeElement?.dataset?.mapPlace;
    const top = Math.max(0,stage.top-rect.top,(head?.bottom ?? rect.top)-rect.top);
    const bottom = Math.min(height,stage.bottom-rect.top);
    layout = layoutMapPins(matches,bounds,{
      width,height,pinSize,selected:active,focused,query:Boolean(search.value.trim()),reserved,top,bottom,
    });
    const byID = new Map(layout.map((p)=>[p.id,p]));
    const lines = [];
    for (const [id,button] of pins) {
      const point = byID.get(id);
      button.hidden = !point;
      if (!point) continue;
      button.style.left = `${point.x/width*100}%`;
      button.style.top = `${point.y/height*100}%`;
      const {anchorX,anchorY,x,y} = point;
      if (anchorY>top+2 && anchorY<bottom-2 && Math.hypot(anchorX-x,anchorY-y)>3) {
        const stroke = id===active ? '#594719' : '#254635';
        lines.push(`<path d="M${num(anchorX)} ${num(anchorY)}L${num(x)} ${num(y)}" stroke="${stroke}" stroke-width="1" opacity=".67"/>`);
        lines.push(`<circle cx="${num(anchorX)}" cy="${num(anchorY)}" r="1.7" fill="${stroke}"/>`);
      }
    }
    connectors.setAttribute('viewBox',`0 0 ${width} ${height}`);
    connectors.innerHTML = lines.join('');
    setTabstop(byID.has(focused) ? focused : byID.has(active) ? active : layout[0]?.id);
  }

  markerLayer.addEventListener('focusin',(event) => {
    if (ids.has(event.target)) setTabstop(ids.get(event.target));
  });
  markerLayer.addEventListener('keydown',(event) => {
    const id = ids.get(event.target);
    if (!id || !(event.key.startsWith('Arrow') || event.key==='Home' || event.key==='End')) return;
    event.preventDefault();
    const next = event.key==='Home' ? layout[0]?.id : event.key==='End' ? layout.at(-1)?.id
      : nearestMapPin(layout,id,event.key);
    pins.get(next)?.focus();
  });
  const resize = new ResizeObserver(scheduleLayout);
  resize.observe(large);
  if (large.parentElement) resize.observe(large.parentElement);

  function renderIndex() {
    matches = searchPlaces(atlas.places,search.value);
    scheduleLayout();
    index.replaceChildren();
    listButtons = new Map();
    const grouped = Object.entries(categories).map(([key,group]) => ({
      key, group, places: matches.filter(({category}) => category===key),
    })).filter(({places}) => places.length);
    if (search.value.trim()) {
      grouped.sort((a,b) => matches.indexOf(a.places[0])-matches.indexOf(b.places[0]));
    }
    for (const {key,group,places} of grouped) {
      const section = document.createElement('section');
      section.className = 'index-group';
      const title = document.createElement('h3');
      title.textContent = group.name;
      section.append(title);
      for (const place of places) {
        const button = document.createElement('button');
        button.type = 'button';
        button.dataset.mapPlace = place.id;
        button.style.setProperty('--mark',group.color);
        button.innerHTML = icon(place.icon ?? group.icon);
        button.setAttribute('aria-label',place.name);
        button.append(document.createTextNode(place.name));
        const evidence = getEvidence(place) ?? {label:'模型近似', tone:'approximate'};
        const badge = document.createElement('small');
        badge.className = 'index-evidence';
        badge.id = `map-evidence-${place.id}`;
        badge.dataset.tone = evidence.tone ?? 'approximate';
        badge.textContent = evidence.label ?? '模型近似';
        button.setAttribute('aria-describedby',badge.id);
        button.append(badge);
        button.setAttribute('aria-pressed',String(place.id === active));
        button.addEventListener('click',() => onSelect(place.id));
        listButtons.set(place.id,button);
        section.append(button);
      }
      index.append(section);
    }
    if (!matches.length) {
      const message = document.createElement('p');
      message.className = 'no-results';
      message.textContent = '没有找到地点，换个名称试试。';
      index.append(message);
    }
    status.textContent = matches.length ? `找到 ${matches.length} 处地点` : '没有找到地点';
  }

  search.addEventListener('input', renderIndex);
  index.addEventListener('focusin',scheduleLayout);
  index.addEventListener('focusout',scheduleLayout);
  search.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') listButtons.values().next().value?.click();
    if (event.key === 'ArrowDown') {
      event.preventDefault();
      listButtons.values().next().value?.focus();
    }
  });
  renderIndex();

  function select(id) {
    id = legacyDormIds[id] ?? id;
    for (const collection of [pins,listButtons]) {
      collection.get(active)?.setAttribute('aria-pressed','false');
      collection.get(id)?.setAttribute('aria-pressed','true');
    }
    active = id;
    scheduleLayout();
  }

  function point(x,y,yaw) {
    const visible = x > bounds.x && x < bounds.x+bounds.w && -y > bounds.y && -y < bounds.y+bounds.h;
    const transform = `translate(${num(x)} ${num(-y)}) rotate(${num(yaw*180/Math.PI)})`;
    for (const node of heading) {
      node.setAttribute('opacity',visible ? '1' : '0');
      if (visible) node.setAttribute('transform',transform);
    }
  }

  return { select, point, focus:() => search.focus() };
}
