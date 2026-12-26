# cablebox

Set up [Claude Code](https://claude.com/product/claude-code) on a new computer in one go, with plugins, prompts and
safety checks already chosen. You pick what you want from a menu, and it installs what's missing.

![The cablebox menu in a terminal, with a base box on top and optional extras by role below it](docs/menu.svg)

It's the setup I use myself. Take it as it is, or fork it and [make it yours](#change-whats-in-it).

## What you get

- **Tools:** Git, Node.js, GitHub CLI and Claude Code, if you don't have them.
- **[Guards](#guards)** that stop Claude opening secret files and running destructive commands.
- **[Prompts](#prompts)** for whole jobs, such as writing a spec or checking a page in a real browser.
- **[Skills and plugins by other people](#skills-and-plugins-by-other-people):** three for everyone, and
  [more by role](SKILLS.md).
- **[Five working rules](rules/cablebox.md)** that Claude follows in every session, such as asking before it adds a
  dependency.

You need a Claude account that includes Claude Code. cablebox itself is free.

## Set up a computer

**1. Get the folder.** With Git:

```sh
git clone https://github.com/CableCry/cablebox.git
cd cablebox
```

Don't have Git yet? Choose **Code > Download ZIP** at the top of this page, unzip it, and open a terminal in the folder
that has `setup.ps1` in it. On Windows, right-click inside that folder and choose **Open in Terminal**. Setup installs
Git for you.

Keep the folder afterwards, because the plugins are installed from it.

**2. Open the menu.** On Windows, in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File setup.ps1
```

On macOS (with [Homebrew](https://brew.sh)) or Linux (Arch, Debian, Ubuntu or Fedora):

```sh
./setup.sh
```

This installs Python if you don't have it. Windows blocks scripts by default, and the longer command allows only this
one, only this time.

**3. Choose and install.** Use the mouse or the keyboard. Nothing in the list is installed until you press the button.

- **Base box** is for everyone. Each line shows whether you already have it.
- **By role**, such as frontend or languages, is optional. Tick what you want.
- **Recommended** links to other good tools, which cablebox never installs.

**4. Sign in.** Open a new terminal so it finds the new programs. Run `claude` and follow the steps, then do the same
with `gh auth login`.

To add something later, open the menu again. It's safe to repeat. For updates, run `git pull` first, or download the ZIP
again and replace the files in the same folder.

### Or let an agent do it

If you already have Claude Code or another coding agent, it can use cablebox without the menu. Give it this:

> Clone https://github.com/CableCry/cablebox and read its AGENTS.md. Help me choose what fits my work, and show me what
> it will install before you install anything.

You still sign in yourself, and you may have to type your password for some programs.
[AGENTS.md](AGENTS.md#set-up-a-computer-for-someone) has the commands, which print JSON, so your own scripts can use them
too.

### Good to know

- context-mode needs Node.js 24.15 or later. On Ubuntu, Debian and Fedora you may have to install that
  [by hand](https://nodejs.org/en/download). Until you do, everything else is installed without it.
- Some language tools can't be installed for you on every system. Setup carries on without them, and lists them at the end
  with a link.
- `code-security-review`, `dependency-audit` and `skill-scanner` let Claude run commands without asking while they're in
  use. The menu says so too. Leave them out if you don't want that.
- ponytail shows what the current task costs above the prompt, and `/ponytail band off` hides that. It keeps a log of each
  session's cost, tokens and task name on your computer, in `~/.config/ponytail/band`. Claude may also offer to change
  your status line for it. You can say no.
- The menu runs on [Textual](https://textual.textualize.io), kept in a `.venv` in this folder and out of your own
  Python. The first start downloads it.
- Without the menu, for example in a script: `./setup.sh --with frontend pyright-lsp`. It takes names and whole roles
  from [kit.yaml](kit.yaml). `python kit.py plan` (`python3` on macOS and Linux) only lists what's missing.

### Remove it

```sh
claude plugin marketplace remove cablebox
```

This removes the plugins that come from cablebox. Then delete `rules/cablebox.md` from the `.claude` folder in your
home folder, and this folder. On macOS and Linux, setup may also have added a line marked "Added by cablebox" to your
shell's settings. Plugins from Anthropic and programs such as Git stay, so remove those yourself if you no
longer want them.

## Guards

[cablebox-guards](plugins/guards/README.md) blocks these in every project:

- opening or writing secret files, such as `.env` and private keys, also with a shell command like `cat .env`
- editing lockfiles, Git's own files, lint settings or Claude's own settings by hand
- destructive commands, such as `git push --force`, `git reset --hard` or deleting your home folder

They're a safety net and not a sandbox: a script that Claude runs can still read those files. So keep Claude Code's own
permission prompts on.

A project can turn on more: your own checks before Claude may stop, a linter after each edit, and code rules. The
rules are strict: no new comments, no `any` or `useEffect`, no `.unwrap()`, and more in
[the full list](plugins/guards/README.md#on-when-a-project-asks). Open **A project** in
the menu, pick its folder and choose **Add guards**.

## Prompts

Start one by typing its name in Claude Code.

| Prompt | Use it to |
| :--- | :--- |
| `/cablebox:spec` | turn a rough idea into a spec that a fresh session can build from |
| `/cablebox:second-opinion` | have a plan judged by a reviewer who hasn't seen your conversation |
| `/cablebox:newcomer-test` | try a library or guide as a first-time user, with only the docs |
| `/cablebox:docs-check` | find claims in the docs that the code contradicts |
| `/cablebox:ui-check` | look at a page in a real browser at three widths, scan it and fix it |
| `/cablebox:perf-loop` | make something faster, with measurements that hold up |

Claude also starts `ui-check` and `perf-loop` by itself when they fit. The other four wait for you, and cost no
context until then.

Claude Code already covers code review, simplifying, security review and planning, with `/code-review`, `/simplify`,
`/security-review` and plan mode, so there are no prompts for those here.

## Skills and plugins by other people

**[See everything in the menu](SKILLS.md)**, with a link to each one's source and who made it.

- **For everyone:** [ponytail](https://github.com/DietrichGebert/ponytail) steers Claude toward the least code that
  works, [context-mode](#about-context-mode) keeps long output out of the conversation, and seven skills from
  [pstack](https://github.com/cursor/plugins/tree/main/pstack) explain, test and verify code. Those seven wait until you
  type their name, for example `/pstack-picks:how`.
- **By role, if you tick them:** planning, frontend, backend, languages, security and more.

Plugins that aren't from Anthropic are pinned to one commit in
[marketplace.json](.claude-plugin/marketplace.json), so an update there can't change your setup by surprise. If you'd
rather have the newest version of one, follow its link and install it from there. If you already have a plugin with the
same name from somewhere else, cablebox keeps yours, shows it as ready and doesn't pin it.

### About context-mode

- It needs Node.js 24.15 or later, and Git for Windows on Windows.
- Its [Elastic License 2.0](https://github.com/mksglu/context-mode/blob/main/LICENSE) lets you use, change and share
  it for free, at work too. You can't offer it to others as a hosted service, get around its license keys or remove its
  notices.
- A smaller conversation isn't always a smaller bill, because Claude may run more steps to find what was left out.
  Compare your own usage with and without it.
- "Sandbox" here means that output stays out of the conversation. The code still runs with your files and your network.

## Recommended tools

The last part of the menu links to good tools that cablebox doesn't install.
[The list](plugins/cablebox/skills/recommended-tools/SKILL.md) says when each one helps and what its catch is. Claude
checks it too: when the work calls for a tool, it suggests one, and installs nothing without your yes. You can also ask
with `/cablebox:recommended-tools`.

## Change what's in it

Everything in the menu is in [kit.yaml](kit.yaml): the sections, what's in them, their descriptions and how to install
each program. Edit it in any text editor, save it, and press F5 in the menu. If something is wrong, the menu says what
and where.

- **Move something:** cut its lines and paste them under another section. Under `base`, everyone gets it.
- **Take something out:** delete its lines.
- **Find what you're missing:** `python kit.py plan` ends with the plugins on your computer that the kit doesn't list.
- **Add a skill, prompt or tool:** [AGENTS.md](AGENTS.md) has the steps and the tests to run. Claude Code reads it too, so
  you can open this folder in Claude Code and ask for the change.

## License

cablebox is under the [MIT license](LICENSE). The plugins it installs keep their own. Two to know about:
context-mode (Elastic License 2.0) and unslop by Damir Sokolovsky (CC BY 4.0). [SKILLS.md](SKILLS.md) names any other
license that asks something of you.
