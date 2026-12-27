import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { loaderGeometry } from '../src/loader.js';

const root = fileURLToPath(new URL('..', import.meta.url));
const html = await readFile(join(root, 'index.html'), 'utf8');
const style = await readFile(join(root, 'style.css'), 'utf8');
const main = await readFile(join(root, 'src', 'main.js'), 'utf8');
const loaderSource = await readFile(join(root, 'src', 'loader.js'), 'utf8');

test('校界图纸按外接框加 8% 留白生成，并计算闭合周长', () => {
  assert.equal(loaderGeometry([], []), null);
  const geometry = loaderGeometry(
    [[0, 0], [100, 0], [100, 50], [0, 50]],
    [{ anchor: [20, 30, 4] }, { anchor: [80, 40, 1] }],
  );
  assert.equal(geometry.viewBox, '-8 -4 116 58');
  assert.equal(geometry.points, '0,0 100,0 100,50 0,50');
  assert.equal(geometry.perimeter, 300);
  assert.deepEqual(geometry.anchors, [[20, 30], [80, 40]]);
});

test('加载页保留校徽占位与无障碍进度钩子，旧假进度动画已移除', () => {
  assert.equal((html.match(/<!-- SWUN_EMBLEM -->/g) ?? []).length, 2);
  for (const literal of [
    'id="loading" class="loader" aria-live="polite"',
    'class="loader-plan"',
    'class="loader-core"',
    'class="loader-status"',
    'class="load-track" role="progressbar"',
    'aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"',
    'data-icon="campus"',
    '<noscript><p class="fallback">',
  ]) assert.ok(html.includes(literal), `缺少 ${literal}`);
  assert.doesNotMatch(style, /@keyframes\s+load\s*\{/);
  assert.match(style, /@keyframes\s+load-breathe/);
  assert.match(loaderSource, /strokeDashoffset/);
  assert.match(style, /prefers-reduced-motion:\s*reduce[\s\S]*\.loader\.is-indeterminate\s+\.load-fill/);
});

test('校界图纸完整居中且提高描边与地点可读性', () => {
  assert.match(style, /\.loader-plan\s*\{[^}]*position:\s*absolute;[^}]*inset:\s*0;[^}]*margin:\s*auto;[^}]*inline-size:\s*min\(78vw,\s*720px,\s*calc\(\(100dvh - 40px\) \* var\(--plan-ratio,\s*1\.292\)\)\);[^}]*aspect-ratio:\s*var\(--plan-ratio,\s*1\.292\)/s);
  assert.match(loaderSource, /preserveAspectRatio:\s*'xMidYMid meet'/);
  assert.match(loaderSource, /planHost\.style\.setProperty\('--plan-ratio', String\(viewWidth \/ viewHeight\)\)/);
  assert.match(loaderSource, /'vector-effect':\s*'non-scaling-stroke'/);
  assert.match(style, /stroke-width:\s*1\.2px/);
  assert.match(style, /opacity:\s*\.22/);
  assert.match(loaderSource, /Math\.max\(2\.2,\s*1\.8 \/ scale\)/);
  assert.match(loaderSource, /addEventListener\('resize',\s*updatePlaceRadius\)/);
  assert.match(loaderSource, /addEventListener\('orientationchange',\s*updatePlaceRadius\)/);
  assert.match(loaderSource, /\*\s*0\.20\b/);
  assert.match(loaderSource, /strokeDashoffset/);
});

test('真实进度读取流字节并透传，fetch 的三个关键选项保持不变', () => {
  assert.match(main, /response\.body\?\.getReader/);
  assert.match(main, /onProgress\(received\)/);
  assert.match(main, /loadGzipJsonUrl\([^)]*onProgress\)/);
  assert.match(main, /loadSceneUrl\([^)]*onProgress\)/);
  assert.match(main, /assets\.scene\?\.bytes/);
  assert.match(main, /assets\.details\?\.bytes/);
  assert.match(main, /assets\.sky\?\.bytes/);
  assert.match(main, /fetchAsset\(jpeg,expected,'天空资源',onProgress\)/);
  assert.match(main, /decodeSky\(skyUrl, assets\.sky\?\.sha256, loaderProgress\.onProgress\('sky'\)\)/);
  assert.match(main, /mode:'cors'/);
  assert.match(main, /cache:versioned \? 'default' : 'no-store'/);
  assert.match(main, /credentials:'omit'/);
  assert.match(main, /loader\.setKnown\(known\)/);
});

test('加载错误态提供墨底纸字的重新加载按钮', () => {
  assert.match(main, /retry\.textContent = '重新加载'/);
  assert.match(main, /retry\.addEventListener\('click', \(\) => location\.reload\(\)\)/);
  assert.match(main, /loading\.classList\.add\('error'\)/);
});
