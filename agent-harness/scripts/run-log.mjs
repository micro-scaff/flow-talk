import { spawnSync } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import {
  lstatSync,
  mkdirSync,
  mkdtempSync,
  readdirSync,
  readFileSync,
  realpathSync,
  renameSync,
  rmSync,
  rmdirSync,
  unlinkSync,
  writeFileSync,
} from 'node:fs';
import { join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../..', import.meta.url));
const logRoot = join(root, 'log');
const runsRoot = join(logRoot, 'runs');
const documents = ['plan', 'design', 'spec', 'tasks', 'test-cases', 'verification', 'review', 'summary'];
const stages = ['active', 'passed', 'failed', 'skipped', 'blocked'];
const receiptOutcomes = ['completed', 'failed', 'skipped', 'blocked', 'canceled'];
const finishOutcomes = ['completed', 'failed', 'canceled', 'blocked'];
const unfinished = new Set(['active', 'blocked']);
const lockWait = new Int32Array(new SharedArrayBuffer(4));

function identifier(value, label) {
  if (typeof value !== 'string' || !/^[a-zA-Z0-9][a-zA-Z0-9_-]{0,95}$/.test(value)) {
    throw new Error(`${label} 只能使用字母、数字、连字符或下划线`);
  }
  return value;
}

function text(value, label) {
  if (typeof value !== 'string' || !value.trim()) throw new Error(`${label} 必须是非空字符串`);
  return value.trim();
}

function choice(value, values, label) {
  if (!values.includes(value)) throw new Error(`${label} 必须为 ${values.join('、')} 之一`);
  return value;
}

function stringList(value, label) {
  if (!Array.isArray(value)) throw new Error(`${label} 必须是字符串数组`);
  return value.map((item) => text(item, label));
}

function relativePath(value) {
  if (/^[A-Za-z]:|[\\\0]/.test(value) || value.split('/').some((part) => !part || part === '.' || part === '..')) {
    throw new Error(`改动路径必须相对于仓库根目录 ${value}`);
  }
  return value;
}

function directory(path, create = false) {
  if (create) {
    try {
      mkdirSync(path, { mode: 0o700 });
    } catch (error) {
      if (error.code !== 'EEXIST') throw error;
    }
  }
  const stat = lstatSync(path, { throwIfNoEntry: false });
  if (stat && !stat.isDirectory()) throw new Error(`日志目录必须是实际目录 ${relative(root, path)}`);
  return Boolean(stat);
}

function regularFile(path) {
  const stat = lstatSync(path, { throwIfNoEntry: false });
  if (stat && !stat.isFile()) throw new Error(`日志文件必须是普通文件 ${relative(root, path)}`);
  return Boolean(stat);
}

function writeFile(path, content) {
  if (regularFile(path) && readFileSync(path, 'utf8') === content) return;
  const temporary = `${path}.${randomUUID()}.tmp`;
  try {
    writeFileSync(temporary, content, { flag: 'wx', mode: 0o600 });
    renameSync(temporary, path);
  } finally {
    rmSync(temporary, { force: true });
  }
}

function json(value) {
  return `${JSON.stringify(value, null, 2)}\n`;
}

function input() {
  const value = JSON.parse(readFileSync(0, 'utf8'));
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('输入必须为 JSON 对象');
  return value;
}

function git(path, ...args) {
  return spawnSync('git', ['-C', path, ...args], {
    encoding: 'utf8',
    env: { ...process.env, GIT_OPTIONAL_LOCKS: '0' },
    maxBuffer: 16 * 1024 * 1024,
  });
}

function gitChanges(output) {
  const entries = output.split('\0').slice(0, -1);
  const changes = { staged: [], unstaged: [], untracked: [] };
  for (let index = 0; index < entries.length; index += 1) {
    const [staged, unstaged] = entries[index];
    const path = entries[index].slice(3);
    if (staged === '?' && unstaged === '?') {
      changes.untracked.push(path);
      continue;
    }
    const renamed = [staged, unstaged].some((status) => status === 'R' || status === 'C');
    const file = renamed ? { path, previousPath: entries[++index] } : { path };
    if (staged !== ' ') changes.staged.push({ ...file, status: staged });
    if (unstaged !== ' ') changes.unstaged.push({ ...file, status: unstaged });
  }
  return changes;
}

function gitBaseline(location) {
  const path = resolve(root, location);
  if (!lstatSync(path, { throwIfNoEntry: false })?.isDirectory()) return { path: location, status: 'missing' };
  const top = git(path, 'rev-parse', '--show-toplevel');
  if (top.error) return { path: location, status: 'unavailable' };
  if (top.status !== 0 || top.stdout.trim() !== realpathSync(path)) {
    return { path: location, status: 'not-repository' };
  }
  const head = git(path, 'rev-parse', '--verify', 'HEAD');
  const branch = git(path, 'symbolic-ref', '--quiet', '--short', 'HEAD');
  const scope = location === '.' ? ['--', '.', ':(top,exclude)log', ':(top,exclude)log/**'] : [];
  const changes = git(path, 'status', '--porcelain=v1', '-z', '--untracked-files=all', ...scope);
  return {
    path: location,
    status: changes.status === 0 ? 'captured' : 'unavailable',
    head: head.status === 0 ? head.stdout.trim() : null,
    branch: branch.status === 0 ? branch.stdout.trim() : null,
    ...(changes.status === 0 ? gitChanges(changes.stdout) : {}),
  };
}

function runPath(id) {
  return join(runsRoot, identifier(id, 'Run ID'));
}

function releaseLock(path, owner) {
  try {
    unlinkSync(join(path, owner));
  } catch (error) {
    if (error.code === 'ENOENT') return;
    throw error;
  }
  try {
    rmdirSync(path);
  } catch (error) {
    if (!['ENOENT', 'ENOTEMPTY', 'EEXIST'].includes(error.code)) throw error;
  }
}

function reclaimLock(path) {
  let owners;
  try {
    if (!directory(path)) return;
    owners = readdirSync(path);
  } catch (error) {
    if (error.code === 'ENOENT') return;
    throw error;
  }
  if (!owners.length) return;
  const [owner] = owners;
  const pid = owner.match(/^([1-9]\d*)-[a-f0-9-]{36}$/)?.[1];
  if (owners.length !== 1 || !pid) throw new Error('任务写锁格式不正确');
  try {
    process.kill(Number(pid), 0);
  } catch (error) {
    if (error.code === 'ESRCH') releaseLock(path, owner);
    else if (error.code !== 'EPERM') throw error;
  }
}

function withRunLock(path, write) {
  const lock = join(path, 'write.lock');
  const owner = `${process.pid}-${randomUUID()}`;
  const pending = mkdtempSync(join(path, '.lock-'));
  let acquired = false;
  try {
    writeFileSync(join(pending, owner), '', { flag: 'wx', mode: 0o600 });
    const deadline = Date.now() + 2000;
    // Publish a populated directory in one rename. A held lock cannot be replaced by another writer.
    while (!acquired) {
      try {
        renameSync(pending, lock);
        acquired = true;
      } catch (error) {
        if (!['ENOTEMPTY', 'EEXIST'].includes(error.code)) throw error;
        reclaimLock(lock);
        if (Date.now() >= deadline) throw new Error('任务正在写入，请稍后重试');
        Atomics.wait(lockWait, 0, 0, 25);
      }
    }
    return write();
  } finally {
    if (acquired) releaseLock(lock, owner);
    rmSync(pending, { recursive: true, force: true });
  }
}

function replay(events) {
  const [opening, ...later] = events;
  if (opening?.type !== 'open') throw new Error('任务账本缺少 open 事件');
  const status = {
    id: opening.id,
    title: opening.title,
    route: opening.route,
    outcome: 'active',
    createdAt: opening.at,
    updatedAt: events.at(-1).at,
    eventCount: events.length,
    stage: null,
  };
  const orders = new Map();
  const docs = new Map();
  const receipts = [];
  const changes = [];
  for (const event of later) {
    switch (event.type) {
      case 'stage': {
        const { stage, status: outcome, summary } = event;
        status.stage = { name: stage, status: outcome, ...(summary ? { summary } : {}) };
        if (outcome === 'blocked' || outcome === 'failed') status.outcome = 'blocked';
        break;
      }
      case 'dispatch':
        orders.set(identifier(event.id, '工单 ID'), { dispatch: event, status: 'pending' });
        break;
      case 'receipt':
        orders.get(identifier(event.id, '工单 ID')).status = event.status;
        receipts.push(event);
        break;
      case 'document':
        docs.set(choice(event.name, documents, 'name'), event.content);
        break;
      case 'change':
        changes.push(event);
        break;
      case 'finish':
        status.outcome = event.status;
        status.summary = event.summary;
        break;
      case 'resume':
        status.outcome = 'active';
        delete status.summary;
        break;
      default:
        throw new Error(`任务账本含未知事件 ${event.type}`);
    }
  }
  if (changes.length) {
    const sections = changes.map(({ at, seq, workOrderId, summary, paths }) => [
      `## ${at} · ${seq}`,
      ...(workOrderId ? [`工单 \`${workOrderId}\``] : []),
      summary,
      ...(paths.length ? [paths.map((path) => `- \`${path.replaceAll('`', '\\`')}\``).join('\n')] : []),
    ].join('\n\n'));
    docs.set('changes', `# 改动记录\n\n${sections.join('\n\n')}`);
  }
  return { status, docs, orders, receipts, baseline: opening.baseline };
}

function readRun(id) {
  const path = runPath(id);
  if (!directory(logRoot) || !directory(runsRoot) || !directory(path)) throw new Error(`找不到任务 ${id}`);
  const ledger = join(path, 'ledger.jsonl');
  if (!regularFile(ledger)) throw new Error(`找不到任务账本 ${id}`);
  const contents = readFileSync(ledger, 'utf8');
  const events = contents.trimEnd().split('\n').map((line) => JSON.parse(line));
  if (events[0]?.id !== id || events.some((event, index) => event.seq !== index + 1)) {
    throw new Error(`任务账本身份或事件顺序有误 ${id}`);
  }
  return { path, events, ...replay(events) };
}

function writeRun(id, action) {
  const path = runPath(id);
  if (!directory(logRoot) || !directory(runsRoot) || !directory(path)) throw new Error(`找不到任务 ${id}`);
  return withRunLock(path, () => {
    const run = readRun(id);
    if (!unfinished.has(run.status.outcome)) throw new Error(`任务已结束 ${id}`);
    return save(path, run.events, action(run));
  });
}

function unfinishedOrders(orders) {
  return [...orders.values()].filter((order) => order.status === 'pending' || order.status === 'blocked');
}

function describe({ path, status, docs, orders }) {
  const docsPath = join(path, 'docs');
  const ordersPath = join(path, 'work-orders');
  directory(docsPath);
  directory(ordersPath);
  const documentPaths = [...docs.keys()].sort().map((name) => join(docsPath, `${name}.md`));
  const orderPaths = unfinishedOrders(orders).map(({ dispatch }) => join(ordersPath, `${dispatch.id}.json`));
  return {
    status,
    documents: documentPaths.filter(regularFile).map((path) => relative(root, path)),
    unfinishedWorkOrders: orderPaths.filter(regularFile).map((path) => relative(root, path)),
  };
}

function save(path, events, values) {
  const event = { ...values, at: new Date().toISOString(), seq: events.length + 1 };
  const next = [...events, event];
  const run = replay(next);
  const ordersPath = join(path, 'work-orders');
  const receiptsPath = join(path, 'receipts');
  const docsPath = join(path, 'docs');
  for (const folder of [ordersPath, receiptsPath, docsPath]) directory(folder, true);

  const projections = [[join(path, 'baseline.json'), json(run.baseline)]];
  for (const { dispatch } of run.orders.values()) {
    projections.push([join(ordersPath, `${dispatch.id}.json`), json(dispatch)]);
  }
  for (const receipt of run.receipts) {
    projections.push([join(receiptsPath, `${String(receipt.seq).padStart(4, '0')}-${receipt.id}.json`), json(receipt)]);
  }
  for (const [name, content] of run.docs) {
    projections.push([join(docsPath, `${name}.md`), content.endsWith('\n') ? content : `${content}\n`]);
  }
  projections.push([join(path, 'status.json'), json(run.status)]);
  for (const [file] of projections) regularFile(file);

  // The ledger is the source for status and artifacts. Any later write can rebuild those projections.
  writeFile(join(path, 'ledger.jsonl'), `${next.map((entry) => JSON.stringify(entry)).join('\n')}\n`);
  for (const [file, content] of projections) writeFile(file, content);
  return describe({ ...run, path });
}

function open() {
  const request = input();
  const title = text(request.title, 'title');
  const route = choice(request.route, ['Short', 'Standard'], 'route');
  const capturedAt = new Date().toISOString();
  const baseline = {
    capturedAt,
    repositories: [gitBaseline('.'), gitBaseline('flow-talk-web'), gitBaseline('flow-talk-server')],
  };
  const id = `${capturedAt.replace(/[-:.]/g, '')}-${randomUUID()}`;
  directory(logRoot, true);
  directory(runsRoot, true);
  const path = runPath(id);
  mkdirSync(path, { mode: 0o700 });
  return withRunLock(path, () => save(path, [], { type: 'open', id, route, title, baseline }));
}

function list() {
  if (!directory(logRoot) || !directory(runsRoot)) return [];
  return readdirSync(runsRoot, { withFileTypes: true })
    .filter((entry) => entry.isDirectory() && lstatSync(join(runsRoot, entry.name, 'ledger.jsonl'), { throwIfNoEntry: false }))
    .map(({ name }) => readRun(name).status)
    .filter(({ outcome }) => unfinished.has(outcome))
    .sort((first, second) => second.updatedAt.localeCompare(first.updatedAt) || second.id.localeCompare(first.id));
}

function resume(id) {
  if (!id) {
    const candidates = list();
    if (!candidates.length) throw new Error('没有未结束的任务');
    if (candidates.length > 1) return { candidates };
    id = candidates[0].id;
  }
  return writeRun(id, () => ({ type: 'resume' }));
}

function record(run, request) {
  const { type } = request;
  switch (type) {
    case 'stage':
      return {
        type,
        stage: identifier(request.stage, 'stage'),
        status: choice(request.status, stages, 'status'),
        ...(request.summary === undefined ? {} : { summary: text(request.summary, 'summary') }),
      };
    case 'dispatch': {
      const id = identifier(request.id, '工单 ID');
      if (run.orders.has(id)) throw new Error(`工单已存在 ${id}`);
      return {
        type,
        id,
        role: identifier(request.role, 'role'),
        goal: text(request.goal, 'goal'),
        inputs: stringList(request.inputs, 'inputs'),
        writes: stringList(request.writes, 'writes'),
        acceptance: stringList(request.acceptance, 'acceptance'),
      };
    }
    case 'receipt': {
      const id = identifier(request.id, '工单 ID');
      const order = run.orders.get(id);
      if (!order) throw new Error(`工单不存在 ${id}`);
      if (order.status !== 'pending' && order.status !== 'blocked') throw new Error(`工单已结束 ${id}`);
      const { details } = request;
      if (details !== undefined && (!details || typeof details !== 'object' || Array.isArray(details))) {
        throw new Error('details 必须是 JSON 对象');
      }
      return {
        type,
        id,
        status: choice(request.status, receiptOutcomes, 'status'),
        summary: text(request.summary, 'summary'),
        ...(details === undefined ? {} : { details }),
      };
    }
    case 'document':
      text(request.content, 'content');
      return { type, name: choice(request.name, documents, 'name'), content: request.content };
    case 'change': {
      const workOrderId = request.workOrderId === undefined ? undefined : identifier(request.workOrderId, '工单 ID');
      if (workOrderId && !run.orders.has(workOrderId)) throw new Error(`工单不存在 ${workOrderId}`);
      return {
        type,
        summary: text(request.summary, 'summary'),
        paths: request.paths === undefined ? [] : stringList(request.paths, 'paths').map(relativePath),
        ...(workOrderId ? { workOrderId } : {}),
      };
    }
    case 'finish': {
      const status = choice(request.status, finishOutcomes, 'status');
      if (status === 'completed' && unfinishedOrders(run.orders).length) throw new Error('仍有未结束的工单');
      return { type, status, summary: text(request.summary, 'summary') };
    }
    default:
      throw new Error(`不支持的记录类型 ${type}`);
  }
}

function main([command, id, ...rest]) {
  if (!rest.length) {
    if (command === 'open' && id === undefined) return open();
    if (command === 'list' && id === undefined) return list();
    if (command === 'show' && id) return describe(readRun(id));
    if (command === 'resume') return resume(id);
    if (command === 'record' && id) {
      const request = input();
      return writeRun(id, (run) => record(run, request));
    }
  }
  throw new Error('用法 node agent-harness/scripts/run-log.mjs open|list|show <id>|resume [id]|record <id>');
}

try {
  process.stdout.write(json(main(process.argv.slice(2))));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
