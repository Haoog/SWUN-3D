const SVG_NS = 'http://www.w3.org/2000/svg';
const clamp01 = (value) => Math.max(0, Math.min(1, value));

export function loaderGeometry(boundary, places = []) {
  const points = (Array.isArray(boundary) ? boundary : [])
    .filter((point) => Array.isArray(point) && Number.isFinite(point[0]) && Number.isFinite(point[1]))
    .map(([x, y]) => [Number(x), Number(y)]);
  if (points.length < 3) return null;
  const xs = points.map(([x]) => x);
  const ys = points.map(([, y]) => y);
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);
  const width = Math.max(1, maxX - minX);
  const height = Math.max(1, maxY - minY);
  const padX = width * 0.08;
  const padY = height * 0.08;
  let perimeter = 0;
  for (let index = 0; index < points.length; index += 1) {
    const [x, y] = points[index];
    const [nextX, nextY] = points[(index + 1) % points.length];
    perimeter += Math.hypot(nextX - x, nextY - y);
  }
  const anchors = (Array.isArray(places) ? places : [])
    .map((place) => place?.anchor)
    .filter((anchor) => Array.isArray(anchor) && Number.isFinite(anchor[0]) && Number.isFinite(anchor[1]))
    .map(([x, y]) => [Number(x), Number(y)]);
  return {
    viewBox: `${minX - padX} ${minY - padY} ${width + padX * 2} ${height + padY * 2}`,
    points: points.map(([x, y]) => `${x},${y}`).join(' '),
    perimeter,
    anchors,
  };
}

function svgNode(name, attributes = {}) {
  const node = document.createElementNS(SVG_NS, name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, String(value));
  return node;
}

export function createLoaderView(loading, atlas, { reducedMotion = false } = {}) {
  const planHost = loading.querySelector('.loader-plan');
  const track = loading.querySelector('.load-track');
  const fill = loading.querySelector('.load-fill');
  const percent = loading.querySelector('.load-percent');
  const status = loading.querySelector('.loader-status');
  const geometry = loaderGeometry(atlas.boundary, atlas.places);
  let boundary = null;
  let dots = [];
  let known = false;
  let stage = 'loading';
  let target = 0;
  let frame = 0;
  let renderedPercent = -1;

  if (planHost && geometry) {
    const [, , viewWidth, viewHeight] = geometry.viewBox.split(' ').map(Number);
    planHost.style.setProperty('--plan-ratio', String(viewWidth / viewHeight));
    const svg = svgNode('svg', {
      viewBox: geometry.viewBox,
      preserveAspectRatio: 'xMidYMid meet',
      'aria-hidden': 'true',
      focusable: 'false',
    });
    boundary = svgNode('polygon', {
      class: 'loader-boundary',
      points: geometry.points,
      'vector-effect': 'non-scaling-stroke',
    });
    boundary.style.strokeDasharray = String(geometry.perimeter);
    boundary.style.strokeDashoffset = String(geometry.perimeter);
    svg.append(boundary);
    const pointsGroup = svgNode('g', { class: 'loader-places' });
    dots = geometry.anchors.map(([x, y]) => {
      const dot = svgNode('circle', {
        class: 'loader-place',
        cx: x,
        cy: y,
        r: 2.2,
      });
      dot.style.opacity = '0';
      pointsGroup.append(dot);
      return dot;
    });
    svg.append(pointsGroup);
    planHost.replaceChildren(svg);

    const updatePlaceRadius = () => {
      const width = svg.getBoundingClientRect().width;
      if (!(width > 0)) return;
      const scale = width / viewWidth;
      const radius = Math.max(2.2, 1.8 / scale).toFixed(2);
      dots.forEach((dot) => dot.setAttribute('r', radius));
    };
    updatePlaceRadius();
    window.addEventListener('resize', updatePlaceRadius);
    window.addEventListener('orientationchange', updatePlaceRadius);
    if (typeof ResizeObserver === 'function') {
      new ResizeObserver(updatePlaceRadius).observe(planHost);
    }
  }

  function paint(next) {
    const progress = clamp01(next);
    const visible = reducedMotion ? 1 : progress;
    if (boundary && geometry) {
      boundary.style.strokeDashoffset = String(geometry.perimeter * (1 - visible));
    }
    if (dots.length) {
      const revealed = visible * dots.length;
      dots.forEach((dot, index) => {
        dot.style.opacity = String(clamp01(revealed - index) * 0.20);
      });
    }
    if (!known) return;
    const value = Math.round(progress * 100);
    if (fill) fill.style.transform = `scaleX(${progress})`;
    if (percent) percent.textContent = `${value}%`;
    if (track && value !== renderedPercent) {
      renderedPercent = value;
      track.setAttribute('aria-valuenow', String(value));
      track.setAttribute('aria-valuetext', `校园加载进度 ${value}%`);
    }
  }

  function flush() {
    frame = 0;
    paint(target);
  }

  function setProgress(value) {
    target = Math.max(target, clamp01(Number(value) || 0));
    if (!frame) frame = requestAnimationFrame(flush);
  }

  function immediateProgress(value) {
    target = Math.max(target, clamp01(Number(value) || 0));
    if (frame) {
      cancelAnimationFrame(frame);
      frame = 0;
    }
    paint(target);
  }

  function setKnown(next) {
    known = Boolean(next);
    loading.classList.toggle('is-indeterminate', !known);
    if (!track) return;
    if (known) {
      track.removeAttribute('aria-valuetext');
    } else {
      track.removeAttribute('aria-valuenow');
      track.setAttribute('aria-valuetext', '正在载入三维校园');
      if (percent) percent.textContent = '';
      immediateProgress(1);
    }
  }

  function setStage(next) {
    stage = next;
    if (status) {
      status.textContent = stage === 'building' ? '正在生成场景'
        : stage === 'ready' ? '即将展开' : '正在载入三维校园';
    }
    if (stage === 'ready') immediateProgress(1);
  }

  return {
    setKnown,
    setProgress,
    setStage,
    complete: () => immediateProgress(1),
  };
}
