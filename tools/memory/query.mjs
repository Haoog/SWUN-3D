#!/usr/bin/env node
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../../docs/memory');
const entriesDir = join(root, 'entries');
const terms = process.argv.slice(2).map((term) => term.toLowerCase()).filter(Boolean);

function readEntry(file) {
  const text = readFileSync(join(entriesDir, file), 'utf8');
  const end = text.indexOf('\n---', 4);
  const front = text.slice(4, end < 0 ? text.length : end);
  const body = end < 0 ? text : text.slice(end + 4);
  const fields = {};
  for (const line of front.split('\n')) {
    const match = /^([a-z_]+):\s*(.*)$/.exec(line.trim());
    if (match) fields[match[1]] = match[2].trim();
  }
  const title = body.match(/^#\s+(.+)$/m)?.[1] ?? file;
  return {file, fields, title, body};
}

const entries = readdirSync(entriesDir).filter((file) => file.endsWith('.md')).sort()
  .map(readEntry).filter((entry) => {
    if (!terms.length) return true;
    const haystack = [entry.fields.id, entry.fields.type, entry.fields.scope,
      entry.fields.tags, entry.title, entry.body].join(' ').toLowerCase();
    return terms.every((term) => haystack.includes(term));
  });

if (!entries.length) {
  console.log(terms.length ? `没有找到与 ${terms.join(' ')} 相关的记忆` : '没有记忆条目');
  process.exitCode = terms.length ? 1 : 0;
} else {
  for (const entry of entries) {
    console.log(`${entry.fields.id} [${entry.fields.status}] ${entry.title}`);
    console.log(`  ${join('docs/memory/entries', entry.file)}`);
    console.log(`  防复发 ${entry.fields.prevention}`);
  }
}
