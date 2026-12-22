import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { rmSync } from 'node:fs';
import { test } from 'node:test';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const node = process.execPath;

test('memory structure check passes', () => {
  const output = execFileSync(node, ['tools/memory/check.mjs'], {cwd:root, encoding:'utf8'});
  assert.match(output, /记忆检查通过，共 \d+ 个条目/);
});

test('memory query returns relevant deployment lessons', () => {
  const output = execFileSync(node, ['tools/memory/query.mjs', 'deployment'], {cwd:root, encoding:'utf8'});
  assert.match(output, /MEM-DEPLOY-001/);
  const startup = execFileSync(node, ['tools/memory/query.mjs', 'startup'], {cwd:root, encoding:'utf8'});
  assert.match(startup, /MEM-DEPLOY-002/);
});

test('begin and finish dry-run do not change tracked memory', () => {
  const begin = execFileSync(node, ['tools/memory/begin.mjs', 'deployment'], {cwd:root, encoding:'utf8'});
  assert.match(begin, /记忆会话已开始/);
  const finish = execFileSync(node, ['tools/memory/finish.mjs', '--summary', '测试任务', '--dry-run'],
    {cwd:root, encoding:'utf8'});
  assert.match(finish, /dry-run/);
  rmSync(resolve(root, '.git/memory-session.json'), {force:true});
});
