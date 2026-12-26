---
name: recommended-tools
description: A list of useful tools that aren't installed, and when each is worth suggesting to the user. Check it before sending subagents to explore a codebase, when you keep searching without finding the right code, when a library's API isn't what you remembered, and before a many-file refactor, a dependency or secrets audit, a first public release, CI workflow edits or browser performance work. Also check it for work on a real microcontroller board, 3D parts, circuit boards, a lot of Rust, GPU memory for a local model, Obsidian notes or scientific data, and when a project uses Angular, .NET, MongoDB, Cloudflare Workers, native Android, Expo, Flutter, Godot or Zephyr.
---

Find the row that matches what's slowing the work down. If the tool is already installed, use it. If it isn't, and it
would save real effort here, suggest it to the user in two or three sentences: what you noticed, what the tool would
change, its catch, and the link. Then carry on without it.

Install nothing until the user says yes, and take the steps from the tool's own page. Suggest a tool once; if the user
passes, drop it. If nothing here clearly fits, say nothing.

| When | Tool | Catch |
| :--- | :--- | :--- |
| You're searching a large codebase again and again, or about to send subagents to explore one | [CodeGraph](https://github.com/colbymchenry/codegraph): a local map of functions and calls that answers "how does this work" and "what calls this". Read [references/codegraph.md](references/codegraph.md) before suggesting it | Savings vary by project; not worth it in a small one |
| The same code pattern has to change in many files | [ast-grep](https://github.com/ast-grep/ast-grep): finds and rewrites code by its structure instead of its text | You write a pattern for each change |
| A library doesn't behave the way you remember, and its docs aren't in the project | [Context7](https://github.com/upstash/context7): current library docs from the command line | Queries go to Upstash; its setup signs you in |
| A page is slow in the browser and you need a trace | [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp): performance traces, network and console | Adds many tools; sends Google usage statistics unless started with `--no-usage-statistics` |
| A repo is about to go public, or a secret may be in its history | [Gitleaks](https://github.com/gitleaks/gitleaks): scans files and Git history for secrets | Only security patches from now on |
| Dependencies need a check for known vulnerabilities, across languages | [OSV-Scanner](https://github.com/google/osv-scanner): reads lockfiles and checks them against the OSV database | Sends package names and versions, unless run with `--offline` |
| You're writing or fixing GitHub Actions workflows | [actionlint](https://github.com/rhysd/actionlint) for mistakes, [zizmor](https://github.com/zizmorcore/zizmor) for security holes | Two separate tools |
| You're changing shell scripts that matter | [ShellCheck](https://github.com/koalaman/shellcheck): catches quoting and portability bugs | Not for PowerShell |
| Docs have many links that may be dead | [lychee](https://github.com/lycheeverse/lychee): checks every link | Requests each linked site |
| You need to flash a real microcontroller, read its logs or explain a crash on it | [embedded-debugger](https://github.com/adancurusul/embedded-debugger-mcp): flashes over ST-Link, J-Link and other probes, reads RTT logs and decodes faults | You build it with Rust; it can erase or overwrite the chip |
| The user wants a 3D part or a KiCad circuit board | [text-to-cad](https://github.com/earthtojake/text-to-cad): writes models as Python scripts, exports STEP or STL, and checks boards | A large install that updates itself |
| A private repo is about to be published | [open-sourcing](https://github.com/trailofbits/skills/tree/main/plugins/open-sourcing): a release checklist from Trail of Bits for secrets, license, docs and CI | CC BY-SA 4.0, so changed copies keep that license |
| You're writing a lot of Rust | [rust-skills](https://github.com/leonardomso/rust-skills): 268 rules for idiomatic, fast and safe Rust | Its main file alone is about 39 KB of context |
| The user asks whether a local model fits on their GPU | [hf-mem](https://github.com/huggingface/skills/tree/main/skills/hf-mem): works out the memory a Hugging Face model needs without downloading it | Runs through uv |
| The user keeps notes in Obsidian and wants you to write there | [obsidian-skills](https://github.com/kepano/obsidian-skills): the right format for Obsidian notes, bases and canvases | Only useful with Obsidian |
| The user keeps losing track of context use or rate limits | [Claude HUD](https://github.com/jarrodwatts/claude-hud): shows both in the status line | Replaces the user's own status line |
| The user wants several Claude sessions working on one repo at once | [Worktrunk](https://github.com/max-sixty/worktrunk): gives each session its own Git worktree | Another command to learn |
| The user asks for a deep security scan of a whole codebase | [claude-security](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-security): Anthropic's team of scanning agents | Uses many tokens |
| The user wants every change checked for security as you work | [security-guidance](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/security-guidance): Anthropic's review after each turn and commit | Extra Opus use each time |
| The user does security work, such as audits, fuzzing or CodeQL | [Trail of Bits skills](https://github.com/trailofbits/skills): a set of plugins to pick from | CC BY-SA 4.0; most people need one or two |
| The project uses a framework whose makers or community publish skills for it | [Angular](https://github.com/angular/skills), [.NET](https://github.com/dotnet/skills), [MongoDB](https://github.com/mongodb/agent-skills), [Cloudflare](https://github.com/cloudflare/skills), [Android](https://github.com/android/skills), [Expo](https://github.com/expo/skills), [Flutter](https://github.com/flutter/skills), [Godot 4](https://github.com/jame581/GodotPrompter), [Zephyr RTOS](https://github.com/beriberikix/zephyr-agent-skills) | Suggest only the parts the project needs; MongoDB's plugin also connects to a database |
| The work is biology, chemistry or scientific data analysis | [scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills): 177 skills for research tools | Large, so pick single skills |
