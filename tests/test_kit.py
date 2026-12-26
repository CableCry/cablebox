import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import kit

KIT = kit.load_kit()
MARKET = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
SKILLS = sorted((ROOT / "plugins" / "cablebox" / "skills").glob("*/SKILL.md"))


class Selection(unittest.TestCase):
    def test_a_choice_brings_the_tools_it_needs(self):
        tools, plugins = kit.select(KIT, set())
        self.assertTrue(all(p["always"] for p in plugins))
        self.assertIn("Node.js 24.15+", [t["name"] for t in tools])
        tools, plugins = kit.select(KIT, {"pyright-lsp"})
        self.assertEqual([p["id"] for p in plugins if not p["always"]], ["pyright-lsp@claude-plugins-official"])
        self.assertIn("Pyright", [t["name"] for t in tools])

    def test_a_section_selects_everything_in_it(self):
        _, plugins = kit.select(KIT, {"frontend"})
        self.assertEqual({p["section"] for p in plugins if not p["always"]}, {"frontend"})

    def test_all_selects_everything(self):
        tools, plugins = kit.select(KIT, {"all"})
        self.assertEqual((len(tools), len(plugins)), (len(KIT["tool"]), len(KIT["plugin"])))

    def test_unknown_name_shows_the_choices(self):
        with self.assertRaisesRegex(SystemExit, "unknown: frontnd.*playwright.*frontend"):
            kit.select(KIT, {"frontnd"})


class Commands(unittest.TestCase):
    def tool(self, check):
        return next(t for t in KIT["tool"] if t["check"] == check)

    def test_each_package_manager(self):
        node = self.tool("node")
        self.assertEqual(kit.tool_command(node, "pacman", None)[-2:], ["nodejs", "npm"])
        self.assertEqual(kit.tool_command(node, "winget", None)[-2:], ["--id", "OpenJS.NodeJS.LTS"])

    def test_npm_tools_go_under_the_prefix(self):
        cmd = kit.tool_command(self.tool("pyright-langserver"), "apt", "/home/u/.local")
        self.assertEqual(cmd, ["npm", "install", "--global", "--prefix", "/home/u/.local", "pyright"])

    def test_a_tool_that_is_too_old_is_not_ok(self):
        self.assertTrue(kit.tool_ok({"check": Path(sys.executable).name, "min": "3.11"}))
        self.assertFalse(kit.tool_ok({"check": Path(sys.executable).name, "min": f"3.{sys.version_info.minor + 1}"}))
        self.assertFalse(kit.tool_ok({"check": "no-such-command"}))

    def test_no_package_means_by_hand(self):
        self.assertIsNone(kit.tool_command(self.tool("rust-analyzer"), "winget", None))
        self.assertIsNone(kit.tool_command(self.tool("git"), None, None))


