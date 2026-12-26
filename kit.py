#!/usr/bin/env python3
"""Put the tools, plugins and rules listed in kit.yaml on this machine. Safe to run again."""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("cablebox needs Python 3.11 or later")

ROOT = Path(__file__).resolve().parent
OURS = "cablebox"
OFFICIAL = "claude-plugins-official"
PROMPTS = f"cablebox@{OURS}"
RULES = ROOT / "rules" / "cablebox.md"
VENV = ROOT / ".venv"
KIT = ROOT / "kit.yaml"
SKILLS = ROOT / "SKILLS.md"
LOCAL_BIN = Path.home() / ".local" / "bin"  # where Claude Code goes, and npm programs outside Windows
START_PATH = os.environ.get("PATH", "")
PATH_LINE = 'export PATH="$HOME/.local/bin:$PATH"'
BY_HAND = "by hand"
GUARDS = ROOT / "plugins" / "guards" / "lib" / "cli.mjs"
CAN_ASK = True  # False when an agent runs us, because nobody is there to type a password
KINDS = ("plugin", "prompt", "link", "rules", "programs")
MANAGERS = {
    "winget": ["winget", "install", "--exact", "--accept-package-agreements", "--accept-source-agreements", "--id"],
    "brew": ["brew", "install"],
    "pacman": ["sudo", "pacman", "-S", "--needed", "--noconfirm"],
    "apt": ["sudo", "apt-get", "install", "-y"],
    "dnf": ["sudo", "dnf", "install", "-y"],
}
MANAGER_COMMANDS = {"apt": "apt-get"}


def find_manager() -> str | None:
    return next((m for m in MANAGERS if shutil.which(MANAGER_COMMANDS.get(m, m))), None)


def load_kit(path: Path = KIT) -> dict:
    """Read kit.yaml. People edit it by hand, so every mistake is reported in words that say what to change."""
    import yaml  # only in our own .venv, which main() switches to

    def check(ok: object, problem: str) -> None:
        if not ok:
            raise SystemExit(f"{path.name}: {problem}")

    try:
        # BaseLoader reads every value as text, so a version like 24.10 stays what was typed.
        raw = yaml.load(path.read_text(encoding="utf-8"), yaml.BaseLoader)
    except yaml.MarkedYAMLError as e:
        line = e.problem_mark.line + 1 if e.problem_mark else "?"
        raise SystemExit(f"{path.name}, line {line}: this can't be read ({e.problem}). Check the spaces at the start of that "
                         "line and the one above, and put quotes around text that has a colon in it.") from None
    check(isinstance(raw, dict) and isinstance(raw.get("sections"), dict) and isinstance(raw.get("tools"), list),
          "it needs a `sections` part and a `tools` part")
    for tool in raw["tools"]:
        check(isinstance(tool, dict) and tool.get("name"), "every tool needs a name")
        check(tool.get("check") and tool.get("url"), f"the tool {tool['name']} needs `check` and `url`")
        check(re.fullmatch(r"\d+(\.\d+)*", tool.get("min", "0")), f"`min` of {tool['name']} has to be a version, like 24.15")
    tools, pinned = {t["name"] for t in raw["tools"]}, {**marketplace()[0], **marketplace()[1]}
    items, sections = [], {}
    for key, section in raw["sections"].items():
        check(isinstance(section, dict) and section.get("title"), f"the section {key} needs a title")
        everyone = section.get("everyone", "no").lower() in ("yes", "true")
        found = section.get("items") or []
        check(isinstance(found, list), f"the items of {key} have to be a list, each starting with a dash")
        for item in found:
            kinds = [k for k in KINDS if k in item] if isinstance(item, dict) else []
            check(len(kinds) == 1, f"in {key}, {item} needs exactly one of: {', '.join(KINDS)}")
            kind, value = kinds[0], item[kinds[0]]
            needs = value if kind == "programs" else item.get("needs") or []
            name = "programs" if kind == "programs" else str(value).split("@")[0]
            check(isinstance(needs, list), f"the tools of {name} go in brackets, like [Git]")
            for tool in needs:
                check(tool in tools, f"{name} names the tool {tool}, which isn't under `tools`")
            check(kind == "programs" or item.get("about"), f"{name} needs an `about`")
            check(kind != "link" or item.get("url", "").startswith("https://"), f"{name} needs a `url` that starts with https://")
            check(kind not in ("rules", "programs") or everyone, f"{name} only works in a section with `everyone: yes`")
            if kind == "plugin":
                check(value.endswith((f"@{OURS}", f"@{OFFICIAL}")), f"the plugin {value} has to end in @{OURS} or @{OFFICIAL}")
                check(value in pinned or value.endswith(f"@{OFFICIAL}"),
                      f"the plugin {value} isn't in .claude-plugin/marketplace.json yet")
            if kind == "prompt":
                check((ROOT / "plugins" / "cablebox" / "skills" / name / "SKILL.md").is_file(),
                      f"there's no prompt called {name} in plugins/cablebox/skills")
            items.append({"kind": kind, "id": value, "name": name, "about": item.get("about", ""), "needs": needs,
                          "url": item.get("url", ""), "source": item.get("source", ""), "section": key, "always": everyone or kind == "prompt"})
        sections[key] = {"title": section["title"], "hint": section.get("hint", ""), "everyone": everyone}
    names = [item["name"] for item in items]
    for name in names:
        check(names.count(name) == 1, f"{name} is listed twice")
    check(any(i["id"] == PROMPTS and i["always"] for i in items) or not any(i["kind"] == "prompt" for i in items),
          f"prompts come with the plugin {PROMPTS}, so it has to be in a section with `everyone: yes`")
    return {"sections": sections, "items": items, "tool": raw["tools"], "plugin": [i for i in items if i["kind"] == "plugin"]}


