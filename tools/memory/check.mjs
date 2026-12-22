#!/usr/bin/env node
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../../docs/memory');
const entriesDir = join(root, 'entries');
const required = ['id', 'type', 'status', 'scope', 'tags', 'created', 'updated', 'prevention'];
const types = new Set(['postmortem', 'good-pattern', 'decision']);
const statuses = new Set(['active', 'superseded', 'archived']);
const errors = [];

function parseFrontMatter(text, file) {
  if (!text.startsWith('---\n')) {
    errors.push(`${file}: 缺少 YAML front matter`);
    return {};
  }
  const end = text.indexOf('\n---', 4);
  if (end < 0) {
    errors.push(`${file}: front matter 未闭合`);
    return {};
  }
  const fields = {};
  for (const line of text.slice(4, end).split('\n')) {
    const match = /^([a-z_]+):\s*(.*)$/.exec(line.trim());
    if (match) fields[match[1]] = match[2].trim();
  }
  return { fields, body: text.slice(end + 4) };
}

const files = readdirSync(entriesDir).filter((file) => file.endsWith('.md')).sort();
const ids = new Map();
const index = readFileSync(join(root, 'INDEX.md'), 'utf8');

for (const file of files) {
  const path = join(entriesDir, file);
  const parsed = parseFrontMatter(readFileSync(path, 'utf8'), file);
  const fields = parsed.fields ?? {};
  for (const key of required) {
    if (!fields[key]) errors.push(`${file}: 缺少字段 ${key}`);
  }
  if (fields.type && !types.has(fields.type)) errors.push(`${file}: 未知 type ${fields.type}`);
  if (fields.status && !statuses.has(fields.status)) errors.push(`${file}: 未知 status ${fields.status}`);
  if (fields.id) {
    if (ids.has(fields.id)) errors.push(`${file}: 编号 ${fields.id} 已被 ${ids.get(fields.id)} 使用`);
    ids.set(fields.id, file);
    if (!index.includes(fields.id)) errors.push(`${file}: 未链接到 INDEX.md`);
  }
  for (const heading of ['## 适用范围', '## 防止再次发生']) {
    if (!parsed.body?.includes(heading)) errors.push(`${file}: 缺少章节 ${heading}`);
  }
}

if (errors.length) {
  console.error(`记忆检查失败，共 ${errors.length} 个问题`);
  errors.forEach((error) => console.error(`- ${error}`));
  process.exitCode = 1;
} else {
  console.log(`记忆检查通过，共 ${files.length} 个条目`);
}
