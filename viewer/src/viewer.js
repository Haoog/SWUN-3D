import {
  AmbientLight, DirectionalLight, Fog, HemisphereLight, Mesh, PCFShadowMap,
  PlaneGeometry, Scene, ShadowMaterial, SRGBColorSpace, Vector3, WebGLRenderer,
} from 'three';
import { CampusCamera } from './camera.js';
import { createModel, loadScene } from './model.js';

const root = document.querySelector('#viewer');
const canvas = document.querySelector('#canvas');
const tools = document.querySelector('#tools');
const compass = document.querySelector('#compass-face');
const landmarks = document.querySelector('#landmarks');
const rail = document.querySelector('#rail-items');
const previous = document.querySelector('#previous');
const next = document.querySelector('#next');
const state = document.querySelector('#load-state');
const progress = document.querySelector('#load-message');
const announcement = document.querySelector('#announcement');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');

function setupLighting(scene, bounds, textureLimit) {
  const center = bounds.getCenter(new Vector3());
  const size = bounds.getSize(new Vector3());
  const radius = Math.max(20, size.length() / 2);
  const sunVector = new Vector3(-0.63, -0.44, 1.06).normalize();
  const sun = new DirectionalLight(0xfff7e9, 1.69);
  sun.position.copy(center).addScaledVector(sunVector, radius * 2.8);
  sun.target.position.copy(center);
  sun.castShadow = true;

  const right = new Vector3().crossVectors(new Vector3(0, 0, 1), sunVector).normalize();
  const up = new Vector3().crossVectors(sunVector, right);
  const halfExtent = (axis) => (Math.abs(axis.x) * size.x
    + Math.abs(axis.y) * size.y + Math.abs(axis.z) * size.z) / 2;
  const sx = halfExtent(right) + radius * 0.075;
  const sy = halfExtent(up) + radius * 0.075;
  const depth = halfExtent(sunVector) + radius * 0.16;
  const shadow = sun.shadow;
  shadow.camera.up.set(0, 0, 1);
  shadow.camera.left = -sx;
  shadow.camera.right = sx;
  shadow.camera.top = sy;
  shadow.camera.bottom = -sy;
  shadow.camera.near = Math.max(1, radius * 2.8 - depth);
  shadow.camera.far = radius * 2.8 + depth;
  shadow.camera.updateProjectionMatrix();
  const resolution = Math.min(textureLimit, root.clientWidth > 780 ? 3072 : 2048);
  shadow.mapSize.set(resolution, resolution);
  shadow.bias = -0.000075;
  shadow.normalBias = Math.max(0.025, radius / resolution * 0.50);
  shadow.radius = 2.8;
  shadow.intensity = 0.70;

  scene.add(sun, sun.target, new HemisphereLight(0xe9f4ff, 0xc9c9bb, 1.43),
    new AmbientLight(0xffffff, 0.19));

  const substrate = new Mesh(
    new PlaneGeometry(Math.max(size.x * 2.4, 100), Math.max(size.y * 2.4, 100)),
    new ShadowMaterial({ color: 0x68808b, opacity: 0.26, depthWrite: false }),
  );
  substrate.position.set(center.x, center.y, bounds.min.z - 0.14);
  substrate.receiveShadow = true;
  scene.add(substrate);
}

