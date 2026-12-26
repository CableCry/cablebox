import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, writeFileSync, mkdirSync, readdirSync, statSync, copyFileSync } from "node:fs";
import { join, resolve, dirname, delimiter } from "node:path";
import { fileURLToPath } from "node:url";
import { loadProject, checkContent, toSlash, relPath, langOf, activeBans, matchAny, isExcluded } from "./guards.mjs";

const PLUGIN_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");

function git(args, cwd) {
  const r = spawnSync("git", args, { cwd, encoding: "utf8", windowsHide: true, maxBuffer: 256 * 1024 * 1024 });
  if (r.error || r.status !== 0) throw new Error(`git ${args.join(" ")} failed: ${(r.stderr || r.error?.message || "").trim()}`);
  return r.stdout;
}

function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    if (name === ".git" || name === "node_modules") continue;
    const p = join(dir, name);
    const st = statSync(p);
    if (st.isDirectory()) walk(p, out);
    else out.push(p);
  }
  return out;
}

function candidateFiles(paths, root, gitRoot) {
  let files;
  if (gitRoot) {
    const listed = git(["ls-files", "-co", "--exclude-standard", "-z", "--", ...(paths.length ? paths : ["."])], root);
    files = listed.split("\0").filter(Boolean).map((f) => resolve(root, f));
  } else {
    files = (paths.length ? paths : ["."]).flatMap((p) => {
      const abs = resolve(root, p);
      return statSync(abs).isDirectory() ? walk(abs) : [abs];
    });
  }
  return files.filter((f) => existsSync(f));
}

function relevant(rel, config) {
  if (isExcluded(rel, config)) return false;
  if (langOf(rel)) return true;
  return activeBans(config).some((b) => matchAny(rel, b.files ?? ["**"]));
}

function addedLinesByFile(base, root, paths) {
  const diff = git(["diff", "--no-color", "--no-ext-diff", "-U0", base, "--", ...(paths.length ? paths : ["."])], root);
  const map = new Map();
  let cur = null;
  for (const line of diff.split("\n")) {
    let m;
    if ((m = line.match(/^\+\+\+ (?:b\/)?(.*)$/))) {
      cur = m[1] === "/dev/null" ? null : new Set();
      if (cur) map.set(m[1].replace(/^"|"$/g, ""), cur);
    } else if ((m = line.match(/^@@ -\S+ \+(\d+)(?:,(\d+))? @@/)) && cur) {
      const start = Number(m[1]);
      const count = m[2] === undefined ? 1 : Number(m[2]);
      for (let i = 0; i < count; i++) cur.add(start + i);
    }
  }
  return map;
}

function scan(args) {
  const paths = [];
  let diff = false;
  let base = "HEAD";
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--diff") {
      diff = true;
      if (args[i + 1] && !args[i + 1].startsWith("-") && !existsSync(args[i + 1])) base = args[++i];
    } else paths.push(resolve(process.cwd(), args[i]));
  }
  const start = paths.length ? (statSync(paths[0]).isDirectory() ? paths[0] : dirname(paths[0])) : process.cwd();
  const { root, gitRoot, config } = loadProject(start);
  let targets;
  if (diff) {
    if (!gitRoot) throw new Error("--diff needs a git repository");
    const added = addedLinesByFile(base, root, paths);
    const untracked = git(["ls-files", "-o", "--exclude-standard", "-z", "--", ...(paths.length ? paths : ["."])], root).split("\0").filter(Boolean);
    targets = [...added.entries()].map(([f, lines]) => ({ abs: resolve(gitRoot, f), lines }));
    for (const f of untracked) targets.push({ abs: resolve(root, f), lines: null });
  } else {
    targets = candidateFiles(paths, root, gitRoot).map((abs) => ({ abs, lines: null }));
  }
  let count = 0;
  for (const t of targets) {
    if (!existsSync(t.abs)) continue;
    const rel = relPath(t.abs, root);
    if (!relevant(rel, config)) continue;
    let text;
    try {
      text = readFileSync(t.abs, "utf8");
    } catch {
      continue;
    }
    if (text.includes("\0")) continue;
    for (const v of checkContent({ path: rel, oldText: "", newText: text, config, onlyLines: t.lines })) {
      count++;
      const detail = v.id === "comments" ? `${v.message}: ${v.text.slice(0, 120)}` : v.message;
      console.log(`${toSlash(rel)}:${v.line} ${v.id} ${detail}`);
    }
  }
  if (count) {
    console.log(`cablebox scan: ${count} violation(s).`);
    return 1;
  }
  console.log("cablebox scan: clean.");
  return 0;
}