def source_url(item: dict, entry: dict | None) -> str:
    """The page a plugin comes from, or its folder here when it's ours."""
    if item["source"]:
        return item["source"]
    if not entry:
        return f"https://github.com/anthropics/{OFFICIAL}/tree/main/plugins/{item['name']}"
    source = entry["source"]
    if isinstance(source, str):
        return source.removeprefix("./")
    parts = [source.get("path", "")]
    if len(entry.get("skills", [])) == 1:
        parts.append(entry["skills"][0].removeprefix("./"))
    folder = "/".join(filter(None, parts))
    return source["url"].removesuffix(".git") + (f"/tree/{source['sha']}/{folder}" if folder else "")


def marketplace_entries() -> dict[str, dict]:
    return {p["name"]: p for p in json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))["plugins"]}


def skills_page(kit: dict) -> str:
    """SKILLS.md: everything in the menu, with links and credits."""
    entries = marketplace_entries()
    lines = ["# Everything in the menu", "",
             "`python kit.py list` writes this page from [kit.yaml](kit.yaml), so edit that file and not this one.",
             "Our own prompts have a * and come with the cablebox plugin.", ""]
    for key, section in kit["sections"].items():
        items = [i for i in kit["items"] if i["section"] == key]
        if not items:
            continue
        lines += [f"## {section['title']}", ""]
        if section["hint"]:
            hint = section["hint"].split(". ")[0]
            lines += [f"{hint[0].upper()}{hint[1:]}.", ""]
        for item in items:
            name, about, entry = item["name"], item["about"], None
            if item["kind"] == "plugin":
                entry = entries.get(name) if item["id"].endswith(f"@{OURS}") else None
                name = f"[{name}]({source_url(item, entry)})"
            elif item["kind"] == "prompt":
                name = f"[/cablebox:{name}](plugins/cablebox/skills/{name}/SKILL.md) *"
            elif item["kind"] == "link":
                name = f"[{name}]({item['url']})"
            elif item["kind"] == "rules":
                name = f"[{name}](rules/{RULES.name})"
            else:
                about = ", ".join([*item["needs"], "Claude Code"])
            credit = re.search(r" (By .+)$", entry["description"]) if entry else None
            by = credit[1] if credit else "From Anthropic's list." if item["id"] and str(item["id"]).endswith(f"@{OFFICIAL}") else ""
            if by and by.removeprefix("By ").rstrip(".") in about:
                by = ""
            lines.append(f"- {name}: {about.rstrip('.')}." + (f" {by}" if by else ""))
        lines.append("")
    return "\n".join(lines)


