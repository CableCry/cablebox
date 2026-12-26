import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import api
import kit

KIT = kit.load_kit()


def state(plugin_step="ok", tools_ok=True, rules="ok", path=None):
    def look(kit_data, chosen):
        tools, plugins = kit.select(kit_data, chosen)
        return {"tools": [(t, tools_ok) for t in tools], "claude": True, "rules": rules, "path": path, "extra": [],
                "plugins": [(p["id"], plugin_step) for p in plugins]}
    return mock.patch.object(kit, "look", look)


class Choices(unittest.TestCase):
    def test_every_item_is_there_with_a_status(self):
        with state("install"):
            found = {c["name"]: c for c in api.choices(KIT)["choices"]}
        self.assertEqual(list(found), [i["name"] for i in KIT["items"]])
        self.assertEqual((found["playwright"]["status"], found["playwright"]["optional"]), ("install", True))
        self.assertEqual((found["ponytail"]["optional"], found["spec"]["optional"]), (False, False))
        self.assertEqual(found["Gitleaks"]["status"], "link only")


class Plan(unittest.TestCase):
    def test_nothing_to_do(self):
        with state():
            self.assertEqual(api.plan(KIT, {"all"}), {"ready": True, "steps": []})

    def test_steps_match_the_choice(self):
        with state("install"):
            steps = api.plan(KIT, {"playwright"})["steps"]
        self.assertIn("playwright", [s["name"] for s in steps])
        self.assertNotIn("frontend-design", [s["name"] for s in steps])
        self.assertTrue(all(s["url"] for s in steps))

    def test_a_plugin_is_skipped_when_its_program_has_to_be_installed_by_hand(self):
        with state("install", tools_ok=False), mock.patch.object(kit, "find_manager", lambda: None):
            steps = {s["name"]: s for s in api.plan(KIT, {"rust-analyzer-lsp"})["steps"]}
        self.assertEqual(steps["rust-analyzer"]["action"], "by hand")
        self.assertEqual(steps["rust-analyzer-lsp"]["action"], "skip")
        self.assertIn("rust-analyzer", steps["rust-analyzer-lsp"]["why"])


class Install(unittest.TestCase):
    def test_nothing_is_installed_before_the_user_agrees(self):
        with state("install"), mock.patch.object(kit, "install") as install:
            result, code = api.install(KIT, set(), agreed=False)
            install.assert_not_called()
            self.assertEqual((result["ok"], code), (False, 2))
            self.assertTrue(result["steps"])
            install.return_value = ["x: failed"]
            result, code = api.install(KIT, set(), agreed=True)
        self.assertEqual((result["ok"], result["failed"], code), (False, ["x: failed"], 1))

    def test_a_path_change_is_in_the_plan_and_waits_for_a_yes(self):
        with state(path="/home/x/.bashrc"), mock.patch.object(kit, "install") as install:
            result, code = api.install(KIT, set(), agreed=False)
        install.assert_not_called()
        self.assertEqual((code, [s["action"] for s in result["steps"]]), (2, ["add"]))
        self.assertIn("/home/x/.bashrc", result["steps"][0]["about"])

    def test_nothing_runs_when_nothing_is_left(self):
        for agreed in (False, True):
            with state(), mock.patch.object(kit, "install") as install:
                result, code = api.install(KIT, set(), agreed)
            install.assert_not_called()
            self.assertEqual((result["ok"], code), (True, 0))

    def test_sudo_never_waits_for_a_password(self):
        with mock.patch.object(kit, "CAN_ASK", False), mock.patch.object(kit.shutil, "which", lambda c: c), \
                mock.patch.object(kit.subprocess, "run") as run, mock.patch("builtins.print"):
            kit.run(["sudo", "true"])
        self.assertEqual(run.call_args[0][0], ["sudo", "-n", "true"])


class CommandLine(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "a fake claude is a shell script")
    def test_an_answer_that_is_not_json_is_an_error_in_json(self):
        with tempfile.TemporaryDirectory() as d:
            fake = Path(d, "claude")
            fake.write_text("#!/bin/sh\necho hello\n", encoding="utf-8")
            fake.chmod(0o755)
            with mock.patch.dict(os.environ, PATH=f"{d}{os.pathsep}{os.environ['PATH']}"):
                result, code = self.kit("plan")
        self.assertIn("didn't answer in JSON: hello", result["error"])
        self.assertEqual(code, 2)

    def kit(self, *args):
        with tempfile.TemporaryDirectory() as d:
            out = subprocess.run([sys.executable, str(ROOT / "kit.py"), *args, "--json"], capture_output=True, text=True,
                                 encoding="utf-8", env={**os.environ, "CLAUDE_CONFIG_DIR": d})
        return json.loads(out.stdout), out.returncode

    def test_a_wrong_name_is_an_error_in_json(self):
        result, code = self.kit("plan", "--with", "frontnd")
        self.assertIn("unknown: frontnd", result["error"])
        self.assertEqual(code, 2)

    def test_guards(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "a.py").write_text("x = 1  # hi\n", encoding="utf-8")
            self.assertEqual(self.kit("guards", d, "--add")[1], 0)
            self.assertTrue(Path(d, ".cablebox", "guards.json").is_file())
            result, code = self.kit("guards", d)
            self.assertEqual((result["problems"][0]["file"], result["problems"][0]["line"], code), ("a.py", 1, 1))
        self.assertIn("no folder", self.kit("guards", d)[0]["error"])


if __name__ == "__main__":
    unittest.main()
