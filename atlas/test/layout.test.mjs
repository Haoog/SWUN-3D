import assert from 'node:assert/strict';
import { readFile, readdir } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { test } from 'node:test';

const root = fileURLToPath(new URL('..', import.meta.url));
const style = await readFile(join(root, 'style.css'), 'utf8');
const html = await readFile(join(root, 'index.html'), 'utf8');
const sourceDir = join(root, 'src');
const sourceFiles = (await readdir(sourceDir)).filter((name) => name.endsWith('.js'));
const scripts = (await Promise.all(sourceFiles.map((name) => readFile(join(sourceDir, name), 'utf8')))).join('\n');

function stripComments(css) {
  return css.replace(/\/\*[\s\S]*?\*\//g, '');
}

function* walkRules(css, context = '') {
  let cursor = 0;
  while (cursor < css.length) {
    const open = css.indexOf('{', cursor);
    if (open === -1) break;
    const prelude = css.slice(cursor, open).trim();
    let depth = 1;
    let end = open + 1;
    while (end < css.length && depth > 0) {
      if (css[end] === '{') depth += 1;
      else if (css[end] === '}') depth -= 1;
      end += 1;
    }
    const body = css.slice(open + 1, end - 1);
    if (prelude.startsWith('@media') || prelude.startsWith('@supports')) {
      yield* walkRules(body, prelude);
    } else if (!prelude.startsWith('@keyframes')) {
      yield { selector: prelude, body, context };
    }
    cursor = end;
  }
}

const rules = [...walkRules(stripComments(style))];

test('设计令牌：浅色纸上图册的基础变量齐全', () => {
  const rootRule = rules.find((rule) => !rule.context && rule.selector === ':root');
  assert.ok(rootRule, '缺少 :root 规则');
  assert.match(rootRule.body, /color-scheme\s*:\s*light\b/);
  for (const token of ['--paper', '--ink', '--accent', '--r-card', '--r-ctl', '--sans', '--display']) {
    assert.match(rootRule.body, new RegExp(`${token}\\s*:`), `缺少 ${token}`);
  }
  const oldTokens = ['#162e27c9', '#152a22', '#24433c', '#e7eddd'];
  const lower = style.toLowerCase();
  for (const token of oldTokens) assert.ok(!lower.includes(token), `仍残留旧绿玻璃色 ${token}`);
});

test('表面规则：仅 dialog::backdrop 允许模糊，不再出现旧绿渐晕', () => {
  for (const rule of rules) {
    if (/backdrop-filter\s*:/.test(rule.body)) {
      assert.match(rule.selector, /dialog::backdrop/, `非法 backdrop-filter: ${rule.selector}`);
    }
  }
  const lower = style.toLowerCase();
  assert.ok(!lower.includes('#0a211c') && !lower.includes('#091d18'), '仍残留旧绿色渐晕');
  const vignette = rules.find((rule) => !rule.context && rule.selector === '.vignette');
  assert.ok(vignette, '缺少室外 .vignette 规则');
  assert.match(vignette.body, /background\s*:\s*none\b/);
  const roomVignette = rules.find((rule) => rule.selector.includes('[data-context="room"] .vignette'));
  assert.ok(roomVignette, '缺少室内 neutral vignette 分支');
  assert.match(roomVignette.body, /--room-vignette/);
});

test('圆角只用纸卡/控件令牌、圆点或直角', () => {
  const allowed = new Set(['var(--r-card)', 'var(--r-ctl)', '50%', '0', 'inherit']);
  for (const rule of rules) {
    for (const match of rule.body.matchAll(/border-radius\s*:\s*([^;]+)/g)) {
      const value = match[1].replace(/!important/g, '').trim();
      if (value === '0' || value === '50%') continue;
      for (const token of value.split(/\s+/).filter(Boolean)) {
        assert.ok(allowed.has(token), `非法圆角 ${token}（${rule.selector}）`);
      }
    }
  }
});

test('前台证据徽章隐藏，移动端隐藏小地图，QA 钩子保留', () => {
  const placeEvidence = rules.find((rule) => rule.selector === '#place-evidence');
  assert.ok(placeEvidence && /display\s*:\s*none/.test(placeEvidence.body), '主 HUD 仍显示 #place-evidence');
  const indexEvidence = rules.find((rule) => rule.selector === '.index-evidence');
  assert.ok(indexEvidence && /display\s*:\s*none/.test(indexEvidence.body), '地图列表仍显示 .index-evidence');
  const mobileMini = rules.find((rule) =>
    /max-width\s*:\s*570px/.test(rule.context) &&
    rule.selector === '.mini-map' &&
    /display\s*:\s*none/.test(rule.body));
  assert.ok(mobileMini, '≤570px 未隐藏 .mini-map');
  assert.match(style, /html\[data-qa="1"\]\s*#atlas\s*>\s*:not\(#scene\)\s*\{\s*visibility\s*:\s*hidden\s*!important\s*\}/);
});

test('媒体查询收敛到 10 个以内', () => {
  const count = (style.match(/@media\b/g) || []).length;
  assert.ok(count <= 10, `媒体查询过多：${count}`);
  assert.ok(count >= 1);
});

test('文本控件焦点环使用墨色，按钮与链接保持赭红', () => {
  const globalFocus = rules.find((rule) =>
    /:where\(button, a, input, select, textarea, \[tabindex\]\):focus-visible/.test(rule.selector));
  assert.ok(globalFocus && /var\(--accent\)/.test(globalFocus.body));
  const textFocus = rules.find((rule) =>
    rule.selector.includes('input:focus-visible') &&
    rule.selector.includes('select:focus-visible') &&
    rule.selector.includes('textarea:focus-visible'));
  assert.ok(textFocus && /outline-color\s*:\s*var\(--ink\)/.test(textFocus.body));
  const searchFocus = rules.find((rule) => rule.selector === '.search-input:focus-within');
  assert.ok(searchFocus && /outline\s*:\s*2px solid var\(--ink\)/.test(searchFocus.body));
});

test('index.html 保留占位注释、结构字面量与无障碍钩子', () => {
  const literals = [
    '<!-- SWUN_EMBLEM -->',
    '<!-- MOVIES -->',
    '<!-- END_MOVIES -->',
    '<!-- ATLAS_DATA -->',
    '<!-- SCENE_DATA -->',
    '<!-- LICENSE_NOTICES -->',
    '<!-- SCENE_URL -->',
    '<!-- DETAILS_URL -->',
    '<!-- SKY_URL -->',
    '<!-- ROOM_DATA -->',
    'id="atlas-data"',
    'id="scene-data"',
    'id="map-dialog"',
    'data-action="map"',
    'id="observation-ui"',
    'data-action="observation"',
    'data-action="observation-reset"',
    'data-action="room-enter"',
    'id="search-status" class="map-result-count"',
    '<dt>电影</dt>',
  ];
  for (const literal of literals) assert.ok(html.includes(literal), `缺少字面量 ${literal}`);
  assert.ok((html + scripts).includes('./campus.mp4'), '缺少影片入口路径 ./campus.mp4');
  assert.match(html, /id="north-library-link"[^>]*>前往图书馆北馆<\/button>/);
  const movieStart = html.indexOf('<!-- MOVIES -->');
  const filmButton = html.indexOf('data-action="film"');
  const movieEnd = html.indexOf('<!-- END_MOVIES -->');
  assert.ok(movieStart !== -1 && movieStart < filmButton && filmButton < movieEnd,
    '电影按钮必须位于 MOVIES 占位块内');
  assert.ok(html.indexOf('id="place-evidence"') !== -1 && html.indexOf('class="footerline"') !== -1);
  assert.ok(html.indexOf('class="footerline"') > html.indexOf('class="place-actions"'),
    'footerline 应位于地点卡内部');
  assert.ok(html.indexOf('class="footerline"') < html.indexOf('</section>', html.indexOf('class="sightline"')),
    'footerline 必须在地点卡结束前');
});

test('CSS/JS 依赖的类名钩子全部保留', () => {
  const hooks = [
    'glass', 'icon', 'popover', 'dialog-head', 'load-track', 'map-current', 'map-source',
    'map-index', 'map-result-count', 'room-entry', 'room-map-arrow', 'room-map-marker',
    'stem', 'trail', 'dot', 'world-marker-far', 'held', 'immersive', 'error', 'missing',
    'cursor', 'film-arrival', 'film-cc', 'film-chart', 'film-next', 'film-prev', 'film-versions',
    'mobile-tool', 'desktop-tool', 'marker-button', 'place-action', 'place-about',
    'tour-action', 'place-steps', 'place-category', 'evidence-pill', 'detail-evidence',
    'index-evidence',
  ];
  const bundle = html + '\n' + scripts;
  for (const hook of hooks) {
    assert.ok(new RegExp(`(?<![\\w-])${hook.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?![\\w-])`).test(bundle),
      `缺少钩子 .${hook}`);
  }
});