def select(kit: dict, chosen: set[str]) -> tuple[list[dict], list[dict]]:
    """The tools and plugins to have: the ones for everyone, plus those chosen by name, by section, or with "all"."""
    choices = [p for p in kit["plugin"] if not p["always"]]
    names, sections = [p["name"] for p in choices], list(dict.fromkeys(p["section"] for p in choices))
    unknown = chosen - {*names, *sections, "all"}
    if unknown:
        raise SystemExit(f"unknown: {', '.join(sorted(unknown))}. Choose from: {', '.join(names)}; "
                         f"a whole section: {', '.join(sections)}; or all")
    wanted = [i for i in kit["items"] if i["always"] or i["kind"] == "plugin" and chosen & {i["name"], i["section"], "all"}]
    needed = {name for item in wanted for name in item["needs"]}
    return [t for t in kit["tool"] if t["name"] in needed], [i for i in wanted if i["kind"] == "plugin"]


def tool_command(tool: dict, manager: str | None, npm_prefix: str | None) -> list[str] | None:
    """The command that installs a tool here, or None when it has to be done by hand."""
    if "npm" in tool:
        prefix = ["--prefix", npm_prefix] if npm_prefix else []
        return ["npm", "install", "--global", *prefix, *tool["npm"].split()]
    if manager and manager in tool:
        return MANAGERS[manager] + tool[manager].split()
    return None


def npm_prefix() -> str | None:
    return None if os.name == "nt" else str(Path.home() / ".local")


def claude_command() -> list[str]:
    if os.name == "nt":
        return ["powershell", "-NoProfile", "-Command", "irm https://claude.ai/install.ps1 | iex"]
    return ["bash", "-c", "set -o pipefail; curl -fsSL https://claude.ai/install.sh | bash"]


def config_dir() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def use_new_paths() -> None:
    """Installers put commands in folders this process may not have on PATH yet."""
    extra = [str(LOCAL_BIN)]
    if os.name == "nt":
        import winreg
        for hive, key in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                          (winreg.HKEY_CURRENT_USER, "Environment")):
            try:
                with winreg.OpenKey(hive, key) as k:
                    extra += os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]).split(os.pathsep)
            except FileNotFoundError:
                continue
    have = os.environ["PATH"].split(os.pathsep)
    os.environ["PATH"] = os.pathsep.join(have + [p for p in extra if p and p not in have])


def windows_path_with(value: str, folder: Path) -> str | None:
    """The user's Path with the folder added, or None when it's already there."""
    parts = [p for p in value.split(";") if p]
    have = {os.path.expandvars(p).rstrip("\\/").lower() for p in parts}
    return None if str(folder).rstrip("\\/").lower() in have else ";".join([*parts, str(folder)])


def shell_file(shell: str, mac: bool) -> Path | None:
    """The file a new terminal reads, for the shells we know."""
    name = {"zsh": ".zshrc", "bash": ".bash_profile" if mac else ".bashrc"}.get(Path(shell).name)
    return Path.home() / name if name else None


