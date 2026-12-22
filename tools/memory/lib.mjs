import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

export const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
export const memoryRoot = join(projectRoot, 'docs/memory');
export const entriesDir = join(memoryRoot, 'entries');

export function parseFrontMatter(text, file = 'memory entry') {
  if (!text.startsWith('---\n')) throw new Error(`${file} 缺少 YAML front matter`);
  const end = text.indexOf('\n---', 4);
  if (end < 0) throw new Error(`${file} front matter 未闭合`);
  const fields = {};
  for (const line of text.slice(4, end).split('\n')) {
    const match = /^([a-z_]+):\s*(.*)$/.exec(line.trim());
    if (match) fields[match[1]] = match[2].trim();
  }
  return {fields, body:text.slice(end + 4)};
}

export function readEntries() {
  return readdirSync(entriesDir).filter((file) => file.endsWith('.md')).sort().map((file) => {
    const parsed = parseFrontMatter(readFileSync(join(entriesDir, file), 'utf8'), file);
    return {
      file,
      ...parsed,
      title: parsed.body.match(/^#\s+(.+)$/m)?.[1] ?? file,
    };
  });
}

export function matches(entry, terms) {
  if (!terms.length) return true;
  const haystack = [entry.fields.id, entry.fields.type, entry.fields.scope,
    entry.fields.tags, entry.title, entry.body].join(' ').toLowerCase();
  return terms.every((term) => haystack.includes(term.toLowerCase()));
}

export function isoNow() {
  return new Date().toISOString();
}