function readJson(file) {
  try {
    return JSON.parse(readFileSync(file, "utf8"));
  } catch {
    return null;
  }
}

function hasFileMatching(dir, rx, depth = 3) {
  if (depth < 0 || !existsSync(dir)) return false;
  for (const name of readdirSync(dir)) {
    if (name.startsWith(".") || name === "node_modules" || name === "target" || name === "venv") continue;
    const p = join(dir, name);
    let st;
    try {
      st = statSync(p);
    } catch {
      continue;
    }
    if (st.isDirectory()) {
      if (hasFileMatching(p, rx, depth - 1)) return true;
    } else if (rx.test(name)) return true;
  }
  return false;
}

function onPath(cmd) {
  const names = process.platform === "win32" ? [".exe", ".cmd", ".bat"].map((e) => cmd + e) : [cmd];
  return (process.env.PATH ?? "").split(delimiter).some((d) => d && names.some((n) => existsSync(join(d, n))));
}

function mentions(dir, word, files) {
  return files.some((f) => existsSync(join(dir, f)) && new RegExp(`\\b${word}\\b`).test(readFileSync(join(dir, f), "utf8")));
}

export function detect(dir) {
  const pkg = readJson(join(dir, "package.json"));
  const deps = { ...(pkg?.dependencies ?? {}), ...(pkg?.devDependencies ?? {}), ...(pkg?.peerDependencies ?? {}) };
  const js = Boolean(pkg) || existsSync(join(dir, "tsconfig.json"));
  const rust = existsSync(join(dir, "Cargo.toml"));
  const py =
    existsSync(join(dir, "pyproject.toml")) ||
    readdirSync(dir).some((n) => /^requirements.*\.txt$/.test(n)) ||
    hasFileMatching(dir, /\.py$/, 2);
  const names = readdirSync(dir);
  const pyFiles = names.filter((n) => /^(requirements.*\.txt|pyproject\.toml|setup\.cfg|tox\.ini|\.pre-commit-config\.yaml)$/.test(n));
  const eslint =
    Boolean(deps.eslint || pkg?.eslintConfig) ||
    names.some((n) => /^(eslint\.config\.|\.eslintrc)/.test(n)) ||
    Object.values(pkg?.scripts ?? {}).some((s) => /\beslint\b/.test(s));
  const ruff = names.some((n) => /^\.?ruff\.toml$/.test(n)) || mentions(dir, "ruff", pyFiles);
  const pytest = existsSync(join(dir, "pytest.ini")) || hasFileMatching(dir, /^conftest\.py$/, 3) || mentions(dir, "pytest", pyFiles);
  const c = existsSync(join(dir, "CMakeLists.txt")) || existsSync(join(dir, "Makefile")) || hasFileMatching(dir, /\.(c|h)$/, 2);
  const cpp = hasFileMatching(dir, /\.(cpp|hpp|cc|cxx|hh)$/, 3);
  return { js, ts: existsSync(join(dir, "tsconfig.json")), react: Boolean(deps.react), typescript: Boolean(deps.typescript), eslint, ruff, pytest, rust, py, c, cpp, pkg };
}