function openViewer(data) {
  let renderer;
  try {
    renderer = new WebGLRenderer({
      canvas,
      alpha: true,
      antialias: true,
      powerPreference: 'high-performance',
    });
  } catch {
    throw new Error('当前浏览器无法启动三维显示。请用支持 WebGL 2 的新版浏览器打开。');
  }
  renderer.setClearColor(0xddebf0, 0);
  renderer.outputColorSpace = SRGBColorSpace;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.needsUpdate = true;

  const { group, bounds, views } = createModel(data);
  const scene = new Scene();
  scene.add(group);
  scene.fog = new Fog(0xe0ecf0);
  setupLighting(scene, bounds, renderer.capabilities.maxTextureSize);

  let pendingFrame = 0;
  let available = true;
  let selected = 0;
  let isPanning = false;
  const panButton = tools.querySelector('[data-tool="pan"]');

  function invalidate() {
    if (available && !pendingFrame) pendingFrame = requestAnimationFrame(draw);
  }

  const camera = new CampusCamera(canvas, bounds, invalidate);

  function render() {
    const northRotation = camera.prepareFrame(scene.fog);
    compass.style.transform = `rotate(${northRotation}rad)`;
    renderer.render(scene, camera.camera);
  }

  function draw(now) {
    pendingFrame = 0;
    if (!available) return;
    camera.update(now);
    render();
  }

  function resize() {
    const width = Math.max(1, root.clientWidth);
    const height = Math.max(1, root.clientHeight);
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5,
      Math.sqrt(3_300_000 / (width * height)));
    if (renderer.getPixelRatio() !== dpr) renderer.setPixelRatio(dpr);
    renderer.setSize(width, height, false);
    camera.resize(width, height);
    invalidate();
  }

  function scrollBehavior() {
    return reducedMotion.matches ? 'instant' : 'smooth';
  }

  function reveal(button) {
    const parent = rail.getBoundingClientRect();
    const item = button.getBoundingClientRect();
    let delta = 0;
    if (item.left < parent.left) delta = item.left - parent.left;
    else if (item.right > parent.right) delta = item.right - parent.right;
    if (delta) rail.scrollBy({ left: delta, behavior: scrollBehavior() });
  }

  function select(index, animate = true) {
    if (index < 0 || index >= views.length) return;
    selected = index;
    buttons.forEach((button, i) => button.setAttribute('aria-pressed', String(i === selected)));
    camera.select(views[index], index === 0, animate && !reducedMotion.matches);
    if (animate) reveal(buttons[index]);
  }

  function updateRail() {
    const arrowsShown = landmarks.dataset.overflow === 'true';
    const arrowWidth = arrowsShown ? previous.offsetWidth + next.offsetWidth + 4 : 0;
    const overflow = rail.scrollWidth - rail.clientWidth - arrowWidth > 2;
    if (arrowsShown !== overflow) {
      landmarks.dataset.overflow = String(overflow);
      previous.hidden = !overflow;
      next.hidden = !overflow;
    }
    previous.disabled = rail.scrollLeft <= 2;
    next.disabled = rail.scrollLeft + rail.clientWidth >= rail.scrollWidth - 2;
  }

  const buttons = views.map(({ name }, index) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = name;
    button.addEventListener('click', () => select(index));
    rail.append(button);
    return button;
  });
  rail.addEventListener('keydown', (event) => {
    let index = buttons.indexOf(event.target);
    if (index < 0) return;
    if (event.key === 'ArrowLeft') index--;
    else if (event.key === 'ArrowRight') index++;
    else if (event.key === 'Home') index = 0;
    else if (event.key === 'End') index = buttons.length - 1;
    else return;
    event.preventDefault();
    index = Math.min(buttons.length - 1, Math.max(0, index));
    buttons[index].focus({ preventScroll: true });
    select(index);
  });
  rail.addEventListener('scroll', updateRail, { passive: true });
  previous.addEventListener('click', () => rail.scrollBy({
    left: -rail.clientWidth * 0.66, behavior: scrollBehavior(),
  }));
  next.addEventListener('click', () => rail.scrollBy({
    left: rail.clientWidth * 0.66, behavior: scrollBehavior(),
  }));

  function panMode() {
    isPanning = !isPanning;
    camera.setDragMode(isPanning);
    canvas.dataset.mode = isPanning ? 'pan' : 'rotate';
    panButton.setAttribute('aria-pressed', String(isPanning));
    panButton.title = isPanning ? '切回旋转（P）' : '切换平移（P）';
    announcement.textContent = isPanning ? '拖动可平移' : '拖动可旋转';
  }

  function snapshot() {
    if (!available) return;
    camera.interrupt();
    render();
    const image = document.createElement('canvas');
    image.width = canvas.width;
    image.height = canvas.height;
    const ctx = image.getContext('2d');
    const background = ctx.createLinearGradient(0, 0, image.width * 0.62, image.height);
    background.addColorStop(0, '#f4f9fb');
    background.addColorStop(1, '#c2d5df');
    ctx.fillStyle = background;
    ctx.fillRect(0, 0, image.width, image.height);
    ctx.drawImage(canvas, 0, 0);
    image.toBlob((file) => {
      if (!file) {
        announcement.textContent = '截图未能保存';
        return;
      }
      const url = URL.createObjectURL(file);
      const link = document.createElement('a');
      link.download = `西南民族大学-航空港校区-${views[selected].name.replace(/[\\/]/g, '／')}.png`;
      link.href = url;
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 30_000);
      announcement.textContent = '截图已导出';
    }, 'image/png');
  }

  const actions = {
    'zoom-in': () => camera.zoom(1.24),
    'zoom-out': () => camera.zoom(1 / 1.24),
    pan: panMode,
    reset: () => select(0),
    snapshot,
  };
  tools.addEventListener('click', (event) => {
    const button = event.target.closest('button[data-tool]');
    if (button) actions[button.dataset.tool]();
  });
  canvas.addEventListener('pointerdown', () => camera.interrupt(), { capture: true });
  canvas.addEventListener('wheel', () => camera.interrupt(), { capture: true, passive: true });
  canvas.addEventListener('keydown', (event) => {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const key = event.key.toLowerCase();
    switch (key) {
      case 'arrowleft': camera.keyboardMove(-1, 0, event.shiftKey || isPanning); break;
      case 'arrowright': camera.keyboardMove(1, 0, event.shiftKey || isPanning); break;
      case 'arrowup': camera.keyboardMove(0, 1, event.shiftKey || isPanning); break;
      case 'arrowdown': camera.keyboardMove(0, -1, event.shiftKey || isPanning); break;
      case '+':
      case '=': actions['zoom-in'](); break;
      case '-':
      case '−': actions['zoom-out'](); break;
      case '0':
      case 'home': actions.reset(); break;
      case 'p': if (!event.repeat) actions.pan(); break;
      case 's': if (!event.repeat) actions.snapshot(); break;
      default: return;
    }
    event.preventDefault();
  });

  canvas.addEventListener('webglcontextlost', (event) => {
    event.preventDefault();
    available = false;
    cancelAnimationFrame(pendingFrame);
    pendingFrame = 0;
    state.hidden = false;
    progress.textContent = '图形连接已中断，正在恢复';
  });
  canvas.addEventListener('webglcontextrestored', () => {
    available = true;
    state.hidden = true;
    renderer.shadowMap.needsUpdate = true;
    invalidate();
  });

  select(0, false);
  resize();
  render();
  tools.hidden = false;
  landmarks.hidden = false;
  state.hidden = true;
  updateRail();
  const resizeObserver = new ResizeObserver(() => { resize(); updateRail(); });
  resizeObserver.observe(root);
  // Font fallback can change the rail width after the first layout.
  const railObserver = new ResizeObserver(updateRail);
  railObserver.observe(landmarks);
}

async function initialize() {
  try {
    const payload = document.querySelector('#scene-data');
    const model = loadScene(payload.textContent.trim());
    payload.remove();
    const data = await model;
    await new Promise((resolve) => requestAnimationFrame(resolve));
    openViewer(data);
  } catch (error) {
    state.dataset.error = 'true';
    progress.textContent = error instanceof Error ? error.message : '无法打开校园模型。';
    console.error(error);
  }
}

initialize();
