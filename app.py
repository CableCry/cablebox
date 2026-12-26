"""The cablebox menu. `python kit.py` opens it; everything it does also works as a plain command."""
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from rich.segment import Segment
from rich.style import Style
from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.strip import Strip
from textual.widgets import (Button, DirectoryTree, Input, Label, SelectionList, Static,
                             TabbedContent, TabPane)
from textual.widgets.selection_list import Selection

import kit

STATUS = {"ok": "ready", "install": "install", "enable": "turn on", "reinstall": "update", "update": "update"}

# The look of Charm's Bubble Tea apps. Mid tones, because the background is whatever the terminal's is.
PURPLE, PINK, GREEN, AMBER, GRAY = "#7D56F4", "#EE6FF8", "#04B575", "#D7932A", "#7A7A7A"
SPINNER = "⣾⣽⣻⢿⡿⣟⣯⣷"

HELP = """Add guards: writes .cablebox/guards.json and lint settings into the project. Files already there are kept.

From then on Claude can't add comments, `any`, `useEffect`, `.unwrap()`, bare `except:`, unsafe C and C++ calls or anything that silences a warning. Code you already have isn't flagged. It also runs your project's own linter and tests. To allow one of these, edit .cablebox/guards.json.

Check my changes: looks for broken rules in what you haven't committed yet. Changes nothing.

Check every file: the same, for the whole project."""


@dataclass
class Row:
    """One line of the list. `steps` maps everything it stands for to what that still needs. With a url it's only a link."""
    section: str
    name: str
    about: str
    always: bool
    steps: dict[str, str]
    url: str = ""


def rows(kit_list: dict, state: dict) -> list[Row]:
    """What kit.yaml lists, in its order, with what kit.look() found when everything was chosen."""
    tools = {t["name"]: "ok" if ok else "install" for t, ok in state["tools"]}
    plugins = dict(state["plugins"])
    found = []
    for item in kit_list["items"]:
        needs, about = {name: tools[name] for name in item["needs"]}, item["about"]
        if item["kind"] == "plugin":
            steps = {item["id"]: plugins[item["id"]], **needs}
        elif item["kind"] == "prompt":
            steps = {kit.PROMPTS: plugins[kit.PROMPTS]}
        elif item["kind"] == "rules":
            steps = {item["name"]: state["rules"]}
        elif item["kind"] == "programs":
            steps = {**needs, "Claude Code": "ok" if state["claude"] else "install"}
            about = about or ", ".join(steps)
        else:
            steps = {}
        found.append(Row(item["section"], item["name"], about, item["always"], steps, item["url"]))
    return found


class Choices(SelectionList):
    """Draws "> ✓ name" where Textual would draw a box, and nothing in front of a section title."""

    BINDINGS = [Binding("j", "cursor_down", show=False), Binding("k", "cursor_up", show=False),
                Binding("enter", "app.focus_next", show=False, priority=True)]

    links: frozenset[str] = frozenset()

    def render_line(self, y: int) -> Strip:
        strip = super().render_line(y)
        line = self.scroll_offset.y + y
        if line >= self.option_count:
            return strip
        option = self.get_option_at_index(line)
        _, mark, _, _, *rest = strip
        if option.disabled:
            return Strip(rest)
        link = option.value in self.links
        here, ticked = line == self.highlighted and self.has_focus, option.value in self.selected
        click = Style(meta=mark.style.meta)
        return Strip([Segment("> " if here else "  ", Style(color=PINK, bold=True) + click),
                      Segment("✓ " if ticked else "→ " if link else "• ", Style(color=GREEN if ticked else GRAY) + click), *rest])


class Folders(DirectoryTree):
    ICON_NODE, ICON_NODE_EXPANDED = "▸ ", "▾ "

    def filter_paths(self, paths):
        return [p for p in paths if not p.name.startswith((".", "$")) and p.name != "node_modules" and self._is_dir(p)]

    @staticmethod
    def _is_dir(path: Path) -> bool:
        try:
            return path.is_dir()
        except OSError:
            return False