class Steps(unittest.TestCase):
    def test_plugin_steps(self):
        pid, pinned = "x@cablebox", {"x@cablebox": "a" * 40}
        on, off = {pid: {"enabled": True}}, {pid: {"enabled": False}}
        self.assertEqual(kit.plugin_step(pid, {}, {}, pinned, {}), "install")
        self.assertEqual(kit.plugin_step(pid, on, {pid: "a" * 40}, pinned, {}), "ok")
        self.assertEqual(kit.plugin_step(pid, on, {pid: "b" * 40}, pinned, {}), "reinstall")
        self.assertEqual(kit.plugin_step(pid, off, {pid: "a" * 40}, pinned, {}), "enable")
        name = pid.split("@")[0]
        self.assertEqual(kit.plugin_step(pid, {f"{name}@elsewhere": {"enabled": True}}, {}, pinned, {}), "ok")
        self.assertEqual(kit.plugin_step(pid, {f"{name}@elsewhere": {"enabled": False}}, {}, pinned, {}), "install")

    def test_an_edited_local_plugin_is_reinstalled(self):
        with tempfile.TemporaryDirectory() as d:
            source, copy = Path(d) / "source", Path(d) / "copy"
            for folder in (source, copy):
                folder.mkdir()
                (folder / "SKILL.md").write_text("one", encoding="utf-8")
            have = {"x@cablebox": {"enabled": True, "installPath": str(copy)}}
            step = lambda: kit.plugin_step("x@cablebox", have, {}, {}, {"x@cablebox": source})
            self.assertEqual(step(), "ok")
            (source / "SKILL.md").write_text("two", encoding="utf-8")
            self.assertEqual(step(), "reinstall")

    def test_rules_steps(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "cablebox.md"
            self.assertEqual(kit.rules_step(target), "install")
            target.write_text("mine", encoding="utf-8")
            self.assertEqual(kit.rules_step(target), "update")
            target.write_text(kit.RULES.read_text(encoding="utf-8"), encoding="utf-8")
            self.assertEqual(kit.rules_step(target), "ok")


class NewTerminals(unittest.TestCase):
    def test_windows_path_is_added_once_and_keeps_the_rest(self):
        folder = Path("C:/Users/u/.local/bin")
        new = kit.windows_path_with(r"%USERPROFILE%\tools;C:\x", folder)
        self.assertEqual(new, rf"%USERPROFILE%\tools;C:\x;{folder}")
        self.assertIsNone(kit.windows_path_with(new.upper().replace("%USERPROFILE%", "C:") + "\\", folder))

    @unittest.skipIf(os.name == "nt", "Windows uses the registry")
    def test_shell_file_gets_one_line_and_keeps_the_rest(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ, HOME=d, SHELL="/bin/zsh"), \
                mock.patch.object(kit, "LOCAL_BIN", Path(d) / ".local" / "bin"), mock.patch.object(kit, "START_PATH", "/usr/bin"):
            rc = Path(d) / ".zshrc"
            rc.write_text("alias x=y", encoding="utf-8")
            self.assertIsNone(kit.path_step())
            self.assertEqual(kit.path_step(coming=True), str(rc))
            kit.LOCAL_BIN.mkdir(parents=True)
            self.assertEqual(kit.path_step(), str(rc))
            self.assertIsNone(kit.keep_local_bin())
            self.assertIsNone(kit.path_step())
            first = rc.read_text(encoding="utf-8")
            kit.keep_local_bin()
            self.assertEqual(rc.read_text(encoding="utf-8"), first)
            self.assertTrue(first.startswith("alias x=y\n"))
            self.assertEqual(first.count('export PATH="$HOME/.local/bin:$PATH"'), 1)
            os.environ["SHELL"] = "/usr/bin/fish"
            self.assertIn("PATH", kit.keep_local_bin())


class Editing(unittest.TestCase):
    """kit.yaml is edited by hand, so a mistake has to say what to change."""

    def load(self, old, new):
        text = kit.KIT.read_text(encoding="utf-8")
        self.assertIn(old, text)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "kit.yaml"
            path.write_text(text.replace(old, new, 1), encoding="utf-8")
            return kit.load_kit(path)

    def test_moving_an_item_to_the_base_box_gives_it_to_everyone(self):
        item = "      - plugin: playwright@claude-plugins-official\n        about: lets Claude drive a browser\n"
        item += "        source: https://github.com/anthropics/claude-plugins-official/tree/main/external_plugins/playwright\n"
        text = kit.KIT.read_text(encoding="utf-8").replace(item, "")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "kit.yaml"
            path.write_text(text.replace("    items:\n", "    items:\n" + item, 1), encoding="utf-8")
            _, plugins = kit.select(kit.load_kit(path), set())
        self.assertIn("playwright", [p["name"] for p in plugins])

    def test_mistakes_are_explained(self):
        for old, new, message in (
            ("about: lets Claude drive", "about: browser: lets Claude drive", r"line \d+.*quotes"),
            ("- plugin: ponytail@cablebox", "- plugin: ponytale@cablebox", "ponytale@cablebox isn't in .*marketplace.json"),
            ("- plugin: ponytail@cablebox", "- plugin: ponytail", "ponytail has to end in @cablebox"),
            ("- prompt: spec", "- prompt: specs", "no prompt called specs"),
            ("- prompt: spec", "- promt: spec", "exactly one of: plugin, prompt"),
            ("needs: [Pyright]", "needs: [Pyrite]", "Pyrite, which isn't under `tools`"),
            ("- prompt: spec", "- prompt: perf-loop", "perf-loop is listed twice"),
            ("    everyone: yes\n", "", "everyone: yes"),
        ):
            with self.subTest(new), self.assertRaisesRegex(SystemExit, message):
                self.load(old, new)

    def test_versions_stay_as_typed(self):
        tools = self.load("min: 24.15", "min: 24.10")["tool"]
        self.assertIn("24.10", [t.get("min") for t in tools])


class Lists(unittest.TestCase):
    def test_descriptions_are_short(self):
        for item in KIT["items"]:
            with self.subTest(item["name"]):
                self.assertLessEqual(len(item["about"]), 80)

    def test_every_tool_is_used(self):
        self.assertEqual({t["name"] for t in KIT["tool"]}, {name for item in KIT["items"] for name in item["needs"]})

    def test_recommended_tools_match_the_prompt(self):
        prompt = (ROOT / "plugins" / "cablebox" / "skills" / "recommended-tools" / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual({i["url"] for i in KIT["items"] if i["kind"] == "link"}, set(re.findall(r"\]\((https://[^)]+)\)", prompt)))

    def test_every_prompt_is_listed(self):
        self.assertEqual({i["name"] for i in KIT["items"] if i["kind"] == "prompt"}, {path.parent.name for path in SKILLS})

    def test_every_cablebox_plugin_is_in_the_marketplace(self):
        listed = {p["id"].split("@")[0] for p in KIT["plugin"] if p["id"].endswith("@cablebox")}
        self.assertEqual(listed, {p["name"] for p in MARKET["plugins"]})

    def test_third_party_plugins_are_pinned_to_a_full_commit(self):
        for p in MARKET["plugins"]:
            if isinstance(p["source"], dict):
                self.assertRegex(p["source"]["sha"], r"^[0-9a-f]{40}$")
            else:
                manifest = json.loads((ROOT / p["source"] / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
                self.assertEqual(manifest["name"], p["name"])


class Skills(unittest.TestCase):
    def test_frontmatter_and_links(self):
        self.assertTrue(SKILLS)
        for path in SKILLS:
            with self.subTest(path.parent.name):
                text = path.read_text(encoding="utf-8")
                head = text.split("---\n")[1]
                self.assertEqual(re.search(r"^name: (.+)$", head, re.M)[1], path.parent.name)
                self.assertLessEqual(len(re.search(r"^description: (.+)$", head, re.M)[1]), 1024)
                for link in re.findall(r"\]\((references/[^)]+)\)", text):
                    self.assertTrue((path.parent / link).is_file(), link)

    def test_skills_page_is_up_to_date(self):
        self.assertEqual(kit.SKILLS.read_text(encoding="utf-8"), kit.skills_page(KIT), "run: python kit.py list")

    def test_readme_lists_every_skill(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for path in SKILLS:
            self.assertIn(f"/cablebox:{path.parent.name}`", readme)


if __name__ == "__main__":
    unittest.main()
