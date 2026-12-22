#!/usr/bin/env node
import { existsSync, readFileSync, appendFileSync, mkdirSync, writeFileSync, rmSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { join } from 'node:path';
import { entriesDir, memoryRoot, projectRoot, isoNow } from './lib.mjs';

const args = process.argv.slice(2);
const valueOf = (name, fallback = '') => {
  const index = args.indexOf(name);
  return index >= 0 ? args[index + 1] ?? fallback : fallback;
};
const has = (name) => args.includes(name);
const summary = valueOf('--summary');
const summaryFile = valueOf('--summary-file');
const status = valueOf('--status', 'completed');
const topic = valueOf('--topic', 'general');
const durable = has('--durable');
const type = valueOf('--type', 'postmortem');
const id = valueOf('--id');
const title = valueOf('--title');
const lesson = valueOf('--lesson');
const prevention = valueOf('--prevention');
const scope = valueOf('--scope', topic);
const tags = valueOf('--tags', topic);
const relatedFiles = valueOf('--related-files', '');
const relatedTests = valueOf('--related-tests', '');
const dryRun = has('--dry-run');

if (!summary && !summaryFile) {
  console.error('缺少 --summary 或 --summary-file');
  process.exit(1);
}
const detail = summaryFile ? readFileSync(summaryFile, 'utf8').trim() : summary;
const gitDir = execFileSync('git', ['rev-parse', '--git-dir'], {cwd:projectRoot, encoding:'utf8'}).trim();
const sessionPath = join(gitDir, 'memory-session.json');
const session = existsSync(sessionPath) ? JSON.parse(readFileSync(sessionPath, 'utf8')) : null;
const now = isoNow();
const head = execFileSync('git', ['rev-parse', 'HEAD'], {cwd:projectRoot, encoding:'utf8'}).trim();
const logPath = join(memoryRoot, 'WORKLOG.md');
const logEntry = [
  `\n## ${now} · ${status} · ${topic}`,
  `\n- 起始提交 ${session?.head ?? '未记录'}`,
  `- 结束提交 ${head}`,
  `- 结果 ${detail.replace(/\s+/g, ' ')}`,
  durable ? `- 长期记忆 ${id || '将由本次命令生成'}` : '- 长期记忆 本轮未标记可复用经验',
  '',
].join('\n');

let entryPath = '';
if (durable) {
  if (!id || !title || !lesson || !prevention) {
    console.error('--durable 需要同时提供 --id、--title、--lesson 和 --prevention');
    process.exit(1);
  }
  if (!/^[A-Z0-9-]+$/.test(id)) {
    console.error('--id 只能包含大写字母、数字和连字符');
    process.exit(1);
  }
  entryPath = join(entriesDir, `${id.toLowerCase()}-${title.replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '').toLowerCase()}.md`);
  const content = `---\nid: ${id}\ntype: ${type}\nstatus: active\nscope: ${scope}\ntags: ${tags}\ncreated: ${now.slice(0, 10)}\nupdated: ${now.slice(0, 10)}\nprevention: ${prevention}\nrelated_files: ${relatedFiles}\nrelated_tests: ${relatedTests}\n---\n\n# ${title}\n\n## 事件或模式\n\n${detail}\n\n## 根因或有效原因\n\n${lesson}\n\n## 适用范围\n\n${scope}\n\n## 防止再次发生\n\n${prevention}\n`;
  if (existsSync(entryPath)) {
    console.error(`记忆条目已存在 ${entryPath}`);
    process.exit(1);
  }
  if (!dryRun) {
    mkdirSync(entriesDir, {recursive:true});
    writeFileSync(entryPath, content);
    execFileSync(process.execPath, ['tools/memory/reindex.mjs'], {cwd:projectRoot, stdio:'inherit'});
  }
}

if (dryRun) {
  console.log('dry-run，没有写入工作日志或记忆条目');
} else {
  if (!existsSync(logPath)) writeFileSync(logPath, '# 任务工作日志\n\n');
  appendFileSync(logPath, logEntry);
  if (existsSync(sessionPath)) rmSync(sessionPath, {force:true});
  console.log(`任务结果已写入 ${logPath}`);
  if (entryPath) console.log(`长期记忆已写入 ${entryPath}`);
}
