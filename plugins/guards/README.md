# cablebox-guards

Claude Code hooks for rules that must hold every time. Node 18+, no dependencies. If a guard itself crashes it
lets the action through, so treat it as a safety net and not a sandbox.

## On everywhere

| Guard | Blocks |
| :--- | :--- |
| Secrets | Opening, searching or writing `.env*` (templates are fine), `*.pem`, `*.key`, SSH keys, `*credentials*.json`, and shell commands that name one, such as `cat .env`. Passing one on without showing it is fine, as in `node --env-file=.env` or `ssh -i` |
| Protected files | Hand edits to lockfiles, `.git/`, lint config, and the files that configure the agent itself: settings, hooks, rules, `.mcp.json`, shell profiles. Shell commands that write to one, such as `echo x >> ~/.bashrc`, are blocked too |
| Destructive commands | `--no-verify`, `git push --force` (`--force-with-lease` is fine), `git reset --hard`, `git clean -f`, recursive deletes of `/`, a drive root or the home folder |

The secrets and destructive command guards also check shell commands and files that Claude sends through
[context-mode](https://github.com/mksglu/context-mode).

They look at the command, not at what it goes on to do. A script that opens `.env` itself, Python or JavaScript code, or
a search through a whole folder can still show a secret. Keep keys that matter out of the project folder.

## On when a project asks

These are opinions, so they only run in a project that has `.cablebox/guards.json`. To create one:

```sh
node lib/cli.mjs init <project>
```

It adds a linter or test command only when the project already uses that tool and it's installed.

| Guard | Does |
| :--- | :--- |
| Code rules | Rejects an edit that adds a comment, a suppression (`@ts-ignore`, `eslint-disable`, `noqa`, `#[allow]`), `any`, `useEffect`, `.unwrap()`, bare `except:`, or unsafe C and C++ calls. Existing code is never flagged. |
| Lint after edit | Runs the matching `lint` command and hands failures back to Claude |
| Verify before stop | Runs the `verify` commands when files have changed, and sends Claude back at most 3 times |

```json
{
  "verify": ["npm test"],
  "lint": { "**/*.ts": "npx eslint --max-warnings 0 {file}" },
  "protect": ["migrations/**"],
  "exclude": ["src/generated/**"],
  "comments": "off",
  "allow": ["react/useEffect"],
  "bans": [{ "id": "x/console", "pattern": "console\\.log", "files": ["src/**"], "message": "use the logger" }]
}
```

`allow` turns off one built-in rule by the id shown in its message. Claude can't edit this file; you do.

`verify` and `lint` run as shell commands on your machine. Read `.cablebox/guards.json` in a repository you didn't
write before you open Claude Code there.

## Turn it down

`CABLEBOX_GUARDS=warn` reports without blocking. `CABLEBOX_GUARDS=off` disables everything.

## Use it in CI

```sh
node lib/cli.mjs scan --diff origin/main   # only added lines; exits 1 on a violation
```
