#!/usr/bin/env node
import { mkdirSync, writeFileSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { join } from 'node:path';
import { matches, readEntries, projectRoot, isoNow } from './lib.mjs';

const topics = process.argv.slice(2).map((topic) => topic.toLowerCase()).filter(Boolean);
const entries = readEntries().filter((entry) => entry.fields.status === 'active' && matches(entry, topics));
const gitDir = execFileSync('git', ['rev-parse', '--git-dir'], {cwd:projectRoot, encoding:'utf8'}).trim();
const session = {
  started_at: isoNow(),
  topics,
  head: execFileSync('git', ['rev-parse', 'HEAD'], {cwd:projectRoot, encoding:'utf8'}).trim(),
};
mkdirSync(gitDir, {recursive:true});
writeFileSync(join(gitDir, 'memory-session.json'), JSON.stringify(session, null, 2) + '\n');

console.log(`记忆会话已开始 ${session.started_at}`);
console.log(`起始提交 ${session.head}`);
console.log(topics.length ? `检索主题 ${topics.join(' ')}` : '检索全部 active 记忆');
if (!entries.length) {
  console.log('没有匹配的 active 记忆，请先阅读 docs/memory/CHECKLISTS.md');
} else {
  console.log(`匹配 ${entries.length} 条记忆`);
  for (const entry of entries) {
    console.log(`- ${entry.fields.id} ${entry.title}`);
    console.log(`  防复发 ${entry.fields.prevention}`);
  }
}
console.log('结束任务时运行 node tools/memory/finish.mjs --summary "任务结果"');
