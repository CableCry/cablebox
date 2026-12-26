# CodeGraph

MIT license. Checked at version 1.6.7 on 2026-12-25.

**Suggest it** when the codebase is too big to read and the questions are about how parts connect. Skip it for small
projects and for names a single search finds.

**Be straight about the savings.** The author measured 62% fewer tokens on seven open-source projects. An
[independent test](https://menges.dev/writing/code-graph-mcp-servers-tested/) on private code found no savings on most
questions. Its answers are long and stay in the conversation, and it adds about 2,000 tokens to a session in an indexed
project.

**If the user says yes:**

```sh
npm install --global @colbymchenry/codegraph
codegraph telemetry off
claude mcp add --scope user codegraph -- codegraph serve --mcp --no-telemetry
```

On Windows, run the last line in PowerShell with `cmd /c codegraph` in place of the second `codegraph`.

Then, in each project to index, run `codegraph init --local-only`, and start a new Claude Code session. The index stays
on the computer, out of Git, and updates itself while Claude Code is open.

`codegraph install` would connect it too, but it also edits the user's global settings and `CLAUDE.md`.

**To remove it:** `codegraph uninit` in each project, `claude mcp remove --scope user codegraph`, then
`npm uninstall --global @colbymchenry/codegraph`.