def user_path() -> tuple[str, int]:
    """Windows: the Path that new terminals get from this user's settings, and its registry type."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
        try:
            return winreg.QueryValueEx(k, "Path")
        except FileNotFoundError:
            return "", winreg.REG_EXPAND_SZ


def path_step(coming: bool = False) -> str | None:
    """Where LOCAL_BIN still has to be added so new terminals find what's in it, or None. `coming`: install will create it."""
    if not (coming or LOCAL_BIN.is_dir()):
        return None
    if os.name == "nt":
        return "your Path" if windows_path_with(user_path()[0], LOCAL_BIN) else None
    if str(LOCAL_BIN) in START_PATH.split(os.pathsep):
        return None
    target = shell_file(os.environ.get("SHELL", ""), sys.platform == "darwin")
    if not target:
        return BY_HAND
    return None if target.is_file() and PATH_LINE in target.read_text(encoding="utf-8").splitlines() else str(target)


def keep_local_bin() -> str | None:
    """Make new terminals find the programs in LOCAL_BIN. Returns what's left to do by hand, if anything."""
    where = path_step()
    if where == BY_HAND:
        return f"Path: add {LOCAL_BIN} to PATH in your shell's settings, so new terminals find Claude Code"
    if not where:
        return None
    if os.name == "nt":
        import ctypes
        import winreg
        value, kind = user_path()
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_WRITE) as k:
            winreg.SetValueEx(k, "Path", 0, kind, windows_path_with(value, LOCAL_BIN))
        # Tells Windows that Path changed, so new terminals see it without signing out.
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 5000, None)
    else:
        target = Path(where)
        text = target.read_text(encoding="utf-8") if target.is_file() else ""
        with target.open("a", encoding="utf-8") as f:
            f.write(("\n" if text and not text.endswith("\n") else "") + f"\n# Added by cablebox, for Claude Code\n{PATH_LINE}\n")
    print(f"  added {LOCAL_BIN} to {where}")
    return None


def run(cmd: list[str]) -> bool:
    if cmd[0] == "sudo" and not CAN_ASK:
        cmd = ["sudo", "-n", *cmd[1:]]
    print("  $ " + " ".join(cmd), flush=True)
    exe = shutil.which(cmd[0])
    return bool(exe) and subprocess.run([exe, *cmd[1:]]).returncode == 0


def claude_json(*args: str) -> list[dict]:
    exe = shutil.which("claude")
    if not exe:
        return []
    out = subprocess.run([exe, "plugin", *args, "--json"], capture_output=True, text=True, encoding="utf-8")
    if out.returncode:
        raise SystemExit(f"claude plugin {' '.join(args)} failed: {out.stderr.strip()}")
    try:
        return json.loads(out.stdout)
    except ValueError:
        raise SystemExit(f"claude plugin {' '.join(args)} didn't answer in JSON: {out.stdout.strip()[:200]}") from None


def marketplace() -> tuple[dict[str, str], dict[str, Path]]:
    """Plugins in our marketplace: the pinned commit of each third-party one, and the folder of each of ours."""
    plugins = marketplace_entries().values()
    return ({f"{p['name']}@{OURS}": p["source"]["sha"] for p in plugins if isinstance(p["source"], dict)},
            {f"{p['name']}@{OURS}": ROOT / p["source"] for p in plugins if isinstance(p["source"], str)})


def same_files(source: Path, copy: Path) -> bool:
    """Claude Code runs a copy of a local plugin, so an edit here only counts once that copy is replaced."""
    def files(root: Path) -> dict[str, bytes]:
        return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    theirs = files(copy) if copy.is_dir() else {}
    return all(theirs.get(name) == data for name, data in files(source).items())


def installed_commits() -> dict[str, str]:
    path = config_dir() / "plugins" / "installed_plugins.json"
    if not path.is_file():
        return {}
    plugins = json.loads(path.read_text(encoding="utf-8")).get("plugins", {})
    return {pid: i["gitCommitSha"] for pid, installs in plugins.items()
            for i in installs if i.get("scope") == "user" and i.get("gitCommitSha")}