class Cablebox(App):
    ENABLE_COMMAND_PALETTE = False
    BINDINGS = [
        Binding("q,ctrl+q", "quit"),
        Binding("f1", "tab('computer')"),
        Binding("f2", "tab('project')"),
        Binding("f5", "refresh"),
    ]
    CSS = f"""
    * {{ scrollbar-size-vertical: 1; scrollbar-color: #4A4A4A; scrollbar-color-hover: {PINK}; scrollbar-color-active: {PINK};
         scrollbar-background: ansi_default; scrollbar-background-hover: ansi_default; scrollbar-background-active: ansi_default; }}
    Screen, TabbedContent, TabPane, ContentSwitcher, Tabs, Label, Static, Horizontal, VerticalScroll {{ background: ansi_default; }}
    Screen {{ padding: 1 2 0 2; color: ansi_default; overflow: hidden; }}
    TabbedContent {{ height: 1fr; }}
    #title {{ height: 1; margin-bottom: 1; }}
    Label {{ width: 1fr; }}
    .hint {{ color: {GRAY}; margin-bottom: 1; }}
    TabPane {{ padding: 1 0 0 0; }}
    Tabs {{ height: 1; }}
    Underline {{ display: none; }}
    Tab {{ padding: 0 3 0 0; color: {GRAY}; opacity: 1; text-opacity: 1; }}
    Tab.-active, Tabs:focus .-active {{ color: {PINK}; background: ansi_default; text-style: bold underline; }}
    #choices, #choices:focus {{ height: 1fr; text-wrap: nowrap; text-overflow: ellipsis; border: none; padding: 0;
                              background: ansi_default; }}
    #choices > .option-list--option {{ color: ansi_default; background: ansi_default; }}
    #choices > .option-list--option-hover {{ background: ansi_default; text-style: underline; }}
    #choices > .option-list--option-highlighted, #choices:focus > .option-list--option-highlighted
        {{ color: {PINK}; background: ansi_default; text-style: bold; }}
    #choices > .option-list--option-disabled {{ color: {PURPLE}; text-style: bold; }}
    #about {{ height: 2; margin-top: 1; }}
    .buttons {{ height: 1; }}
    Button, Button.-primary {{ height: 1; min-width: 0; padding: 0 3; text-wrap: nowrap; margin-right: 2; border: none; background: #4A4A4A;
                             color: #DDDDDD; text-style: none; }}
    Button:hover {{ background: {PURPLE}; color: #FFFDF5; border: none; }}
    Button:focus, Button.-primary:focus {{ background: {PINK}; color: #1A1A1A; text-style: bold; border: none; }}
    Button:disabled {{ background: ansi_default; color: {GRAY}; opacity: 1; text-opacity: 1; padding: 0; }}
    #folder {{ border: round {GRAY}; background: ansi_default; color: ansi_default; }}
    #folder:focus {{ border: round {PINK}; }}
    #folders, #results {{ height: 1fr; border: round {GRAY}; padding: 0 1; background: ansi_default; margin-bottom: 1; }}
    #folders:focus, #results:focus {{ border: round {PINK}; }}
    #folders {{ width: 1fr; color: ansi_default; }}
    #folders > .tree--cursor, #folders:focus > .tree--cursor {{ background: ansi_default; color: {PINK}; text-style: bold; }}
    #folders > .tree--highlight-line {{ background: ansi_default; }}
    #folders > .tree--guides, #folders > .tree--guides-hover, #folders > .tree--guides-selected
        {{ color: {GRAY}; background: ansi_default; text-style: none; }}
    #results {{ width: 2fr; }}
    .keys {{ height: 2; padding-top: 1; color: {GRAY}; }}
    Toast {{ background: ansi_default; border: round {PURPLE}; color: ansi_default; }}
    """

    def __init__(self) -> None:
        super().__init__(ansi_color=True)
        self.kit = kit.load_kit()
        self.rows: list[Row] = []
        self.checking, self.turn = False, 0

    def compose(self) -> ComposeResult:
        yield Static(Text.assemble((" cablebox ", f"bold #FFFDF5 on {PURPLE}"), ("  sets up Claude Code with good tools and skills", GRAY)),
                     id="title")
        with TabbedContent():
            with TabPane("This computer", id="computer"):
                yield Label("One button sets up the base box. Tick anything else you want with it.", classes="hint")
                yield Choices(id="choices")
                yield Label(id="about", classes="hint")
                with Horizontal(classes="buttons"):
                    yield Button("Checking...", id="install", variant="primary", disabled=True)
                yield Static("↑/↓ move • space tick • enter next • f2 a project • f5 recheck • q quit",
                             classes="keys")
            with TabPane("A project", id="project"):
                yield Label("Guards make Claude follow your code rules in one project, and run its tests before it stops.")
                yield Input(placeholder="Pick a folder below, or type or paste its path", id="folder")
                with Horizontal():
                    yield Folders(Path.home(), id="folders")
                    with VerticalScroll(id="results"):
                        yield Static(HELP, id="output", markup=False)
                with Horizontal(classes="buttons"):
                    yield Button("Add guards", id="init", variant="primary")
                    yield Button("Check my changes", id="scan-diff")
                    yield Button("Check every file", id="scan")
                yield Static("tab next • enter open or press • f1 this computer • ctrl+q quit", classes="keys")

    def on_mount(self) -> None:
        self.query_one("#choices").focus()
        self.set_interval(0.1, self.spin)
        self.look()

    def action_tab(self, name: str) -> None:
        # Focus left on the old tab would pull it straight back.
        self.set_focus(None)
        self.query_one(TabbedContent).active = name
        self.call_after_refresh(self.query_one("#choices" if name == "computer" else "#folder").focus)

    def action_refresh(self) -> None:
        self.look()

    @work(thread=True, exclusive=True, group="look")
    def look(self) -> None:
        self.call_from_thread(self.busy)
        kit.use_new_paths()
        try:
            self.kit = kit.load_kit()  # again each time, so F5 picks up an edit
            found = rows(self.kit, kit.look(self.kit, {"all"}))
        except (SystemExit, OSError, ValueError) as e:
            self.call_from_thread(self.look_failed, str(e))
            return
        self.call_from_thread(self.looked, found)

    def busy(self) -> None:
        button = self.query_one("#install", Button)
        button.disabled = self.checking = True

    def spin(self) -> None:
        if self.checking:
            self.turn = (self.turn + 1) % len(SPINNER)
            self.query_one("#install", Button).label = Text.assemble((SPINNER[self.turn], PINK), " Checking this computer")

    def look_failed(self, why: str) -> None:
        self.checking = False
        self.query_one("#install", Button).label = "Couldn't check"
        self.notify(f"{why}\nPress F5 to try again.", title="Couldn't check this computer", severity="error", timeout=30)

    def looked(self, found: list[Row]) -> None:
        self.checking = False
        choices = self.query_one("#choices", Choices)
        ticked = set(choices.selected) if self.rows else {
            row.name for row in found if not row.url and next(iter(row.steps.values())) in ("ok", "reinstall")}
        ticked |= {row.name for row in found if row.always}
        choices.links = frozenset(row.name for row in found if row.url)
        at, self.rows, options, section = choices.highlighted, found, [], None
        for row in found:
            if row.section != section:
                if section:
                    options.append(Selection("", f"gap:{section}", disabled=True))
                section = row.section
                about = self.kit["sections"][section]
                options.append(Selection(Text.assemble(about["title"], (f"  {about['hint']}", f"not bold {GRAY}")),
                                         f"section:{section}", disabled=True))
            options.append(Selection(self.line(row, row.name in ticked), row.name, row.name in ticked))
        with self.prevent(SelectionList.SelectedChanged):
            choices.clear_options()
            choices.add_options(options)
        choices.highlighted = min(at or 1, len(options) - 1)
        self.count()

    def line(self, row: Row, ticked: bool) -> Text:
        step = next((step for step in row.steps.values() if step != "ok"), "ok")
        status = "link" if row.url else STATUS[step] if ticked or step == "ok" else ""
        mark = "" if self.kit["sections"][row.section]["everyone"] or not row.always else " *"
        wide = max(len(r.name) for r in self.rows) + 3
        return Text.assemble(f"{row.name + mark:<{wide}}",
                             (f"{status:<9}", "not bold " + (GRAY if row.url else GREEN if step == "ok" else AMBER)), (row.about, f"not bold {GRAY}"))

    @on(SelectionList.SelectionHighlighted, "#choices")
    def describe(self, event: SelectionList.SelectionHighlighted) -> None:
        row = next((r for r in self.rows if r.name == event.selection.value), None)
        if event.selection_index == 1:
            event.selection_list.scroll_home(animate=False)  # keeps the first section's title in view
        if row:
            own = next(iter(row.steps), "") if row.name != "programs" else ""
            extra = [name for name, step in row.steps.items() if step != "ok" and name != own]
            self.query_one("#about", Label).update(
                Text(f"{row.name}: {row.about}." + (f" Type /cablebox:{row.name} in Claude Code." if kit.PROMPTS in row.steps and row.name != "cablebox" else "")
                     + (f" {row.url}" if row.url else "") + (f" Still to install: {', '.join(extra)}." if extra else "")))

    @on(SelectionList.SelectionToggled, "#choices")
    def toggled(self, event: SelectionList.SelectionToggled) -> None:
        choices, row = event.selection_list, next(r for r in self.rows if r.name == event.selection.value)
        if row.url:
            choices.deselect(row.name)
            self.open_url(row.url)
        elif row.always:
            choices.select(row.name)
        choices.replace_option_prompt_at_index(event.selection_index, self.line(row, row.name in choices.selected))
        self.count()

    def count(self) -> None:
        ticked = self.query_one("#choices", Choices).selected
        todo = {name for row in self.rows if row.name in ticked for name, step in row.steps.items() if step != "ok"}
        button = self.query_one("#install", Button)
        button.disabled = not todo
        button.label = f"Set up {len(todo)} {'thing' if len(todo) == 1 else 'things'}" if todo else "Everything is ready"

    @on(Button.Pressed, "#install")
    def install(self) -> None:
        """Hand the terminal to kit.py, because installers ask for passwords and permission."""
        ticked = self.query_one("#choices", Choices).selected
        chosen = [row.name for row in self.rows if row.name in ticked and not row.always]
        cmd = [sys.executable, str(kit.ROOT / "kit.py"), "install", *(["--with", *chosen] if chosen else [])]
        with self.suspend():
            # Ctrl+C stops the install and comes back here.
            if kit.hand_over(cmd) == 0:
                print("New here? Run `claude` and sign in, then `gh auth login`. In Claude Code, type / to see the new prompts.")
            print("\nPress Enter to go back to the menu.", end="", flush=True)
            sys.stdin.readline()
        self.query_one("#choices").focus()
        self.look()

    @on(DirectoryTree.DirectorySelected)
    def pick(self, event: DirectoryTree.DirectorySelected) -> None:
        self.query_one("#folder", Input).value = str(event.path)

    @on(Button.Pressed, "#init")
    def add_guards(self) -> None:
        self.guards("add")

    @on(Button.Pressed, "#scan")
    def scan(self) -> None:
        self.guards("check")

    @on(Button.Pressed, "#scan-diff")
    def scan_changes(self) -> None:
        self.guards("changes")

    def guards(self, action: str) -> None:
        folder = kit.project_folder(self.query_one("#folder", Input).value)
        if isinstance(folder, str):
            self.notify(folder, severity="warning")
            return
        self.query_one("#output", Static).update("Working...")
        self.run_guards(folder, action)

    @work(thread=True, exclusive=True, group="guards")
    def run_guards(self, folder: Path, action: str) -> None:
        self.call_from_thread(self.show_output, kit.project_guards(folder, action)[1])

    def show_output(self, text: str) -> None:
        self.query_one("#output", Static).update(text)
        self.query_one("#results").scroll_home(animate=False)


if __name__ == "__main__":
    Cablebox().run()
