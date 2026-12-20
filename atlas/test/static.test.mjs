import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { gunzipSync } from 'node:zlib';
import { assembleHtml, defaults } from '../build.mjs';
import { prepareAtlas } from '../data.mjs';
import { loadGzipJson } from '../../viewer/src/model.js';

async function outputPath(t) {
  const dir = await mkdtemp(join(tmpdir(), 'atlas-static-'));
  t.after(() => rm(dir, {recursive:true, force:true}));
  return join(dir, 'index.html');
}

// esbuild may encode the fallback button labels as Unicode escapes.
function script(html) {
  return html.split('<script>').at(-1).split('</script>')[0]
    .replace(/\\u([0-9a-f]{4})/gi, (_, hex) => String.fromCharCode(parseInt(hex, 16)));
}

test('movies:false 移除电影入口、提示和播放器，保留地图降级与室内场景', async t => {
  const output = await outputPath(t);
  const result = await assembleHtml({output, movies:false});
  const html = await readFile(output, 'utf8');
  assert.ok(!/\.mp4|<video\b|data-action="film"|id="film-dialog"|电影|影片|片中|循光归来|沿路看民大/i.test(html));
  assert.ok(!/<(?:script|link|img)\b[^>]*(?:src|href)\s*=/i.test(html));
  const js = script(html);
  assert.ok(!/观看校园电影|#film(?:-dialog|-guide)?["']|__ATLAS_MOVIES__/.test(js));
  assert.ok(js.includes('查看校园地图'));
  assert.ok(html.includes('id="map-dialog"') && html.includes('data-action="map"'));
  assert.ok(html.includes('id="observation-ui"') && html.includes('data-action="observation"'));
  assert.ok(html.includes('id="search-status" class="map-result-count"'));
  assert.ok(html.includes('id="scene-data"') && html.includes('data-action="room-enter"'));
  const atlas = JSON.parse(html.match(/id="atlas-data"[^>]*>([^<]+)<\/script>/)[1]);
  assert.equal(atlas.flight, null);
  assert.equal(atlas.places.length, result.places);
  assert.equal(atlas.rooms.length, 2);
  for (const room of atlas.rooms) assert.ok(html.includes('id="room-' + room.id + '-data"'));
  assert.deepEqual(atlas.digest, result.digest);
  const scene = await readFile(defaults.scene);
  assert.equal(html.match(/id="scene-data"[^>]*>([^<]+)/)[1], scene.toString('base64'));
  const packed = html.match(/id="atlas-details"[^>]*>([^<]+)/)[1];
  const layers = await loadGzipJson(packed);
  assert.ok(packed.length < JSON.stringify(layers).length);
  for (const key of ['walkSurfaces','riverCrossings','gardenCrossings','gardenPaths','banks','life']) {
    assert.ok(key in layers && !(key in atlas));
  }
  const expected = prepareAtlas(JSON.parse(gunzipSync(scene)), JSON.parse(await readFile(defaults.report)),
    await readFile(new URL('../../src/plan.py', import.meta.url),'utf8'), result.digest);
  const restored = { ...atlas, ...layers };
  for (const [key,value] of Object.entries(expected)) {
    assert.deepEqual(restored[key], JSON.parse(JSON.stringify(value)), key);
  }
  assert.deepEqual(restored.life, JSON.parse(await readFile(new URL('../../work/life/life.json',import.meta.url))));
  await assert.rejects(loadGzipJson(packed.slice(0,-12)));
});

test('--no-movies 从命令行生成无影片的单文件', async t => {
  const output = await outputPath(t);
  const build = fileURLToPath(new URL('../build.mjs', import.meta.url));
  execFileSync(process.execPath, [build, '--no-movies', '--output', output]);
  const html = await readFile(output, 'utf8');
  assert.ok(html.includes('id="atlas-data"') && !/\.mp4|<video\b|电影/i.test(html));
});

test('默认构建保留电影按钮、帮助、播放器和降级入口', async t => {
  const output = await outputPath(t);
  await assembleHtml({output});
  const html = await readFile(output, 'utf8');
  assert.ok(html.includes('data-action="film"') && html.includes('<video id="film"'));
  assert.ok(html.includes('id="observation-ui"') && html.includes('data-action="observation-reset"'));
  assert.ok(html.includes('<dt>电影</dt>') && html.includes('./campus.mp4'));
  assert.ok(script(html).includes('观看校园电影'));
  assert.ok(!html.includes('id="atlas-details"'));
  const data = JSON.parse(html.match(/id="atlas-data"[^>]*>([^<]+)/)[1]);
  assert.ok(data.walkSurfaces.length && data.life.version === 1);
});