def plugin_step(pid: str, installed: dict[str, dict], commits: dict[str, str], pinned: dict[str, str],
                folders: dict[str, Path]) -> str:
    """What a plugin needs: "ok", "install", "enable" or "reinstall". The same plugin from another marketplace will do."""
    have = installed.get(pid)
    if not have:
        name = pid.split("@")[0]
        return "ok" if any(p.get("enabled") and other.split("@")[0] == name for other, p in installed.items()) else "install"
    if pid in pinned and commits.get(pid) not in (None, pinned[pid]):
        return "reinstall"
    if pid in folders and not same_files(folders[pid], Path(have.get("installPath", ""))):
        return "reinstall"
    return "ok" if have.get("enabled") else "enable"


def rules_step(target: Path) -> str:
    if not target.is_file():
        return "install"
    return "ok" if target.read_text(encoding="utf-8") == RULES.read_text(encoding="utf-8") else "update"


def version(text: str) -> list[int]:
    return [int(part) for part in text.split(".")]


def tool_ok(tool: dict) -> bool:
    exe = shutil.which(tool["check"])
    if not exe or "min" not in tool:
        return bool(exe)
    out = subprocess.run([exe, "--version"], capture_output=True, text=True).stdout
    found = re.search(r"\d+(\.\d+)*", out)
    return bool(found) and version(found[0]) >= version(tool["min"])


def look(kit: dict, chosen: set[str]) -> dict:
    tools, plugins = select(kit, chosen)
    installed = {p["id"]: p for p in claude_json("list") if p.get("scope", "user") == "user"}
    commits, (pinned, folders) = installed_commits(), marketplace()
    listed = {p["id"].split("@")[0] for p in kit["plugin"]}
    found, claude, manager = [(t, tool_ok(t)) for t in tools], bool(shutil.which("claude")), find_manager()
    from_npm = any((tool_command(t, manager, npm_prefix()) or [""])[0] == "npm" for t, ok in found if not ok)
    return {
        "tools": found,
        "claude": claude,
        "path": path_step(coming=not claude or (from_npm and os.name != "nt")),
        "plugins": [(p["id"], plugin_step(p["id"], installed, commits, pinned, folders)) for p in plugins],
        "rules": rules_step(config_dir() / "rules" / RULES.name) if any(i["kind"] == "rules" for i in kit["items"]) else None,
        "extra": sorted(pid for pid in installed if pid.split("@")[0] not in listed and not pid.endswith("@builtin")),
    }


def show(state: dict) -> bool:
    rows = [("tool", t["name"], "ok" if ok else "install") for t, ok in state["tools"]]
    rows.append(("tool", "Claude Code", "ok" if state["claude"] else "install"))
    rows += [("plugin", pid, step) for pid, step in state["plugins"]]
    if state["rules"]:
        rows.append(("rules", str(config_dir() / "rules" / RULES.name), state["rules"]))
    if state["path"]:
        by_hand = state["path"] == BY_HAND
        rows.append(("path", f"{LOCAL_BIN}, " + ("in your shell's settings" if by_hand else f"in {state['path']}"), "by hand" if by_hand else "add"))
    for kind, name, step in rows:
        print(f"{step:<10} {kind:<7} {name}")
    if state["extra"]:
        print("\nInstalled here but not in kit.yaml: " + ", ".join(state["extra"]))
    return all(step == "ok" for _, _, step in rows)