export function buildConfig(dir, d = detect(dir), installed = onPath, skipped = []) {
  const has = (cmd) => installed(cmd) || (skipped.push(cmd), false);
  const verify = [];
  const lint = {};
  if (d.js) {
    const scripts = d.pkg?.scripts ?? {};
    const npmScripts = ["test", "typecheck", "lint"].filter((s) => scripts[s] && !/no test specified/.test(scripts[s]));
    if (npmScripts.length) for (const s of npmScripts) verify.push(s === "test" ? "npm test" : `npm run ${s}`);
    else if (d.ts && d.typescript) verify.push("npx tsc --noEmit");
    if (d.eslint) lint["**/*.{ts,tsx,js,jsx,mjs,cjs,mts,cts}"] = "npx eslint --max-warnings 0 {file}";
  }
  if (d.rust) verify.push("cargo clippy --all-targets -- -D warnings", "cargo test");
  if (d.py) {
    if (d.ruff && has("ruff")) {
      verify.push("ruff check .");
      lint["**/*.py"] = "ruff check {file}";
    }
    if (d.pytest && hasFileMatching(dir, /^test_.*\.py$|_test\.py$/, 3) && has("pytest")) verify.push("pytest -q");
  }
  if (d.c && (existsSync(join(dir, "compile_commands.json")) || existsSync(join(dir, "build", "compile_commands.json"))) && has("clang-tidy")) {
    lint["**/*.{c,h,cpp,hpp,cc,cxx}"] = existsSync(join(dir, "compile_commands.json")) ? "clang-tidy {file}" : "clang-tidy -p build {file}";
  }
  const cfg = { comments: "on" };
  if (verify.length) cfg.verify = verify;
  if (Object.keys(lint).length) cfg.lint = lint;
  return cfg;
}

const PRESETS = [
  { lang: "eslint", file: "eslint.cablebox.mjs", step: 'add `import cablebox from "./eslint.cablebox.mjs";` and spread `...cablebox` last in the array exported by eslint.config.mjs' },
  { lang: "ruff", file: "ruff.cablebox.toml", step: 'add `extend = "ruff.cablebox.toml"` to ruff.toml (or `[tool.ruff] extend = "ruff.cablebox.toml"` in pyproject.toml)' },
  { lang: "rust", file: "cargo-lints.toml", step: "paste cargo-lints.toml into Cargo.toml [lints] (or [workspace.lints] plus `lints.workspace = true`)" },
  { lang: "c", file: ".clang-tidy", step: ".clang-tidy is picked up automatically by clang-tidy; merge its Checks into any parent .clang-tidy" },
];

function init(args) {
  const force = args.includes("--force");
  const target = args.find((a) => a !== "--force");
  if (!target) throw new Error("usage: cli.mjs init <dir> [--force]");
  const dir = resolve(target);
  if (!existsSync(dir)) throw new Error(`${dir} does not exist`);
  const d = detect(dir);
  const skipped = [];
  const cfg = buildConfig(dir, d, onPath, skipped);
  const cfgFile = join(dir, ".cablebox", "guards.json");
  const detected = ["js", "rust", "py", "c"].filter((k) => d[k]);
  console.log(`cablebox init: detected ${detected.length ? detected.join(", ") : "nothing"}${d.react ? " (react)" : ""}`);
  if (existsSync(cfgFile) && !force) console.log(`skipped ${cfgFile} (exists; use --force to overwrite)`);
  else {
    mkdirSync(dirname(cfgFile), { recursive: true });
    writeFileSync(cfgFile, JSON.stringify(cfg, null, 2) + "\n");
    console.log(`wrote ${cfgFile}`);
  }
  for (const cmd of skipped) console.log(`left out ${cmd}: it isn't installed here. Install it, then run init again with --force`);
  if (!cfg.verify) console.log('no checks to run before Claude stops: this project has none that I recognize. Add your own under "verify"');
  for (const p of PRESETS) {
    if (!d[p.lang]) continue;
    const dest = join(dir, p.file);
    if (existsSync(dest) && !force) {
      console.log(`skipped ${dest} (exists)`);
      continue;
    }
    copyFileSync(join(PLUGIN_ROOT, "presets", p.file), dest);
    console.log(`wrote ${dest}\n  next: ${p.step}`);
  }
  return 0;
}

function main(argv) {
  const [cmd, ...rest] = argv;
  if (cmd === "scan") return scan(rest);
  if (cmd === "init") return init(rest);
  console.error("usage: node lib/cli.mjs scan [--diff [BASE]] [paths...] | init <dir> [--force]");
  return 2;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    process.exitCode = main(process.argv.slice(2));
  } catch (e) {
    console.error(`cablebox: ${e?.message ?? e}`);
    process.exitCode = 2;
  }
}
