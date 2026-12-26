import { existsSync, readFileSync } from "node:fs";
import { resolve, isAbsolute } from "node:path";
import {
  guardMode,
  loadProject,
  relPath,
  checkWritePath,
  checkReadPath,
  checkCommand,
  checkContent,
  formatViolations,
  applyEdit,
  runLint,
  isDirty,
  runVerify,
  verifyFailureMessage,
  readStopState,
  writeStopState,
  MAX_VERIFY_BLOCKS,
} from "./guards.mjs";

function readStdin() {
  return new Promise((res) => {
    let data = "";
    process.stdin.setEncoding("utf8");
    process.stdin.on("data", (d) => (data += d));
    process.stdin.on("end", () => res(data));
    process.stdin.on("error", () => res(data));
  });
}

function readIfExists(file) {
  try {
    return existsSync(file) ? readFileSync(file, "utf8") : "";
  } catch {
    return "";
  }
}

function emit(obj) {
  process.stdout.write(JSON.stringify(obj) + "\n");
}

function absFile(file, cwd) {
  return isAbsolute(file) || /^[A-Za-z]:[\\/]/.test(file) ? file : resolve(cwd, file);
}

function contextModeDecision(ti, cwd, project) {
  const shell = !ti.language || /sh(ell)?$/i.test(ti.language);
  const commands = [...(Array.isArray(ti.commands) ? ti.commands : []), ...(ti.code && shell ? [ti.code] : [])];
  for (const command of commands) {
    const denied = checkCommand(command);
    if (denied) return denied;
  }
  const file = ti.file ?? ti.path;
  return file ? checkReadPath(relPath(absFile(file, cwd), project.root)) : null;
}

function preDecision(input, project) {
  const tool = input.tool_name;
  const ti = input.tool_input ?? {};
  const cwd = input.cwd || process.cwd();
  if (tool === "Bash" || tool === "PowerShell") return checkCommand(ti.command);
  if (/__ctx_(execute|batch|index)$/.test(tool)) return contextModeDecision(ti, cwd, project);
  if (tool === "Grep") {
    const targets = [ti.path && relPath(absFile(ti.path, cwd), project.root), ti.glob].filter((p) => p && !p.startsWith("!"));
    return targets.map(checkReadPath).find(Boolean) ?? null;
  }
  if (!ti.file_path) return null;
  const abs = absFile(ti.file_path, cwd);
  const rel = relPath(abs, project.root);
  if (tool === "Read") return checkReadPath(rel);
  const denied = checkWritePath(rel, project.config);
  if (denied) return denied;
  if (!project.configured) return null;
  const oldText = readIfExists(abs);
  let newText;
  if (tool === "Write") newText = ti.content ?? "";
  else if (tool === "Edit") newText = applyEdit(oldText, ti.old_string, ti.new_string, ti.replace_all) ?? null;
  else if (tool === "MultiEdit") {
    newText = oldText;
    for (const e of ti.edits ?? []) {
      newText = newText === null ? null : applyEdit(newText, e.old_string, e.new_string, e.replace_all);
    }
  }
  if (newText === null || newText === undefined) {
    const edits = tool === "Edit" ? [ti] : ti.edits ?? [];
    const v = edits.flatMap((e) => checkContent({ path: rel, oldText: e.old_string ?? "", newText: e.new_string ?? "", config: project.config }));
    return formatViolations(rel, v);
  }
  return formatViolations(rel, checkContent({ path: rel, oldText, newText, config: project.config }));
}

async function pre(input, mode) {
  const project = loadProject(input.cwd);
  const msg = preDecision(input, project);
  if (!msg) return;
  if (mode === "warn") emit({ systemMessage: msg, hookSpecificOutput: { hookEventName: "PreToolUse", additionalContext: `cablebox (warn mode): ${msg}` } });
  else emit({ hookSpecificOutput: { hookEventName: "PreToolUse", permissionDecision: "deny", permissionDecisionReason: msg } });
}

async function post(input, mode) {
  const ti = input.tool_input ?? {};
  if (!ti.file_path) return;
  const project = loadProject(input.cwd);
  const rel = relPath(absFile(ti.file_path, input.cwd || process.cwd()), project.root);
  const reason = await runLint(rel, project.root, project.config);
  if (!reason) return;
  if (mode === "warn") emit({ systemMessage: reason, hookSpecificOutput: { hookEventName: "PostToolUse", additionalContext: reason } });
  else emit({ decision: "block", reason });
}

async function stop(input, mode) {
  const project = loadProject(input.cwd);
  const verify = project.config.verify;
  if (!Array.isArray(verify) || !verify.length) return;
  if (!isDirty(project.root)) return;
  const sid = input.session_id;
  const state = readStopState(sid);
  const r = await runVerify(project.root, verify);
  if (r.ok) {
    if (state.blocks) writeStopState(sid, { blocks: 0 });
    return;
  }
  if (state.blocks >= MAX_VERIFY_BLOCKS) {
    emit({ systemMessage: `cablebox: verify still failing after ${MAX_VERIFY_BLOCKS} attempts` });
    return;
  }
  const reason = verifyFailureMessage(r);
  if (mode === "warn") {
    emit({ systemMessage: reason });
    return;
  }
  writeStopState(sid, { blocks: state.blocks + 1 });
  emit({ decision: "block", reason });
}

async function main() {
  const mode = guardMode();
  if (mode === "off") return;
  const raw = await readStdin();
  if (!raw.trim()) return;
  const input = JSON.parse(raw);
  const phase = process.argv[2];
  if (phase === "pre") await pre(input, mode);
  else if (phase === "post") await post(input, mode);
  else if (phase === "stop") await stop(input, mode);
}

main().then(
  () => process.exit(0),
  (e) => {
    process.stderr.write(`cablebox-guards: internal error, failing open: ${String(e?.message ?? e).split("\n")[0]}\n`);
    process.exit(0);
  },
);