def install(kit: dict, chosen: set[str]) -> list[str]:
    """Do everything look() says is missing. Returns what failed."""
    failed = []
    use_new_paths()
    state = look(kit, chosen)
    manager = find_manager()
    if manager == "apt" and any(not ok and "apt" in t for t, ok in state["tools"]):
        run(["sudo", "apt-get", "update", "-qq"])
    for tool, ok in state["tools"]:
        if ok or tool_ok(tool):
            continue
        cmd = tool_command(tool, manager, npm_prefix())
        if not cmd:
            failed.append(f"{tool['name']}: install it by hand from {tool['url']}")
        elif not run(cmd):
            failed.append(f"{tool['name']}: `{' '.join(cmd)}` failed. Run it yourself, or see {tool['url']}")
        use_new_paths()
        if cmd and not any(f.startswith(tool["name"]) for f in failed) and not tool_ok(tool):
            failed.append(f"{tool['name']}: installed, but `{tool['check']}` is missing or too old on PATH. See {tool['url']}")
    if not state["claude"]:
        run(claude_command())
        use_new_paths()
    if not shutil.which("claude"):
        return failed + ["Claude Code: not on PATH. Open a new terminal and run this again."]

    state = look(kit, chosen)
    needed = {pid.split("@")[1] for pid, step in state["plugins"] if step != "ok"}
    markets = {m["name"]: m for m in claude_json("marketplace", "list")}
    for name, source in ((OURS, str(ROOT)), (OFFICIAL, f"anthropics/{OFFICIAL}")):
        if name not in needed:
            continue
        cmd = ["marketplace", "update", name] if name in markets else ["marketplace", "add", source]
        if not run(["claude", "plugin", *cmd]):
            failed.append(f"marketplace {name}")
    ready = {tool["name"] for tool, ok in state["tools"] if ok}
    needs = {p["id"]: p["needs"] for p in kit["plugin"]}
    for pid, step in state["plugins"]:
        if step == "ok":
            continue
        if missing := [name for name in needs[pid] if name not in ready]:
            failed.append(f"{pid}: skipped, because it needs {', '.join(missing)}")
            continue
        if step == "reinstall":
            run(["claude", "plugin", "uninstall", pid])
        if not run(["claude", "plugin", "enable" if step == "enable" else "install", pid]):
            failed.append(pid)

    target = config_dir() / "rules" / RULES.name
    if state["rules"] not in ("ok", None):
        target.parent.mkdir(parents=True, exist_ok=True)
        if state["rules"] == "update":
            backup = target.with_suffix(".md.bak")
            shutil.copyfile(target, backup)
            print(f"  kept your previous rules in {backup}")
        shutil.copyfile(RULES, target)
        print(f"  wrote {target}")
    by_hand = keep_local_bin()
    return failed + ([by_hand] if by_hand else [])


def project_folder(typed: str) -> Path | str:
    """The folder someone typed or pasted, or a sentence saying what's wrong with it."""
    typed = typed.strip().strip("\"'")
    if not typed:
        return "Choose a project folder first."
    folder = Path(typed).expanduser()
    if not folder.is_dir():
        return f"There's no folder at {folder}."
    folder = folder.resolve()
    if folder == Path.home().resolve() or folder == folder.parent:
        return "Choose one project's folder, not your whole home folder or drive."
    return folder


def project_guards(folder: Path | str, action: str) -> tuple[int, str]:
    """Add the project rules to a folder, or check its files. Returns 0, 1 when problems were found, or 2, and what to show."""
    folder = project_folder(str(folder))
    node = shutil.which("node")
    if isinstance(folder, str) or not node:
        return 2, folder if isinstance(folder, str) else "This needs Node.js. Set up this computer first."
    if action == "changes" and subprocess.run(["git", "rev-parse", "--verify", "-q", "HEAD"], cwd=folder,
                                              stdin=subprocess.DEVNULL, capture_output=True).returncode:
        return 2, ("This folder isn't a Git project or has no commits yet, so there's nothing to compare with. "
                   "Check every file instead.")
    args = {"add": ["init"], "check": ["scan"], "changes": ["scan", "--diff"]}[action]
    out = subprocess.run([node, str(GUARDS), *args, str(folder)], cwd=folder, stdin=subprocess.DEVNULL, capture_output=True,
                         text=True, encoding="utf-8", errors="replace")
    return out.returncode, (out.stdout + out.stderr).strip().replace(str(folder) + os.sep, "")


def hand_over(cmd: list[str]) -> int:
    """Run a command that takes over the terminal. Ctrl+C is for that command, so it doesn't stop this one."""
    before = signal.signal(signal.SIGINT, lambda *_: None)
    try:
        return subprocess.run(cmd).returncode
    finally:
        signal.signal(signal.SIGINT, before)


