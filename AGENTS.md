# For agents

Two jobs bring you here: setting up someone's computer with cablebox, or changing cablebox itself.

## Set up a computer for someone

People can use the menu, and you can do the same with these commands. Run them from this folder, with `python3` on macOS
and Linux. Each prints one line of JSON and never waits for the keyboard. Progress goes to stderr.

| Command | What it does |
| :--- | :--- |
| `python kit.py choices --json` | lists everything in the menu, and whether it's here already |
| `python kit.py plan --json --with NAME ...` | says what installing this choice would do. Changes nothing |
| `python kit.py install --json --yes --with NAME ...` | does it, and reports what failed and what's left |
| `python kit.py guards FOLDER --json` | checks a project against the project rules. `--changes` checks only uncommitted work |
| `python kit.py guards FOLDER --json --add` | turns the project rules on, by writing files into that project |

The base box is always included, so leave out `--with` to get only that. NAME is an optional choice, a whole section such
as `frontend`, or `all`. The first command also puts two Python packages in `.venv` in this folder.

1. Look at `choices`, and ask what kind of work the user does. Suggest the few that fit, not everything.
2. Run `plan` and show the user what it will add, in plain words. Include the programs, anything marked "by hand" or
   "skip", and any warning in `about`, such as running commands without asking.
3. Add `--yes` only after the user has agreed to that plan. If the choice changes, show the new plan first.
4. Tell the user what `failed` says. A command that starts with `sudo` may need their password, so ask them to run it in
   their own terminal, then install again. It's safe to repeat. On Windows, an installer may open an administrator
   prompt, so tell the user to watch for one.
5. Pass on `next`: signing in is for the user to do.

The project rules are strict, and `--add` writes into the user's project, so ask before that too.

If Python 3.11 or later is missing, ask the user first, then run `./setup.sh --json`, or on Windows
`powershell -ExecutionPolicy Bypass -File setup.ps1 --json`. It installs Python and ends with the plan as JSON.

An `error` in the JSON says what to change. The exit code is 0 when it worked, 1 when an install left something undone or
a check found problems, and 2 when it couldn't run or still needs the user's yes. For `plan`, read `ready`.

# Working on cablebox

cablebox sets up Claude Code on someone else's computer, so a mistake here lands on every machine that installs it.
Keep it small, plain and safe to run twice.

## Where things are

| Path | What it is |
| :--- | :--- |
| `kit.yaml` | everything in the menu, and how to install each program. Its first lines explain the format |
| `.claude-plugin/marketplace.json` | every plugin that isn't from Anthropic's list, pinned to a commit |
| `SKILLS.md` | written by `python kit.py list`. Don't edit it |
| `kit.py` | the installer |
| `app.py`, `api.py` | the menu for people, and the JSON for agents. Whatever one can do, the other should too |
| `setup.ps1`, `setup.sh` | get Python, then start `kit.py` |
| `plugins/cablebox/skills/` | our prompts, one folder each |
| `plugins/guards/` | the hooks that block risky actions |
| `plugins/c-baseline/`, `plugins/cpp-baseline/`, `plugins/ui-taste/` | our optional skills |
| `rules/cablebox.md` | the rules copied to every user's computer. The rules for this repo are in this file instead |
| `docs/menu.svg` | the picture in the README |

## Add something

- **A plugin or skill by someone else:** read all of it first, hooks and scripts included, and check that its license
  allows this use. Add it to `marketplace.json` with the full commit you read and "By NAME." in the description, plus
  the license if it's more limited than MIT or Apache 2.0. Then add it to a section of `kit.yaml`. Link to other
  people's work; don't copy it in here.
- **A plugin from Anthropic's list:** only `kit.yaml`, with a name that ends in `@claude-plugins-official`.
- **A prompt of ours:** `plugins/cablebox/skills/NAME/SKILL.md`, a `prompt` in `kit.yaml` and a row in the README's
  table. Skip jobs Claude Code already does. Say what a good result is, what only the user knows, and how to check it.
  Leave out steps Claude would take anyway, capital letters and personas.
- **A tool to recommend:** a `link` in `kit.yaml` and a row in `plugins/cablebox/skills/recommended-tools/SKILL.md`
  that says when it helps and what its catch is.
- **A rule that must always hold:** make it a guard, with a test.

The base box goes to everyone, so ask the owner before adding to it. The same goes for a new Python or Node dependency.

## Check it

Run `python kit.py list` after any change to `kit.yaml` or `marketplace.json`, then all of these:

```sh
.venv/bin/python -m unittest discover -s tests     # .venv\Scripts\python on Windows
node --test plugins/guards/test/guards.test.mjs
claude plugin validate .
```

Opening the menu once creates `.venv`. GitHub runs the first two on Windows, macOS and Linux. Changes to setup also need
a real run, with `CLAUDE_CONFIG_DIR` set to an empty folder so your own Claude Code setup stays as it is. Everything
has to work on Windows PowerShell 5.1, which is what a new PC has.

## Never commit

- Keys, tokens, passwords, `.env` files, or real ones in tests and examples
- Personal details: names of people who didn't publish them, email addresses, home folder paths, private project names
- `.venv`, or anything else the scripts generate, apart from `SKILLS.md`

If a secret does get committed, revoke it first. Deleting it from the files doesn't remove it from the history.
