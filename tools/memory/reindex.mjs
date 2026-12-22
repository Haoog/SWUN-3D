#!/usr/bin/env node
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { memoryRoot, readEntries } from './lib.mjs';

const groups = [
  {title:'部署与性能', test:(entry) => /deployment|performance|production|web-runtime/.test(entry.fields.scope)},
  {title:'建模与资料', test:(entry) => /realism|branding|modeling|web-build/.test(entry.fields.scope)},
];
const entries = readEntries();
const assigned = new Set();
const lines = [
  '# 记忆索引',
  '',
  '这个文件由 `node tools/memory/reindex.mjs` 根据条目 front matter 生成。',
  '',
];

for (const group of groups) {
  lines.push(`## ${group.title}`, '', '| 编号 | 类型 | 主题 | 状态 |', '| --- | --- | --- | --- |');
  for (const entry of entries.filter(group.test)) {
    assigned.add(entry.fields.id);
    lines.push(`| [${entry.fields.id}](entries/${entry.file}) | ${entry.fields.type} | ${entry.title} | ${entry.fields.status} |`);
  }
  lines.push('');
}

const remaining = entries.filter((entry) => !assigned.has(entry.fields.id));
if (remaining.length) {
  lines.push('## 其他', '', '| 编号 | 类型 | 主题 | 状态 |', '| --- | --- | --- | --- |');
  for (const entry of remaining) {
    lines.push(`| [${entry.fields.id}](entries/${entry.file}) | ${entry.fields.type} | ${entry.title} | ${entry.fields.status} |`);
  }
  lines.push('');
}

lines.push('## 读取建议', '', '部署任务先读部署与性能条目。涉及建筑、树种、校标或现实差异时再读建模与资料条目。出现新问题时先搜索已有条目，再决定是否新增经验。', '');
writeFileSync(join(memoryRoot, 'INDEX.md'), lines.join('\n'));
console.log(`记忆索引已更新，共 ${entries.length} 个条目`);
