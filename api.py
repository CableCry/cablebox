"""The menu's actions for an agent or a script: the same data as JSON, with nothing that waits for a keyboard."""
import json
import os
import re
import shlex
import subprocess
import sys
import traceback

import kit

CONFIRM = "Nothing was installed. Show these steps to the user, and run this again with --yes once they agree."
NEXT = "Ask the user to open a new terminal, run `claude` and sign in, then run `gh auth login`. New plugins load in new sessions."


def as_text(cmd: list[str]) -> str:
    return subprocess.list2cmdline(cmd) if os.name == "nt" else shlex.join(cmd)


def choices(kit_data: dict) -> dict:
    """Everything in the menu, and whether it's here already."""
    state = kit.look(kit_data, {"all"})
    plugins, tools = dict(state["plugins"]), {t["name"]: ok for t, ok in state["tools"]}

    def status(item: dict) -> str:
        if item["kind"] == "link":
            return "link only"
        if item["kind"] == "rules":
            return state["rules"]
        if item["kind"] == "programs":
            return "ok" if state["claude"] and all(tools[name] for name in item["needs"]) else "install"
        return plugins[item["id"] if item["kind"] == "plugin" else kit.PROMPTS]

    return {"choices": [{"name": i["name"], "section": i["section"], "kind": i["kind"], "status": status(i),
                         "optional": i["kind"] == "plugin" and not i["always"], "about": i["about"], "needs": i["needs"],
                         **({"url": i["url"]} if i["url"] else {})} for i in kit_data["items"]],
            "extra": state["extra"]}


def plan(kit_data: dict, chosen: set[str]) -> dict:
    """What install would do with this choice, in order."""
    state, manager = kit.look(kit_data, chosen), kit.find_manager()
    items = {i["id"]: i for i in kit_data["plugin"]}
    entries = {f"{name}@{kit.OURS}": entry for name, entry in kit.marketplace_entries().items()}
    steps, by_hand = [], set()
    for tool, ok in state["tools"]:
        if ok:
            continue
        cmd = kit.tool_command(tool, manager, kit.npm_prefix())
        if not cmd:
            by_hand.add(tool["name"])
        steps.append({"kind": "program", "name": tool["name"], "action": "install" if cmd else "by hand",
                      "command": as_text(cmd) if cmd else None, "url": tool["url"]})
    if not state["claude"]:
        steps.append({"kind": "program", "name": "Claude Code", "action": "install", "command": kit.claude_command()[-1],
                      "url": "https://claude.com/product/claude-code"})
    for pid, action in state["plugins"]:
        if action == "ok":
            continue
        item = items[pid]
        step = {"kind": "plugin", "name": item["name"], "action": action, "about": item["about"],
                "url": kit.source_url(item, entries.get(pid))}
        if missing := [name for name in item["needs"] if name in by_hand]:
            step |= {"action": "skip", "why": f"needs {', '.join(missing)}, which has to be installed by hand first"}
        steps.append(step)
    if state["rules"] not in ("ok", None):
        target = kit.config_dir() / "rules" / kit.RULES.name
        steps.append({"kind": "rules", "name": str(target), "action": state["rules"],
                      "about": "rules Claude follows in every session" + (". Your current file is kept as .bak" if target.is_file() else "")})
    if where := state["path"]:
        by_hand = where == kit.BY_HAND
        steps.append({"kind": "path", "name": str(kit.LOCAL_BIN), "action": "by hand" if by_hand else "add",
                      "about": f"add this folder to {'PATH in the shell settings' if by_hand else where}, so new terminals find Claude Code"})
    return {"ready": not steps, "steps": steps}


def install(kit_data: dict, chosen: set[str], agreed: bool) -> tuple[dict, int]:
    before = plan(kit_data, chosen)
    if before["ready"]:
        return {"ok": True, "failed": [], **before, "next": NEXT}, 0
    if not agreed:
        return {"ok": False, "message": CONFIRM, **before}, 2
    failed = kit.install(kit_data, chosen)
    after = plan(kit_data, chosen)
    ok = after["ready"] and not failed
    return {"ok": ok, "failed": failed, **after, "next": NEXT}, 0 if ok else 1


def guards(folder: str, action: str) -> tuple[dict, int]:
    code, text = kit.project_guards(folder, action)
    lines = text.splitlines()
    if code > 1:
        return {"error": text}, 2
    if action == "add":
        return {"ok": True, "output": lines}, 0
    found = [re.match(r"(.+?):(\d+) (\S+) (.*)", line) for line in lines]
    return {"ok": code == 0, "problems": [{"file": m[1], "line": int(m[2]), "rule": m[3], "message": m[4]} for m in found if m]}, code


def answer(args) -> int:
    """Do what the command says and print one line of JSON. Everything else that prints goes to stderr."""
    sys.stdout.flush()
    out = os.dup(1)
    os.dup2(2, 1)
    nothing = os.open(os.devnull, os.O_RDONLY)
    os.dup2(nothing, 0)  # an installer that asks a question gets no answer, so it fails instead of waiting
    kit.CAN_ASK = False
    kit.use_new_paths()
    try:
        if args.command == "guards":
            result, code = guards(args.folder, args.action)
        elif args.command == "choices":
            result, code = choices(kit.load_kit()), 0
        elif args.command == "plan":
            result, code = plan(kit.load_kit(), set(args.chosen)), 0
        else:
            result, code = install(kit.load_kit(), set(args.chosen), args.yes)
    except SystemExit as e:
        result, code = {"error": str(e)}, 2
    except Exception as e:
        traceback.print_exc()
        result, code = {"error": f"{type(e).__name__}: {e}"}, 2
    sys.stdout.flush()
    with os.fdopen(out, "w", encoding="utf-8") as f:
        f.write(json.dumps(result) + "\n")
    return code
