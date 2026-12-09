import { constants } from 'node:fs';
import { lstat, mkdir, open } from 'node:fs/promises';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const logRoot = fileURLToPath(new URL('../../log', import.meta.url));
const logDirectory = join(logRoot, 'codex');
const logOpenFlags = constants.O_WRONLY | constants.O_CREAT | constants.O_APPEND
  | constants.O_NOFOLLOW | constants.O_NONBLOCK;
const maxInputBytes = 1024 * 1024;
const identifierPattern = /^[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}$/;
const sessionSources = ['startup', 'resume', 'clear', 'compact', 'fork'];
const events = new Set([
  'SessionStart',
  'UserPromptSubmit',
  'Stop',
  'SubagentStart',
  'SubagentStop',
  'SessionEnd',
  'Interrupt',
]);

async function readInput() {
  const chunks = [];
  let bytesRead = 0;
  for await (const chunk of process.stdin) {
    bytesRead += chunk.length;
    if (bytesRead <= maxInputBytes) {
      chunks.push(chunk);
    }
  }
  if (bytesRead <= maxInputBytes) {
    return JSON.parse(Buffer.concat(chunks).toString('utf8'));
  }
  return null;
}

function identifier(value) {
  return typeof value === 'string' && identifierPattern.test(value) ? value : undefined;
}

async function ensureLogDirectory(path) {
  try {
    await mkdir(path, { mode: 0o700 });
  } catch (error) {
    if (error.code !== 'EEXIST') {
      throw error;
    }
  }
  if (!(await lstat(path)).isDirectory()) {
    throw new Error('Expected a log directory');
  }
}

async function appendEvent(input) {
  const event = input?.hook_event_name;
  const sessionId = identifier(input?.session_id);
  if (!events.has(event) || !sessionId) {
    return;
  }

  const timestamp = new Date().toISOString();
  const record = { timestamp, event, sessionId };
  if (event === 'SessionStart') {
    if (sessionSources.includes(input.source)) {
      record.source = input.source;
    }
  } else if (event === 'SessionEnd') {
    if (input.reason === 'other') {
      record.reason = input.reason;
    }
  } else {
    record.turnId = identifier(input.turn_id);
  }
  if (event === 'SubagentStart' || event === 'SubagentStop') {
    record.agentId = identifier(input.agent_id);
    record.agentType = identifier(input.agent_type);
  }

  await ensureLogDirectory(logRoot);
  await ensureLogDirectory(logDirectory);
  const logFile = join(logDirectory, `${timestamp.slice(0, 10)}.jsonl`);
  const handle = await open(logFile, logOpenFlags, 0o600);
  try {
    if ((await handle.stat()).isFile()) {
      await handle.appendFile(`${JSON.stringify(record)}\n`);
    }
  } finally {
    await handle.close();
  }
}

try {
  await appendEvent(await readInput());
} catch {
  // An unavailable log or malformed payload must not affect the Codex session.
}

process.stdout.write('{}\n');
