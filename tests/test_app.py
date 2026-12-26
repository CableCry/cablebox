import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app
import kit
from textual.widgets import Button, Input, Label, SelectionList, Static

KIT = kit.load_kit()
EXTRAS = {p["name"] for p in KIT["plugin"] if not p["always"]}


def machine(missing: set[str]) -> dict:
    """What kit.look() would return on a computer where only these plugins and what they need are missing."""
    needed = {name for p in KIT["plugin"] if p["name"] in missing for name in p["needs"]}
    return {
        "tools": [(t, t["name"] not in needed) for t in KIT["tool"]],
        "claude": True,
        "plugins": [(p["id"], "install" if p["name"] in missing else "ok") for p in KIT["plugin"]],
        "rules": "ok",
        "extra": [],
    }


class Menu(unittest.IsolatedAsyncioTestCase):
    async def start(self, look):
        patch = mock.patch.object(kit, "look", look)
        patch.start()
        self.addCleanup(patch.stop)
        menu = app.Cablebox()
        run = menu.run_test()
        pilot = await run.__aenter__()
        self.addAsyncCleanup(run.__aexit__, None, None, None)
        await self.settle(menu, pilot)
        return menu, pilot

    async def settle(self, menu, pilot):
        # Not every worker: the folder tree keeps one running for as long as it's open.
        while ours := [w for w in menu.workers if w.group in ("look", "guards")]:
            await menu.workers.wait_for_complete(ours)
        await pilot.pause()

    def tick(self, menu, name):
        choices = menu.query_one("#choices", SelectionList)
        choices.highlighted = next(i for i in range(choices.option_count) if choices.get_option_at_index(i).value == name)
        choices.action_select()

    async def test_what_is_here_is_ticked_and_the_button_counts_the_rest(self):
        menu, pilot = await self.start(lambda *_: machine({"playwright", "pyright-lsp"}))
        choices, button = menu.query_one("#choices", SelectionList), menu.query_one("#install", Button)
        self.assertEqual(EXTRAS & set(choices.selected), EXTRAS - {"playwright", "pyright-lsp"})
        self.assertTrue(button.disabled)
        self.tick(menu, "pyright-lsp")
        await pilot.pause()
        self.assertEqual((button.disabled, str(button.label)), (False, "Set up 2 things"))
        self.assertIn("Still to install: Pyright", str(menu.query_one("#about", Label).content))

    async def test_what_everyone_gets_stays_ticked(self):
        menu, pilot = await self.start(lambda *_: machine(set()))
        self.tick(menu, "ponytail")
        await pilot.pause()
        self.assertIn("ponytail", menu.query_one("#choices", SelectionList).selected)

    async def test_a_click_ticks_a_row(self):
        menu, pilot = await self.start(lambda *_: machine(EXTRAS))
        choices = menu.query_one("#choices", SelectionList)
        line = next(i for i in range(choices.option_count) if choices.get_option_at_index(i).value == "playwright")
        choices.scroll_to(y=line, animate=False)
        await pilot.pause()
        await pilot.click("#choices", offset=(2, line - choices.scroll_offset.y))
        await pilot.pause()
        self.assertIn("playwright", menu.query_one("#choices", SelectionList).selected)

    async def test_a_recommended_tool_opens_its_page_and_is_never_ticked(self):
        menu, pilot = await self.start(lambda *_: machine(set()))
        with mock.patch.object(menu, "open_url") as opened:
            self.tick(menu, "CodeGraph")
            await pilot.pause()
        opened.assert_called_once_with("https://github.com/colbymchenry/codegraph")
        self.assertNotIn("CodeGraph", menu.query_one("#choices", SelectionList).selected)

    async def test_checking_again_picks_up_an_edit(self):
        menu, pilot = await self.start(lambda *_: machine(set()))
        edited = kit.load_kit()
        edited["items"] = [i for i in edited["items"] if i["name"] != "lychee"]
        with mock.patch.object(kit, "load_kit", return_value=edited):
            await pilot.press("f5")
            await self.settle(menu, pilot)
        self.assertNotIn("lychee", [row.name for row in menu.rows])

    async def test_ticks_survive_checking_again(self):
        menu, pilot = await self.start(lambda *_: machine(EXTRAS))
        self.tick(menu, "pstack")
        await pilot.press("f5")
        await self.settle(menu, pilot)
        self.assertEqual(EXTRAS & set(menu.query_one("#choices", SelectionList).selected), {"pstack"})

    async def test_install_passes_what_was_ticked(self):
        menu, pilot = await self.start(lambda *_: machine(EXTRAS - {"pyright-lsp"}))
        self.tick(menu, "playwright")
        await pilot.pause()
        with (mock.patch.object(kit, "hand_over", return_value=0) as run,
              mock.patch.object(app.sys, "stdin"), mock.patch.object(menu, "suspend")):
            menu.query_one("#install", Button).press()
            await pilot.pause()
        self.assertIs(menu.focused, menu.query_one("#choices"))
        cmd = run.call_args.args[0]
        self.assertEqual((cmd[2:4], set(cmd[4:])), (["install", "--with"], {"playwright", "pyright-lsp"}))

    async def test_a_failed_check_says_why_and_cannot_install(self):
        def broken(*_):
            raise SystemExit("claude plugin list failed")
        menu, _ = await self.start(broken)
        self.assertTrue(menu.query_one("#install", Button).disabled)
        self.assertIn("claude plugin list failed", [n.message for n in menu._notifications][0])

    async def test_guards_are_added_and_the_project_is_checked(self):
        menu, pilot = await self.start(lambda *_: machine(set()))
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True)
            menu.query_one("#folder", Input).value = d
            menu.query_one("#scan-diff", Button).press()
            await pilot.pause()
            await self.settle(menu, pilot)
            self.assertIn("no commits yet", str(menu.query_one("#output", Static).content))
            (Path(d) / "a.py").write_text("try:\n    pass\nexcept:\n    pass\n", encoding="utf-8")
            menu.query_one("#folder", Input).value = f'"{d}"'
            for button, expected in (("#init", "guards.json"), ("#scan", "a.py:3")):
                menu.query_one(button, Button).press()
                await pilot.pause()
                await self.settle(menu, pilot)
                self.assertIn(expected, str(menu.query_one("#output", Static).content))
            self.assertTrue((Path(d) / ".cablebox" / "guards.json").is_file())


class Folder(unittest.TestCase):
    def test_home_and_missing_folders_are_refused(self):
        for typed in ("", "~", "/", "/no/such/folder"):
            self.assertIsInstance(kit.project_folder(typed), str)


if __name__ == "__main__":
    unittest.main()
