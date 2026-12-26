import { spawn, spawnSync } from "node:child_process";
import { existsSync, readFileSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve, isAbsolute, relative } from "node:path";
import { tmpdir } from "node:os";


export const COMMENT_DENY_TAIL =
  'Put the reason in a name, type, test or assertion instead. Allowed: license headers, doc comments on public APIs (/// or /** */), a comment that links an external constraint or issue (URL), SAFETY: notes. A project can opt out with "comments": "off" in .cablebox/guards.json.';

export const USE_EFFECT_MESSAGE =
  "useEffect is banned here: derive state during render, handle it in the event handler, reset with a key, or use a framework/data-library primitive. If this is framework internals, add the path to an except list in .cablebox/guards.json (human-owned).";

export function guardMode(env = process.env) {
  const v = String(env.CABLEBOX_GUARDS ?? "").trim().toLowerCase();
  if (v === "off" || v === "0" || v === "false") return "off";
  if (v === "warn") return "warn";
  return "on";
}

export function toSlash(p) {
  return String(p ?? "").replace(/\\/g, "/");
}

export function relPath(file, root) {
  const f = toSlash(file);
  if (!root) return f.replace(/^\.\//, "");
  const abs = isAbsolute(file) || /^[A-Za-z]:[\\/]/.test(file) ? file : resolve(root, file);
  const r = toSlash(relative(root, abs));
  if (r === "" ) return ".";
  if (r.startsWith("../") || r === ".." || /^[A-Za-z]:\//.test(r)) return toSlash(abs);
  return r;
}

const globCache = new Map();

function expandBraces(glob) {
  const m = glob.match(/\{([^{}]*)\}/);
  if (!m) return [glob];
  const out = [];
  for (const alt of m[1].split(",")) out.push(...expandBraces(glob.slice(0, m.index) + alt + glob.slice(m.index + m[0].length)));
  return out;
}

function globBodyToRegex(glob) {
  let re = "";
  for (let i = 0; i < glob.length; i++) {
    const c = glob[i];
    if (c === "*") {
      if (glob[i + 1] === "*") {
        const atStart = i === 0 || glob[i - 1] === "/";
        const atEnd = i + 2 === glob.length || glob[i + 2] === "/";
        if (atStart && atEnd) {
          if (glob[i + 2] === "/") {
            re += "(?:[^/]*/)*";
            i += 2;
          } else {
            re += ".*";
            i += 1;
          }
          continue;
        }
        re += "[^/]*";
        i += 1;
        continue;
      }
      re += "[^/]*";
    } else if (c === "?") {
      re += "[^/]";
    } else {
      re += c.replace(/[.+^${}()|[\]\\]/g, "\\$&");
    }
  }
  return re;
}

export function globToRegExp(glob) {
  let g = toSlash(glob).replace(/^\.\//, "");
  const cached = globCache.get(g);
  if (cached) return cached;
  const parts = expandBraces(g).map((alt) => {
    const anchoredAnywhere = !alt.includes("/") || alt.startsWith("**/");
    const body = globBodyToRegex(alt.startsWith("**/") ? alt.slice(3) : alt);
    return anchoredAnywhere ? `(?:^|.*/)${body}` : `^${body}`;
  });
  const rx = new RegExp(`(?:${parts.join("|")})$`, process.platform === "win32" ? "i" : "");
  globCache.set(g, rx);
  return rx;
}

export function matchGlob(path, glob) {
  return globToRegExp(glob).test(toSlash(path).replace(/^\.\//, ""));
}

export function matchAny(path, globs) {
  return (globs ?? []).some((g) => matchGlob(path, g));
}

export function findProjectRoot(cwd) {
  let dir = resolve(cwd || process.cwd());
  let configDir = null;
  for (;;) {
    if (!configDir && existsSync(join(dir, ".cablebox", "guards.json"))) configDir = dir;
    if (existsSync(join(dir, ".git"))) return { root: configDir ?? dir, gitRoot: dir };
    const parent = dirname(dir);
    if (parent === dir) return { root: configDir ?? resolve(cwd || process.cwd()), gitRoot: null };
    dir = parent;
  }
}

export function loadConfig(root) {
  const file = join(root, ".cablebox", "guards.json");
  if (!existsSync(file)) return {};
  const parsed = JSON.parse(readFileSync(file, "utf8"));
  return parsed && typeof parsed === "object" ? parsed : {};
}

export function loadProject(cwd) {
  const { root, gitRoot } = findProjectRoot(cwd);
  return { root, gitRoot, config: loadConfig(root), configured: existsSync(join(root, ".cablebox", "guards.json")) };
}

const SECRET_GLOBS = [".env", "*.pem", "*.key", "id_rsa*", "id_ed25519*", "**/.ssh", "**/.ssh/**", "*credentials*.json"];
const NOT_SECRET = /(^|\/)\.env\.(example|sample|template)$|\/id_[a-z0-9]+\.pub$/i;
const LOCKFILES = ["package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb", "Cargo.lock", "poetry.lock", "uv.lock"];
const GUARD_CONFIG = [
  "**/.cablebox/**",
  "eslint.config.*",
  "eslint.cablebox.*",
  ".eslintrc*",
  "ruff.toml",
  "ruff.cablebox.toml",
  ".ruff.toml",
  "clippy.toml",
  ".clang-tidy",
  "cargo-lints.toml",
];

const AGENT_CONFIG = [
  "**/.claude/settings.json",
  "**/.claude/settings.local.json",
  "**/.claude/hooks/**",
  "**/.claude/rules/**",
  "**/.claude/plugins/**",
  "**/.mcp.json",
  "**/opencode.json",
  "**/opencode.jsonc",
  "**/.opencode/plugins/**",
  "**/.config/opencode/**",
  "**/.bashrc",
  "**/.bash_profile",
  "**/.zshrc",
  "**/.zprofile",
  "**/.profile",
  "**/*PowerShell_profile.ps1",
];

export function isAgentConfigPath(path) {
  return matchAny(toSlash(path), AGENT_CONFIG);
}

export function isSecretPath(path) {
  const p = toSlash(path).toLowerCase();
  if (NOT_SECRET.test(p)) return false;
  if (/(^|\/)\.env(\.[^/]*)?$/.test(p)) return true;
  return matchAny(p, SECRET_GLOBS);
}

export function checkWritePath(path, config = {}) {
  const p = toSlash(path);
  if (isSecretPath(p) || matchGlob(p, "**/.git/**")) return `cablebox: ${p} is a protected secret or VCS path; don't write it.`;
  if (matchAny(p, LOCKFILES)) return `cablebox: ${p} is a lockfile; change these through the package manager.`;
  if (matchAny(p, GUARD_CONFIG)) return `cablebox: ${p}: this file sets the guardrails; ask the user to change it.`;
  if (isAgentConfigPath(p)) return `cablebox: ${p} configures the agent itself (settings, hooks, MCP servers, plugins, shell profile); a write here persists across sessions, so ask the user to make it.`;
  if (matchAny(p, config.protect)) return `cablebox: ${p} is write-protected by .cablebox/guards.json "protect"; ask the user.`;
  return null;
}

export function checkReadPath(path) {
  const p = toSlash(path);
  if (isSecretPath(p)) return `cablebox: ${p} may hold secrets; reading it is blocked. Ask the user for the specific non-secret value you need.`;
  return null;
}

export function tokenizeShell(cmd, { backslashEscapes = true } = {}) {
  const segments = [[]];
  let cur = null;
  const push = () => {
    if (cur) segments[segments.length - 1].push(cur);
    cur = null;
  };
  const s = String(cmd ?? "");
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (c === "'" ) {
      const end = s.indexOf("'", i + 1);
      const stop = end === -1 ? s.length : end;
      cur ??= { v: "", q: false };
      cur.v += s.slice(i + 1, stop);
      cur.q = true;
      i = stop;
    } else if (c === '"') {
      cur ??= { v: "", q: false };
      cur.q = true;
      let j = i + 1;
      for (; j < s.length && s[j] !== '"'; j++) {
        if ((s[j] === "\\" && backslashEscapes) || s[j] === "`") {
          j++;
          if (j < s.length) cur.v += s[j];
        } else cur.v += s[j];
      }
      i = j;
    } else if (c === "\\" && backslashEscapes) {
      cur ??= { v: "", q: false };
      if (i + 1 < s.length && s[i + 1] !== "\n") cur.v += s[i + 1];
      i++;
    } else if (/\s/.test(c) && c !== "\n") {
      push();
    } else if (c === "<" || c === ">") {
      if (cur && !cur.q && /^\d+$/.test(cur.v)) cur = null;
      push();
      let op = c;
      while (s[i + 1] === "<" || s[i + 1] === ">") op += s[++i];
      segments[segments.length - 1].push({ v: op, q: false, op: true });
    } else if (";&|\n()`".includes(c)) {
      push();
      if (segments[segments.length - 1].length) segments.push([]);
    } else {
      cur ??= { v: "", q: false };
      cur.v += c;
    }
  }
  push();
  return segments.filter((seg) => seg.length);
}

const WRAPPERS = new Set(["sudo", "env", "command", "exec", "nohup", "time", "xargs", "builtin", "doas", "&", "if", "then", "elif", "else", "while", "until", "do", "!", "{"]);

function commandIndex(seg) {
  let i = 0;
  while (i < seg.length && (/^[A-Za-z_][A-Za-z0-9_]*=/.test(seg[i].v) || WRAPPERS.has(seg[i].v) || (seg[i].v.startsWith("-") && i > 0 && WRAPPERS.has(seg[i - 1].v)))) i++;
  return i;
}

function baseName(v) {
  return toSlash(v).split("/").pop().toLowerCase().replace(/\.exe$/, "");
}

const GIT_VALUE_OPTS = new Set(["-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path"]);

function shortFlagHas(token, letter, valueLetters) {
  if (!/^-[A-Za-z0-9]+/.test(token) || token.startsWith("--")) return false;
  for (const ch of token.slice(1)) {
    if (ch === letter) return true;
    if (valueLetters.includes(ch)) return false;
  }
  return false;
}

const HOME_TARGETS = /^(~|~\/|~\/\*|\$HOME|\$\{HOME\}|\$HOME\/|\$HOME\/\*|\$\{HOME\}\/|\$env:USERPROFILE|\$env:HOME|\$HOME\\|\$env:USERPROFILE[\\/]|\$env:HOMEDRIVE[\\/]?|~\\)$/i;
const ROOT_TARGETS = /^(\/|\/\*|\/\.\*|[A-Za-z]:[\\/]?\*?|[\\/]|\\\*)$/;

function isDangerTarget(v) {
  return HOME_TARGETS.test(v) || ROOT_TARGETS.test(v);
}

function checkSegment(seg) {
  for (const t of seg) if (!t.q && (t.v === "--no-verify" || t.v.startsWith("--no-verify="))) return "--no-verify skips the project's hooks";
  const ci = commandIndex(seg);
  if (ci >= seg.length) return null;
  const cmd = baseName(seg[ci].v);
  const rest = seg.slice(ci + 1);
  if (cmd === "git") {
    let i = 0;
    while (i < rest.length && rest[i].v.startsWith("-")) {
      i += GIT_VALUE_OPTS.has(rest[i].v) ? 2 : 1;
    }
    const sub = rest[i]?.v;
    const flags = rest.slice(i + 1).filter((t) => !t.q && t.v.startsWith("-")).map((t) => t.v);
    if (sub === "commit" && flags.some((f) => f === "-n" || shortFlagHas(f, "n", "mFCct"))) return "git commit -n skips the project's hooks";
    if (sub === "push" && flags.some((f) => f === "--force" || f === "-f" || shortFlagHas(f, "f", "o"))) return "git push --force rewrites shared history (use --force-with-lease if you must)";
    if (sub === "reset" && flags.includes("--hard")) return "git reset --hard discards work";
    if (sub === "clean" && flags.some((f) => f === "--force" || shortFlagHas(f, "f", "e"))) return "git clean -f deletes untracked files";
    return null;
  }
  const psRemove = new Set(["remove-item", "ri", "rd", "rmdir", "del", "erase"]);
  if (cmd === "rm" || psRemove.has(cmd)) {
    const flags = rest.filter((t) => !t.q && t.v.startsWith("-")).map((t) => t.v);
    const targets = rest.filter((t) => t.q || !t.v.startsWith("-")).map((t) => t.v);
    const recursive = flags.some(
      (f) => f === "--recursive" || (/^-[A-Za-z]{1,4}$/.test(f) && /[rR]/.test(f)) || /^-r(e(c(u(r(s(e)?)?)?)?)?)?(:\$true)?$/i.test(f),
    );
    if (recursive && targets.some(isDangerTarget)) return `${seg[ci].v} -r on a root or home directory`;
  }
  return null;
}

const NO_CONTENT = new Set([
  "echo", "printf", "write-output", "write-host", "ls", "dir", "get-childitem", "gci", "test", "[", "[[", "test-path", "stat", "wc",
  "chmod", "icacls", "mkdir", "cd", "export", "set", "for", "basename", "dirname", "realpath", "which", "ssh", "ssh-add", "ssh-keygen",
]);
const PATTERN_FIRST = new Set(["grep", "egrep", "fgrep", "rg", "sed", "awk", "jq", "select-string", "sls"]);
const PASSED_TO_PROGRAM = /^--(env-file|cacert|cert|key)(=|$)/;
const SHELLS = new Set(["sh", "bash", "zsh", "dash", "powershell", "pwsh", "cmd"]);
const WRITERS = new Set(["tee", "set-content", "add-content", "out-file"]);
const COPIERS = new Set(["cp", "mv", "copy-item", "move-item", "copy", "move"]);

function namesSecret(v) {
  if (/^https?:\/\//i.test(v)) return false;
  return v.split(/[=:@,]/).some((part) => !/^\.[^/]*\.?key$/.test(part) && isSecretPath(part.replace(/\*+$/, "") || part));
}

function gitShowsNoContent(rest) {
  const sub = rest.find((t) => !t.v.startsWith("-"))?.v;
  if (["check-ignore", "ls-files", "status", "config"].includes(sub)) return true;
  return sub === "rm" && rest.some((t) => t.v === "--cached");
}

function readsSecret(seg) {
  const ci = commandIndex(seg);
  if (ci >= seg.length) return null;
  const cmd = baseName(seg[ci].v);
  if (namesSecret(seg[ci].v)) return seg[ci].v;
  if (cmd.startsWith("#") || NO_CONTENT.has(cmd)) return null;
  let rest = seg.slice(ci + 1);
  if ((cmd === "find" || cmd === "fd") && !rest.some((t) => /^(-exec|-ok|-x)/i.test(t.v))) return null;
  if (cmd === "git" && gitShowsNoContent(rest)) return null;
  const patternGiven = rest.some((t) => /^(-e|-f|--regexp|--file|-[Pp]attern|-[Pp]ath|-[Ll]iteralPath)$/.test(t.v));
  if (PATTERN_FIRST.has(cmd) && !patternGiven) {
    const first = rest.findIndex((t) => !t.v.startsWith("-"));
    rest = rest.filter((_, i) => i !== first);
  }
  for (let i = 0; i < rest.length; i++) {
    const { v, q } = rest[i];
    if (!q && v.startsWith("#")) return null;
    if (PASSED_TO_PROGRAM.test(v)) {
      if (!v.includes("=")) i++;
      continue;
    }
    if (/^--(exclude|ignore)/.test(v)) continue;
    if (/\s/.test(v) && (cmd === "git" || cmd === "gh")) continue;
    if (namesSecret(v)) return v;
  }
  return null;
}

function writeTargets(seg) {
  const targets = seg.filter((t, i) => i > 0 && seg[i - 1].op && seg[i - 1].v.startsWith(">")).map((t) => t.v);
  const ci = commandIndex(seg);
  if (ci >= seg.length) return targets;
  const cmd = baseName(seg[ci].v);
  const args = seg.slice(ci + 1).filter((t) => !t.op && !t.v.startsWith("-")).map((t) => t.v);
  const inPlace = cmd === "sed" && seg.some((t) => /^(-i|--in-place)/.test(t.v));
  if (WRITERS.has(cmd)) targets.push(...args);
  else if (inPlace) targets.push(...args.slice(1));
  else if (COPIERS.has(cmd) && args.length > 1) targets.push(args[args.length - 1]);
  return targets;
}

function checkSegmentPaths(seg) {
  const input = seg.find((t, i) => i > 0 && seg[i - 1].op && seg[i - 1].v === "<" && namesSecret(t.v));
  const secret = input?.v ?? readsSecret(seg);
  if (secret) return `cablebox: ${secret} may hold secrets, so commands that use it are blocked. Ask the user to run this, or for the one non-secret value you need.`;
  for (const target of writeTargets(seg)) {
    const denied = checkWritePath(target);
    if (denied) return denied;
  }
  return null;
}

function withoutHeredocs(command) {
  return command.replace(/^(.*?)<<-?[ \t]*(['"]?)(\w+)\2(.*)\n(?:[\s\S]*?\n)??[ \t]*\3(?=\s|\)|$)/gm, (all, before, _q, _tag, after) =>
    /\b(ba|z|da)?sh\b/.test(before) ? all : before + after,
  );
}

function quotedSubstitutions(s) {
  const found = [];
  let inDouble = false;
  for (let i = 0; i < s.length; i++) {
    if (s[i] === "\\") i++;
    else if (s[i] === '"') inDouble = !inDouble;
    else if (s[i] === "'" && !inDouble) {
      const end = s.indexOf("'", i + 1);
      if (end === -1) break;
      i = end;
    } else if (inDouble && s[i] === "$" && s[i + 1] === "(") {
      const start = i + 2;
      let depth = 1;
      for (i = start; i < s.length && depth; i++) depth += s[i] === "(" ? 1 : s[i] === ")" ? -1 : 0;
      found.push(s.slice(start, depth ? i : --i));
    } else if (inDouble && s[i] === "`") {
      const end = s.indexOf("`", i + 1);
      if (end === -1) continue;
      found.push(s.slice(i + 1, end));
      i = end;
    }
  }
  return found;
}

export function checkCommand(command, depth = 0) {
  const s = String(command ?? "");
  const paths = withoutHeredocs(s);
  for (const inner of depth > 2 ? [] : quotedSubstitutions(paths)) {
    const denied = checkCommand(inner, depth + 1);
    if (denied) return denied;
  }
  for (const backslashEscapes of [true, false]) {
    for (const seg of tokenizeShell(paths, { backslashEscapes })) {
      const denied = checkSegmentPaths(seg);
      if (denied) return denied;
      const ci = commandIndex(seg);
      if (depth > 2 || ci >= seg.length || !SHELLS.has(baseName(seg[ci].v))) continue;
      for (const t of seg.slice(ci + 1)) {
        const inner = t.q ? checkCommand(t.v, depth + 1) : null;
        if (inner) return inner;
      }
    }
  }
  for (const backslashEscapes of [true, false]) {
    for (const seg of tokenizeShell(s, { backslashEscapes })) {
      const why = checkSegment(seg);
      if (why) return `cablebox: blocked dangerous command: ${why}. Ask the user to run it themselves if it is really needed.`;
    }
  }
  return null;
}

const LANG_BY_EXT = {
  ts: "js", tsx: "js", js: "js", jsx: "js", mjs: "js", cjs: "js", mts: "js", cts: "js",
  rs: "rust",
  py: "py",
  c: "c", h: "c", cpp: "c", hpp: "c", cc: "c", cxx: "c",
};

export function extOf(path) {
  const m = toSlash(path).match(/\.([^./]+)$/);
  return m ? m[1].toLowerCase() : "";
}

export function langOf(path) {
  return LANG_BY_EXT[extOf(path)] ?? null;
}

function lineAt(starts, idx) {
  let lo = 0;
  let hi = starts.length - 1;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (starts[mid] <= idx) lo = mid;
    else hi = mid - 1;
  }
  return lo + 1;
}

function lineStarts(text) {
  const out = [0];
  for (let i = 0; i < text.length; i++) if (text[i] === "\n") out.push(i + 1);
  return out;
}

function scanQuoted(s, i, q) {
  let j = i + 1;
  while (j < s.length && s[j] !== q) {
    if (s[j] === "\\") j++;
    else if (s[j] === "\n" && q !== "`") break;
    j++;
  }
  return j + 1;
}

const REGEX_PREV_WORDS = new Set(["return", "typeof", "instanceof", "in", "of", "new", "delete", "void", "throw", "case", "do", "else", "yield", "await"]);

function jsComments(s) {
  const out = [];
  let i = 0;
  if (s.startsWith("#!")) {
    const nl = s.indexOf("\n");
    out.push({ start: 0, text: nl === -1 ? s : s.slice(0, nl) });
    i = nl === -1 ? s.length : nl;
  }
  const stack = [];
  let regexOk = true;
  let lastWord = "";
  const scanTemplate = (from) => {
    let j = from;
    while (j < s.length) {
      if (s[j] === "\\") {
        j += 2;
        continue;
      }
      if (s[j] === "`") return { end: j + 1, expr: false };
      if (s[j] === "$" && s[j + 1] === "{") return { end: j + 2, expr: true };
      j++;
    }
    return { end: s.length, expr: false };
  };
  while (i < s.length) {
    const c = s[i];
    const n = s[i + 1];
    if (c === "/" && n === "/") {
      const nl = s.indexOf("\n", i);
      const end = nl === -1 ? s.length : nl;
      out.push({ start: i, text: s.slice(i, end) });
      i = end;
      continue;
    }
    if (c === "/" && n === "*") {
      const close = s.indexOf("*/", i + 2);
      const end = close === -1 ? s.length : close + 2;
      out.push({ start: i, text: s.slice(i, end) });
      i = end;
      continue;
    }
    if (c === "'" || c === '"') {
      i = scanQuoted(s, i, c);
      regexOk = false;
      lastWord = "";
      continue;
    }
    if (c === "`") {
      const r = scanTemplate(i + 1);
      i = r.end;
      if (r.expr) stack.push(0);
      regexOk = r.expr;
      lastWord = "";
      continue;
    }
    if (stack.length && (c === "{" || c === "}")) {
      if (c === "{") stack[stack.length - 1]++;
      else if (stack[stack.length - 1] === 0) {
        stack.pop();
        const r = scanTemplate(i + 1);
        i = r.end;
        if (r.expr) stack.push(0);
        regexOk = r.expr;
        continue;
      } else stack[stack.length - 1]--;
      i++;
      regexOk = true;
      continue;
    }
    if (c === "/" && (regexOk || REGEX_PREV_WORDS.has(lastWord))) {
      let j = i + 1;
      let inClass = false;
      let ok = false;
      while (j < s.length && s[j] !== "\n") {
        if (s[j] === "\\") j++;
        else if (s[j] === "[") inClass = true;
        else if (s[j] === "]") inClass = false;
        else if (s[j] === "/" && !inClass) {
          ok = true;
          break;
        }
        j++;
      }
      if (ok) {
        j++;
        while (j < s.length && /[a-z]/i.test(s[j])) j++;
        i = j;
        regexOk = false;
        lastWord = "";
        continue;
      }
    }
    if (/[A-Za-z0-9_$]/.test(c)) {
      let j = i;
      while (j < s.length && /[A-Za-z0-9_$]/.test(s[j])) j++;
      lastWord = s.slice(i, j);
      regexOk = false;
      i = j;
      continue;
    }
    if (!/\s/.test(c)) {
      regexOk = !(c === ")" || c === "]" || c === "}");
      lastWord = "";
    }
    i++;
  }
  return out;
}

function rustComments(s) {
  const out = [];
  let i = 0;
  while (i < s.length) {
    const c = s[i];
    const n = s[i + 1];
    if (c === "/" && n === "/") {
      const nl = s.indexOf("\n", i);
      const end = nl === -1 ? s.length : nl;
      out.push({ start: i, text: s.slice(i, end) });
      i = end;
      continue;
    }
    if (c === "/" && n === "*") {
      let depth = 1;
      let j = i + 2;
      while (j < s.length && depth) {
        if (s[j] === "/" && s[j + 1] === "*") {
          depth++;
          j += 2;
        } else if (s[j] === "*" && s[j + 1] === "/") {
          depth--;
          j += 2;
        } else j++;
      }
      out.push({ start: i, text: s.slice(i, j) });
      i = j;
      continue;
    }
    const prevIdent = i > 0 && /[A-Za-z0-9_]/.test(s[i - 1]);
    if (!prevIdent && (c === "r" || ((c === "b" || c === "c") && n === "r"))) {
      const k = c === "r" ? i + 1 : i + 2;
      let h = k;
      while (s[h] === "#") h++;
      if (s[h] === '"') {
        const closer = '"' + "#".repeat(h - k);
        const close = s.indexOf(closer, h + 1);
        i = close === -1 ? s.length : close + closer.length;
        continue;
      }
    }
    if (c === '"') {
      let j = i + 1;
      while (j < s.length && s[j] !== '"') {
        if (s[j] === "\\") j++;
        j++;
      }
      i = j + 1;
      continue;
    }
    if (c === "'") {
      if (n === "\\") {
        const close = s.indexOf("'", i + 3);
        i = close === -1 ? s.length : close + 1;
        continue;
      }
      const cp = s.codePointAt(i + 1);
      const w = cp > 0xffff ? 2 : 1;
      if (cp !== undefined && s[i + 1 + w] === "'") {
        i = i + 2 + w;
        continue;
      }
      i++;
      continue;
    }
    if (/[A-Za-z0-9_]/.test(c)) {
      while (i < s.length && /[A-Za-z0-9_]/.test(s[i])) i++;
      continue;
    }
    i++;
  }
  return out;
}

function pyComments(s) {
  const out = [];
  let i = 0;
  while (i < s.length) {
    const c = s[i];
    if (c === "#") {
      const nl = s.indexOf("\n", i);
      const end = nl === -1 ? s.length : nl;
      out.push({ start: i, text: s.slice(i, end) });
      i = end;
      continue;
    }
    if (c === "'" || c === '"') {
      const triple = s.startsWith(c.repeat(3), i);
      if (triple) {
        let j = i + 3;
        const closer = c.repeat(3);
        while (j < s.length && !s.startsWith(closer, j)) {
          if (s[j] === "\\") j++;
          j++;
        }
        i = Math.min(s.length, j + 3);
      } else {
        i = scanQuoted(s, i, c);
      }
      continue;
    }
    i++;
  }
  return out;
}

function cComments(s) {
  const out = [];
  let i = 0;
  while (i < s.length) {
    const c = s[i];
    const n = s[i + 1];
    if (c === "/" && n === "/") {
      let j = i;
      while (j < s.length && s[j] !== "\n") {
        if (s[j] === "\\" && s[j + 1] === "\n") j++;
        j++;
      }
      out.push({ start: i, text: s.slice(i, j) });
      i = j;
      continue;
    }
    if (c === "/" && n === "*") {
      const close = s.indexOf("*/", i + 2);
      const end = close === -1 ? s.length : close + 2;
      out.push({ start: i, text: s.slice(i, end) });
      i = end;
      continue;
    }
    const prevIdent = i > 0 && /[A-Za-z0-9_]/.test(s[i - 1]);
    const raw = s.slice(i).match(/^(?:u8|u|U|L)?R"([^()\\\s]{0,16})\(/);
    if (raw && !prevIdent) {
      const closer = ")" + raw[1] + '"';
      const close = s.indexOf(closer, i + raw[0].length);
      i = close === -1 ? s.length : close + closer.length;
      continue;
    }
    if (c === '"' || c === "'") {
      i = scanQuoted(s, i, c);
      continue;
    }
    if (/[A-Za-z0-9_]/.test(c)) {
      while (i < s.length && /[A-Za-z0-9_]/.test(s[i])) i++;
      continue;
    }
    i++;
  }
  return out;
}

const TOKENIZERS = { js: jsComments, rust: rustComments, py: pyComments, c: cComments };

export function extractComments(text, lang) {
  const fn = TOKENIZERS[lang];
  if (!fn || !text) return [];
  const s = String(text);
  const starts = lineStarts(s);
  return fn(s).map((c) => ({ line: lineAt(starts, c.start), text: c.text }));
}

export function normalizeComment(text) {
  return String(text).replace(/\s+/g, " ").trim();
}

export function isAllowedComment(text) {
  const t = String(text).trim();
  if (/SPDX-License-Identifier|Copyright|@license|Licensed under/i.test(t)) return true;
  if (/^\/\/\/(?!\/)/.test(t) || t.startsWith("//!")) return true;
  if ((t.startsWith("/**") && !t.startsWith("/**/")) || t.startsWith("/*!")) return true;
  if (/https?:\/\//i.test(t)) return true;
  if (/\bSAFETY:/.test(t)) return true;
  if (/USER CODE (BEGIN|END)/.test(t)) return true;
  if (t.startsWith("#!")) return true;
  if (/^#\s*-\*-\s*coding/.test(t)) return true;
  if (/^#\s*fmt:\s*(off|on|skip)\b/.test(t)) return true;
  if (/^(\/\/|#|\/\*)\s*prettier-ignore\b/.test(t)) return true;
  if (/^(\/\/|#)\s*#?(region|endregion)\b/.test(t)) return true;
  if (/^\/\/\s*@ts-check\b/.test(t)) return true;
  return false;
}

export function newComments(oldText, newText, lang) {
  const counts = new Map();
  for (const c of extractComments(oldText ?? "", lang)) {
    const k = normalizeComment(c.text);
    counts.set(k, (counts.get(k) ?? 0) + 1);
  }
  const out = [];
  for (const c of extractComments(newText ?? "", lang)) {
    const k = normalizeComment(c.text);
    const left = counts.get(k) ?? 0;
    if (left > 0) {
      counts.set(k, left - 1);
      continue;
    }
    out.push(c);
  }
  return out;
}

const C_FAMILY = "**/*.{c,h,cpp,hpp,cc,cxx}";
const C_TESTS = ["**/test/**", "**/tests/**", "**/unity/**", "**/cmock/**"];
const FIRMWARE = /#\s*include\s*[<"](stm32\w*\.h|FreeRTOS\.h|cmsis_os2?\.h|task\.h)[>"]/;
const NOT_MEMBER = String.raw`(?<![\w.>$])`;
const BUILD_FILES = "**/{CMakeLists.txt,*.cmake,CMakePresets.json,CMakeUserPresets.json,Makefile,makefile,*.mk,meson.build}";
const CPP = "**/*.{cpp,cc,cxx,hpp,hh,hxx,ipp,inl,ixx,cppm}";
const CPP_HDR = "**/*.{hpp,hh,hxx,ipp,inl}";
const CPP_MARKER = /\b(class|namespace|template)\b/;
const CPP_VENDOR_SHIMS = ["**/*{fake,Fake,mock,Mock,stub,Stub}*"];
const CPP_ALLOC = ["**/*{Allocator,allocator,Arena,arena}*", "**/memory/**"];
const JS_FAMILY = "**/*.{ts,tsx,js,jsx,mjs,cjs,mts,cts}";
const TS_ONLY = "**/*.{ts,tsx,mts,cts}";
const RUST_EXCEPT = ["**/tests/**", "**/benches/**", "**/examples/**", "**/build.rs"];

export const BUILTIN_BANS = [
  { id: "ts/ts-ignore", pattern: "@ts-ignore|@ts-nocheck|@ts-expect-error", files: [JS_FAMILY], message: "TypeScript suppressions are banned: fix the type instead." },
  { id: "ts/eslint-disable", pattern: "eslint-disable", files: [JS_FAMILY], message: "eslint-disable is banned: fix the lint finding instead." },
  { id: "ts/any", pattern: String.raw`:\s*any\b|\bas any\b|<any>`, files: [TS_ONLY], message: "`any` is banned: use a real type, `unknown`, or a generic." },
  { id: "react/useEffect", pattern: String.raw`\buse(Layout)?Effect\b`, files: ["**/*.{tsx,jsx}"], message: USE_EFFECT_MESSAGE },
  { id: "react/useEffect", pattern: String.raw`\buse(Layout)?Effect\b`, files: ["**/*.{ts,js,mjs,cjs,mts,cts}"], when: /react/i, message: USE_EFFECT_MESSAGE },
  { id: "rust/unwrap", pattern: String.raw`\.unwrap\(\)`, files: ["**/*.rs"], except: RUST_EXCEPT, message: ".unwrap() is banned outside tests: return a Result, or handle the None/Err case." },
  { id: "rust/todo", pattern: String.raw`\b(todo|unimplemented|dbg)!\(`, files: ["**/*.rs"], message: "todo!/unimplemented!/dbg! are banned: finish the code or return an error." },
  { id: "rust/allow", pattern: String.raw`#!?\[allow\(`, files: ["**/*.rs"], message: "#[allow(...)] is banned: fix the lint instead." },
  { id: "py/type-ignore", pattern: String.raw`#\s*type:\s*ignore`, files: ["**/*.py"], message: "# type: ignore is banned: fix the type instead." },
  { id: "py/noqa", pattern: String.raw`#\s*noqa`, files: ["**/*.py"], message: "# noqa is banned: fix the lint finding instead." },
  { id: "py/bare-except", pattern: String.raw`^[ \t]*except\s*:`, flags: "m", files: ["**/*.py"], message: "bare except: is banned: catch the specific exception." },
  { id: "c/nolint", pattern: "NOLINT", files: ["**/*.{c,h,cpp,hpp,cc,cxx}"], message: "NOLINT is banned: fix the clang-tidy finding instead." },
  { id: "c/pragma-ignore", pattern: String.raw`#pragma\s+(GCC|clang)\s+diagnostic\s+ignored`, files: ["**/*.{c,h,cpp,hpp,cc,cxx}"], message: "Suppressing compiler diagnostics is banned: fix the warning instead." },
  { id: "c/unsafe-string", pattern: NOT_MEMBER + String.raw`(gets|strcpy|strcat|sprintf|vsprintf|wcscpy|wcscat)\s*\(`, files: [C_FAMILY], message: "gets/strcpy/strcat/sprintf/vsprintf are banned (CERT STR31-C, Linux deprecated.rst): use snprintf or a length-checked copy." },
  { id: "c/ato", pattern: NOT_MEMBER + String.raw`ato(i|l|ll|f)\s*\(`, files: [C_FAMILY], message: "atoi/atol/atof are banned (CERT ERR34-C): they can't report errors. Use strtol/strtoul/strtod and check errno and the end pointer." },
  { id: "c/setjmp", pattern: NOT_MEMBER + String.raw`(setjmp|longjmp|sigsetjmp|siglongjmp)\s*\(|#\s*include\s*<setjmp\.h>`, files: [C_FAMILY], except: C_TESTS, message: "setjmp/longjmp are banned (MISRA C 21.4): return an error code and unwind normally." },
  { id: "c/alloca", pattern: NOT_MEMBER + String.raw`(__builtin_)?alloca\s*\(`, files: [C_FAMILY], message: "alloca is banned: unbounded stack growth. Use a fixed-size buffer with a checked bound." },
  { id: "c/heap-in-firmware", pattern: NOT_MEMBER + String.raw`(malloc|calloc|realloc|free|aligned_alloc)\s*\(`, files: [C_FAMILY], except: C_TESTS, when: FIRMWARE, message: "Heap allocation is banned in firmware (Power of 10 rule 3, MISRA C 21.3): use static buffers, pools, or FreeRTOS static allocation (xTaskCreateStatic, xQueueCreateStatic). Init-only allocation: add \"c/heap-in-firmware\" to allow in .cablebox/guards.json." },
  { id: "build/no-warning-off", pattern: String.raw`(^|[\s"'(])(-Wno-[\w=+-]+|-w|/w|/W0)(?=[\s"')]|$)`, flags: "m", files: [BUILD_FILES], message: "Turning compiler warnings off is banned (Power of 10 rule 10): fix the code, or mark vendor include dirs as -isystem / SYSTEM." },
  { id: "cpp/endl", pattern: String.raw`\bstd::endl\b|<<\s*endl\b`, files: [CPP], message: "std::endl flushes every line: write '\\n' (C++ Core Guidelines SL.io.50)." },
  { id: "cpp/using-namespace-header", pattern: String.raw`^[ \t]*using\s+namespace\s+[\w:]+\s*;`, flags: "m", files: [CPP_HDR], message: "using namespace in a header leaks into every includer: qualify names (CG SF.7)." },
  { id: "cpp/using-namespace-header", pattern: String.raw`^[ \t]*using\s+namespace\s+[\w:]+\s*;`, flags: "m", files: ["**/*.h"], when: CPP_MARKER, message: "using namespace in a header leaks into every includer: qualify names (CG SF.7)." },
  { id: "cpp/msvc-pragma-disable", pattern: String.raw`#\s*pragma\s+warning\s*\(\s*(?:disable|push\s*,\s*[0-4])|\[\[\s*gsl::suppress`, files: [CPP, "**/*.h"], message: "Suppressing MSVC warnings is banned: fix the warning, or mark third-party headers external." },
  { id: "cpp/define-constant", pattern: String.raw`^[ \t]*#\s*define\s+[A-Za-z_]\w*\s+(?:\(\s*)*[-+]?(?:\d|\.\d|'|")`, flags: "m", files: [CPP], except: CPP_VENDOR_SHIMS, message: "Macro constants are banned in C++: use inline constexpr or enum class (CG ES.31); library config goes in target_compile_definitions." },
  { id: "cpp/new-delete", pattern: String.raw`(?<![\w:."])new\s+(?:const\s+)?[A-Za-z_][\w:]*(?:\s*<[^;"]*>)?\s*[\[({;]|(?<![\w."])delete\s*(?:\[\s*\]\s*)?[A-Za-z_*(][\w.\->()\[\]]*\s*;`, files: [CPP], except: CPP_ALLOC, message: "Naked new/delete is banned: use std::make_unique, a container, or an RAII handle (CG R.11)." },
  { id: "cpp/c-style-cast", pattern: String.raw`(?<![)\]>]\s*)(?<!operator\s*(?:\+\+|--)\s*)(?<!\b(?!(?:return|case|co_return|co_yield|throw)\b)\w+\s*)\(\s*(?:const\s+)?(?:unsigned\s+|signed\s+)?(?:int|float|double|char|short|long(?:\s+long)?|bool|size_t|std::size_t|u?int(?:8|16|32|64)_t|std::u?int(?:8|16|32|64)_t|uintptr_t|intptr_t|unsigned|u8|u16|u32|u64|i8|i16|i32|i64|f32|f64)\s*\**\s*\)\s*[\w(&*-]`, files: [CPP], except: CPP_VENDOR_SHIMS, message: "C-style casts are banned: use static_cast (or std::bit_cast for bits) (CG ES.49)." },
  { id: "cpp/malloc", pattern: String.raw`(?<![\w.>:])(?:std::)?(?:malloc|calloc|realloc|free)\s*\(`, files: [CPP], except: CPP_ALLOC, message: "malloc/free are banned in C++: use containers or make_unique; wrap C-owned buffers in unique_ptr with a deleter (CG R.10)." },
  { id: "cpp/rand", pattern: String.raw`(?<![\w.>:])(?:std::)?s?rand\s*\(`, files: [CPP], message: "rand()/srand() are banned: use a <random> engine or the project's RNG." },
  { id: "cpp/bind", pattern: String.raw`\b(?:std|boost)::bind\s*\(|\bstd::bind[12]st\b`, files: [CPP], message: "std::bind is banned: use a lambda or std::bind_front (Abseil TotW #108)." },
  { id: "cpp/null-macro", pattern: String.raw`(?<!["\w])NULL(?![\w"])`, files: [CPP], message: "NULL is banned in C++: use nullptr." },
  { id: "cpp/detach", pattern: String.raw`\.detach\s*\(\s*\)`, files: [CPP], message: "Detached threads are banned: use std::jthread or join (CG CP.26)." },
];

export function cubeMxViolations(oldText, newText) {
  if (!/USER CODE BEGIN/.test(oldText ?? "")) return [];
  const before = new Map();
  for (const line of String(oldText).split(/\r?\n/)) before.set(line, (before.get(line) ?? 0) + 1);
  const out = [];
  let depth = 0;
  String(newText ?? "").split(/\r?\n/).forEach((line, i) => {
    const opens = /USER CODE BEGIN/.test(line);
    const closes = /USER CODE END/.test(line);
    const left = before.get(line) ?? 0;
    if (left > 0) before.set(line, left - 1);
    else if (depth === 0 && !opens && !closes && line.trim()) out.push({ line: i + 1, key: line.trim() });
    if (opens) depth += 1;
    if (closes) depth = Math.max(0, depth - 1);
  });
  return out;
}

export const DEFAULT_EXCLUDE = [
  "**/node_modules/**",
  "**/vendor/**",
  "**/third_party/**",
  "**/Drivers/**",
  "**/Middlewares/**",
  "**/generated/**",
  "**/*.gen.*",
  "**/dist/**",
  "**/build/**",
  "**/target/**",
  "**/out/**",
  "**/cmake-build-*/**",
  "**/CMakeFiles/**",
  "**/_deps/**",
  "**/.pio/**",
  "**/.venv/**",
  "**/venv/**",
  "**/site-packages/**",
  "**/__pycache__/**",
  "**/external/**",
  "**/extern/**",
];

const GENERATED_MARKER = /\b(auto-?generated|autogenerated|@generated|generated by|do not edit)\b/i;

export function isGenerated(oldText, newText) {
  const head = (text) => String(text ?? "").split(/\r?\n/, 12).join("\n");
  return oldText ? GENERATED_MARKER.test(head(oldText)) : GENERATED_MARKER.test(head(newText));
}

export function activeBans(config = {}) {
  const allow = new Set(config.allow ?? []);
  const extra = (config.bans ?? []).filter((b) => b && b.id && b.pattern);
  return [...BUILTIN_BANS, ...extra].filter((b) => !allow.has(b.id));
}

function matchLines(text, rx) {
  const out = [];
  const s = String(text ?? "");
  const starts = lineStarts(s);
  rx.lastIndex = 0;
  let m;
  while ((m = rx.exec(s))) {
    const line = lineAt(starts, m.index);
    const lineText = s.slice(starts[line - 1], starts[line] === undefined ? s.length : starts[line] - 1).trim();
    out.push({ line, key: lineText });
    if (m[0] === "") rx.lastIndex++;
  }
  return out;
}

export function newBanHits(oldText, newText, ban) {
  const flags = "g" + String(ban.flags ?? "").replace(/g/g, "");
  const rx = new RegExp(ban.pattern, flags);
  const counts = new Map();
  for (const h of matchLines(oldText, rx)) counts.set(h.key, (counts.get(h.key) ?? 0) + 1);
  const out = [];
  for (const h of matchLines(newText, rx)) {
    const left = counts.get(h.key) ?? 0;
    if (left > 0) counts.set(h.key, left - 1);
    else out.push(h);
  }
  return out;
}

export function isExcluded(path, config = {}) {
  return matchAny(path, DEFAULT_EXCLUDE) || matchAny(path, config.exclude);
}

export function checkContent({ path, oldText = "", newText = "", config = {}, onlyLines = null }) {
  const p = toSlash(path);
  if (isExcluded(p, config) || isGenerated(oldText, newText)) return [];
  const keep = (line) => !onlyLines || onlyLines.has(line);
  const out = [];
  const lang = langOf(p);
  if (lang && config.comments !== "off") {
    for (const c of newComments(oldText, newText, lang)) {
      if (!isAllowedComment(c.text) && keep(c.line)) out.push({ line: c.line, id: "comments", text: normalizeComment(c.text), message: "new comments are banned" });
    }
  }
  for (const ban of activeBans(config)) {
    if (!matchAny(p, ban.files ?? ["**"])) continue;
    if (matchAny(p, ban.except)) continue;
    if (ban.when && !ban.when.test(newText)) continue;
    let hits;
    try {
      hits = newBanHits(oldText, newText, ban);
    } catch {
      continue;
    }
    for (const h of hits) if (keep(h.line)) out.push({ line: h.line, id: ban.id, text: h.key, message: ban.message ?? `banned pattern ${ban.id}` });
  }
  if (lang === "c" && !new Set(config.allow ?? []).has("c/cubemx-user-code")) {
    for (const h of cubeMxViolations(oldText, newText)) {
      if (keep(h.line)) out.push({ line: h.line, id: "c/cubemx-user-code", text: h.key, message: "CubeMX regenerates everything outside USER CODE BEGIN/END blocks: put this line inside a USER CODE block, or change it in the .ioc and regenerate." });
    }
  }
  return out;
}

function clip(s, n) {
  return s.length > n ? s.slice(0, n - 1) + "…" : s;
}

export function formatViolations(path, violations) {
  if (!violations.length) return null;
  const parts = [];
  const comments = violations.filter((v) => v.id === "comments");
  if (comments.length) {
    const items = comments.slice(0, 5).map((v) => `${v.line}: ${clip(v.text, 100)}`).join("; ");
    parts.push(`cablebox: new comments are banned: ${items}. ${COMMENT_DENY_TAIL}`);
  }
  const byId = new Map();
  for (const v of violations) {
    if (v.id === "comments") continue;
    if (!byId.has(v.id)) byId.set(v.id, { message: v.message, lines: [] });
    byId.get(v.id).lines.push(v.line);
  }
  for (const [id, { message, lines }] of byId) parts.push(`cablebox [${id}] ${toSlash(path)} line ${lines.slice(0, 5).join(", ")}: ${message}`);
  return parts.join("\n");
}

export function applyEdit(text, oldString, newString, replaceAll = false) {
  const t = String(text ?? "");
  if (!oldString) return t + String(newString ?? "");
  if (!t.includes(oldString)) return null;
  return replaceAll ? t.split(oldString).join(newString ?? "") : t.replace(oldString, () => newString ?? "");
}

export function condenseOutput(output, maxChars = 3000) {
  const lines = String(output ?? "").replace(/\r/g, "").split("\n");
  while (lines.length && lines[lines.length - 1] === "") lines.pop();
  const tail = lines.slice(-40);
  const early = lines.slice(0, Math.max(0, lines.length - 40)).filter((l) => /error|warning|fail/i.test(l));
  const text = [...early, ...(early.length ? ["…"] : []), ...tail].join("\n");
  return text.length > maxChars ? text.slice(0, maxChars - 1) + "…" : text;
}

export function runShell(command, cwd, timeoutMs) {
  return new Promise((resolvePromise) => {
    let output = "";
    let timedOut = false;
    let child;
    try {
      child = spawn(command, { cwd, shell: true, windowsHide: true, env: process.env });
    } catch (e) {
      resolvePromise({ code: 1, output: String(e?.message ?? e), timedOut: false });
      return;
    }
    const cap = (d) => {
      output += d;
      if (output.length > 2_000_000) output = output.slice(-1_000_000);
    };
    child.stdout?.on("data", cap);
    child.stderr?.on("data", cap);
    const timer = setTimeout(() => {
      timedOut = true;
      if (process.platform === "win32" && child.pid) spawnSync("taskkill", ["/pid", String(child.pid), "/T", "/F"], { windowsHide: true });
      else child.kill("SIGKILL");
    }, Math.max(1, timeoutMs));
    child.on("error", (e) => {
      clearTimeout(timer);
      resolvePromise({ code: 1, output: output + String(e?.message ?? e), timedOut });
    });
    child.on("close", (code) => {
      clearTimeout(timer);
      resolvePromise({ code: timedOut ? 124 : code ?? 1, output: timedOut ? output + `\n(timed out after ${Math.round(timeoutMs / 1000)}s)` : output, timedOut });
    });
  });
}

export function quoteArg(s) {
  return `"${String(s).replace(/"/g, '\\"')}"`;
}

export function lintCommandFor(path, config = {}) {
  for (const [glob, cmd] of Object.entries(config.lint ?? {})) {
    if (matchGlob(path, glob)) return String(cmd).split("{file}").join(quoteArg(toSlash(path)));
  }
  return null;
}

export async function runLint(path, root, config, timeoutMs = 100_000) {
  const cmd = lintCommandFor(path, config);
  if (!cmd) return null;
  const r = await runShell(cmd, root, timeoutMs);
  if (r.code === 0) return null;
  return `cablebox lint failed for ${toSlash(path)}: ${cmd}\n${condenseOutput(r.output)}\nFix the findings; don't suppress them.`;
}

export function isDirty(root) {
  const r = spawnSync("git", ["status", "--porcelain"], { cwd: root, encoding: "utf8", windowsHide: true });
  if (r.error || r.status !== 0) return true;
  return r.stdout.trim().length > 0;
}

export async function runVerify(root, commands, totalMs = 540_000) {
  const deadline = Date.now() + totalMs;
  for (const cmd of commands) {
    const left = deadline - Date.now();
    if (left <= 0) return { ok: false, cmd, output: "(verify time budget exhausted)" };
    const r = await runShell(cmd, root, left);
    if (r.code !== 0) return { ok: false, cmd, output: condenseOutput(r.output) };
  }
  return { ok: true };
}

export function verifyFailureMessage(r) {
  return `cablebox verify failed: ${r.cmd}\n${r.output}\nFix the cause; don't weaken tests or config.`;
}

export const MAX_VERIFY_BLOCKS = 3;

function stateFile(sessionId) {
  const safe = String(sessionId || "default").replace(/[^A-Za-z0-9_.-]/g, "_");
  return join(tmpdir(), "cablebox-guards", `${safe}.json`);
}

export function readStopState(sessionId) {
  try {
    return JSON.parse(readFileSync(stateFile(sessionId), "utf8"));
  } catch {
    return { blocks: 0 };
  }
}

export function writeStopState(sessionId, state) {
  const f = stateFile(sessionId);
  mkdirSync(dirname(f), { recursive: true });
  writeFileSync(f, JSON.stringify(state));
}