def own_python() -> Path | None:
    """Our private .venv, with the menu and the YAML reader in it. Nothing goes in your own Python."""
    python = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    wanted, installed = ROOT / "requirements.txt", VENV / "requirements.txt"
    if not (python.is_file() and installed.is_file() and installed.read_bytes() == wanted.read_bytes()):
        print("Getting cablebox ready. This only happens the first time and after an update.", file=sys.stderr, flush=True)
        pip = [str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--require-hashes", "-r", str(wanted)]
        if (subprocess.run([sys.executable, "-m", "venv", "--clear", str(VENV)], stdout=sys.stderr).returncode
                or subprocess.run(pip, stdout=sys.stderr).returncode):
            print("\ncablebox couldn't get ready. The message above says why. Check your internet connection, then run "
                  "this again.", file=sys.stderr)
            return None
        shutil.copyfile(wanted, installed)
    return python


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="kit.py", description=__doc__ + " Without a command, it opens the menu.",
                                 epilog="Agents: AGENTS.md says how to set up a computer for someone with --json.")
    commands = ap.add_subparsers(dest="command", metavar="COMMAND")
    adders = {}
    for name, about in (("choices", "everything in the menu, and whether it's here already"),
                        ("plan", "what install would do"),
                        ("install", "add what's missing"),
                        ("guards", "check a project's files against the project rules, or add the rules"),
                        ("list", "rewrite SKILLS.md from kit.yaml")):
        adders[name] = commands.add_parser(name, help=about, description=about[0].upper() + about[1:] + ".")
        if name != "list":
            adders[name].add_argument("--json", action="store_true",
                                      help="print one line of JSON, and never wait for the keyboard")
    for name in ("plan", "install"):
        adders[name].add_argument("--with", dest="chosen", nargs="+", default=[], metavar="NAME",
                                  help="optional plugins to add to the base box, by name or by section, or all")
    adders["install"].add_argument("--yes", action="store_true",
                                   help="with --json: the user has seen the plan and agreed. Without it, --json only shows the plan")
    adders["guards"].add_argument("folder", help="the project's folder")
    what = adders["guards"].add_mutually_exclusive_group()
    what.add_argument("--add", dest="action", action="store_const", const="add", default="check",
                      help="write .cablebox/guards.json and lint settings into the project. Files already there are kept")
    what.add_argument("--changes", dest="action", action="store_const", const="changes",
                      help="check only what changed since the last commit")
    args = ap.parse_args(argv)
    if not args.command and not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("The menu needs a terminal. Without one, use: kit.py plan, or kit.py install", file=sys.stderr)
        return 2
    if Path(sys.prefix).resolve() != VENV.resolve():
        python = own_python()
        return hand_over([str(python), str(ROOT / "kit.py"), *(sys.argv[1:] if argv is None else argv)]) if python else 1
    if not args.command:
        return hand_over([sys.executable, str(ROOT / "app.py")])
    if getattr(args, "json", False):
        import api
        return api.answer(args)
    if args.command == "guards":
        code, text = project_guards(args.folder, args.action)
        print(text)
        return code
    kit = load_kit()
    if args.command == "list":
        SKILLS.write_text(skills_page(kit), encoding="utf-8", newline="\n")
        return 0
    if args.command == "choices":
        import api
        for item in api.choices(kit)["choices"]:
            print(f"{item['status']:<10} {item['section']:<12} {item['name']:<26} {item['about'] or ', '.join(item['needs'])}")
        return 0
    chosen = set(args.chosen)
    if args.command == "plan":
        return 0 if show(look(kit, chosen)) else 1
    failed = install(kit, chosen)
    print()
    done = show(look(kit, chosen))
    for problem in failed:
        print(f"FAILED     {problem}", file=sys.stderr)
    if done:
        print("\nReady. Open a new terminal and run claude.")
    return 0 if done and not failed else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit("\nStopped. Run it again to carry on where it left off.")
