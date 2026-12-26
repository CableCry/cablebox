# Everything in the menu

`python kit.py list` writes this page from [kit.yaml](kit.yaml), so edit that file and not this one.
Our own prompts have a * and come with the cablebox plugin.

## Base box

Everything you need to get going.

- [cablebox](plugins/cablebox): our own prompts, marked * below.
- [ponytail](https://github.com/DietrichGebert/ponytail): steers Claude toward the least code that works. By Dietrich Gebert.
- [cablebox-guards](plugins/guards): stops Claude opening secret files and running destructive commands.
- [context-mode](https://github.com/mksglu/context-mode/tree/15ae6ff672e394b8cb57f59658c38f2b6f243193/plugins/claude-code): keeps long output out of the conversation. Has its own license. By Mert Koseoglu. Elastic License 2.0.
- [pstack-picks](https://github.com/cursor/plugins/tree/c6a1d764ee9eb0308ee099e17c04e566c76128b9/harness/pstack): seven skills by Lauren Tan. Start one by name, like /pstack-picks:how.
- [working rules](rules/cablebox.md): five short rules Claude follows in every session.
- programs: Git, Node.js 18+, GitHub CLI, Claude Code.

## General

- [session-report](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/session-report): shows which projects and prompts used the most tokens. From Anthropic's list.
- [handoff](https://github.com/mattpocock/skills/tree/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/productivity/handoff): writes a short summary so a fresh session can take over a long one. By Matt Pocock.
- [/cablebox:recommended-tools](plugins/cablebox/skills/recommended-tools/SKILL.md) *: suggests a tool from the list at the bottom when it would help.
- [claude-code-setup](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-code-setup): looks at your project and suggests hooks, skills and tools for it. From Anthropic's list.
- [claude-md-management](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-md-management): checks and improves the CLAUDE.md files that Claude reads. From Anthropic's list.
- [skill-creator](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/skill-creator): helps you write, test and improve your own skills. From Anthropic's list.

## Planning and larger work

- [pstack](https://github.com/cursor/plugins/tree/c6a1d764ee9eb0308ee099e17c04e566c76128b9/harness/pstack/claude-code): Lauren Tan's full set of about 60 skills, including pstack-picks.
- [diagnosing-bugs](https://github.com/mattpocock/skills/tree/688f28b1fffc493a91d0d92f4a41ec1a8a853194/skills/engineering/diagnosing-bugs): reproduces a hard bug before guessing at the cause. By Matt Pocock.
- [/cablebox:perf-loop](plugins/cablebox/skills/perf-loop/SKILL.md) *: makes something faster, with measurements that hold up.
- [/cablebox:spec](plugins/cablebox/skills/spec/SKILL.md) *: turns a rough idea into a spec a fresh session can build from.
- [/cablebox:second-opinion](plugins/cablebox/skills/second-opinion/SKILL.md) *: has a plan judged by a reviewer who hasn't seen your conversation.
- [property-based-testing](https://github.com/trailofbits/skills/tree/c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5/plugins/property-based-testing/skills/property-based-testing): writes tests that try many generated inputs instead of a few examples. By Trail of Bits. CC BY-SA 4.0.

## Frontend

- [frontend-design](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/frontend-design): gives a new interface a visual direction. From Anthropic's list.
- [playwright](https://github.com/anthropics/claude-plugins-official/tree/main/external_plugins/playwright): lets Claude drive a browser. From Anthropic's list.
- [ui-taste](plugins/ui-taste): steers new pages away from the generic AI look.
- [unslop](https://github.com/heydamir/unslop): redesigns an existing page that looks AI-made. By Damir Sokolovsky, CC BY 4.0.
- [web-design-guidelines](https://github.com/vercel-labs/agent-skills/tree/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/web-design-guidelines): checks interface code against Vercel's design and accessibility rules.
- [react-best-practices](https://github.com/vercel-labs/agent-skills/tree/18e8440f8e9eebe072fe1617bf19af957e942a97/skills/react-best-practices): Vercel's performance rules for React and Next.js.
- [/cablebox:ui-check](plugins/cablebox/skills/ui-check/SKILL.md) *: looks at a page in a real browser at three widths, and fixes it.
- [accessibility-audit](https://github.com/addyosmani/agent-skills/tree/702dac3bb2282d8c88c003acb15070e21331cd08/skills/accessibility-engineering): finds and fixes what blocks keyboard and screen reader users. By Addy Osmani.
- [vue-best-practices](https://github.com/vuejs-ai/skills/tree/198f0cd8f7f9c0a3d9b566ccc16de6677519ee78/skills): current Vue 3 patterns and tests. By the vuejs-ai group.
- [svelte-best-practices](https://github.com/sveltejs/ai-tools/tree/32e081d9b0e5f444bbdfda1cdad6a67a57275692/plugins/claude/svelte/skills/svelte-core-bestpractices): the Svelte team's guide to Svelte 5.

## Backend

- [postgres-best-practices](https://github.com/supabase/agent-skills/tree/c9be0e931b7930f7d02126d04774d904c381e7d7/skills/supabase-postgres-best-practices): guides Postgres tables, queries and indexes. By Supabase.
- [api-design](https://github.com/saizul/api-design-skills/tree/0adba59884fa7b0615fbb35503afdd0317a29955/skills): consistent REST endpoints, errors, paging and webhooks. By Saizul Amin.
- [fastapi](https://github.com/fastapi/fastapi/tree/a2041abbd9a840b67d3e0567852ac548303bbdde/fastapi/.agents/skills/fastapi): the FastAPI project's own guide to writing FastAPI apps.
- [redis-basics](https://github.com/redis/agent-skills/tree/74708dab4b3f81a9845803c3f642a4f7d443af69/skills): picks Redis data types and sets up connections and access.
- [docker](https://github.com/docker/skills/tree/80c327c9d2303393b0604aa04a61bfe84bb0e739/skills): Docker's own guide to Dockerfiles and Compose.
- [terraform-style](https://github.com/hashicorp/agent-skills/tree/5e30fa5c867ba6777c37e4206babfd08049c396f/plugins/terraform/skills): HashiCorp's Terraform style, and splitting code into modules. By HashiCorp. MPL 2.0.

## Systems

- [c-baseline](plugins/c-baseline): rules for safe C, including STM32, FreeRTOS and CAN.
- [cpp-baseline](plugins/cpp-baseline): modern C++ rules, build setup and testing.

## Languages

- [typescript-lsp](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/typescript-lsp): TypeScript and JavaScript: shows Claude type errors after an edit. From Anthropic's list.
- [pyright-lsp](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/pyright-lsp): Python: shows Claude type errors after an edit. From Anthropic's list.
- [clangd-lsp](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/clangd-lsp): C and C++: shows Claude compile errors after an edit. From Anthropic's list.
- [rust-analyzer-lsp](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/rust-analyzer-lsp): Rust: shows Claude compile errors after an edit. From Anthropic's list.
- [gopls-lsp](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/gopls-lsp): Go: shows Claude compile errors after an edit. From Anthropic's list.
- [modern-go](https://github.com/JetBrains/go-modern-guidelines/tree/155dc7ca10da5e1f6c841503086957b1b37f5815/plugin/skills/use-modern-go): Go: uses newer features your Go version has. Builds a small tool once. By JetBrains.
- [csharp-lsp](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/csharp-lsp): C#: shows Claude compile errors after an edit. From Anthropic's list.
- [jdtls-lsp](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/jdtls-lsp): Java: shows Claude compile errors after an edit. From Anthropic's list.
- [kotlin-lsp](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/kotlin-lsp): Kotlin: shows Claude compile errors after an edit. From Anthropic's list.
- [swift-lsp](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/swift-lsp): Swift: shows Claude compile errors after an edit. From Anthropic's list.
- [swiftui-pro](https://github.com/twostraws/SwiftUI-Agent-Skill): SwiftUI: reviews code for current APIs, accessibility and speed. By Paul Hudson.
- [php-lsp](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/php-lsp): PHP: shows Claude errors after an edit. From Anthropic's list.
- [ruby-lsp](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/ruby-lsp): Ruby: shows Claude errors after an edit. From Anthropic's list.
- [lua-lsp](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/lua-lsp): Lua: shows Claude errors after an edit. From Anthropic's list.

## Security

- [code-security-review](https://github.com/getsentry/skills/tree/6bc9c0e69772c3511c424a063e78f396566927dd/skills): finds exploitable code. Can run commands without asking. By Sentry.
- [dependency-audit](https://github.com/trailofbits/skills/tree/c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5/plugins/supply-chain-risk-auditor/skills/supply-chain-risk-auditor): checks dependencies online. Can run commands without asking. By Trail of Bits. CC BY-SA 4.0.
- [skill-scanner](https://github.com/getsentry/skills/tree/6bc9c0e69772c3511c424a063e78f396566927dd/skills/skill-scanner): checks a skill before you install it. Can run commands without asking. By Sentry.

## Documentation

- [/cablebox:docs-check](plugins/cablebox/skills/docs-check/SKILL.md) *: finds claims in the docs that the code contradicts.
- [/cablebox:newcomer-test](plugins/cablebox/skills/newcomer-test/SKILL.md) *: tries a library or guide as a first-time user.
- [technical-writer](https://github.com/TheDivic/technical-writer/tree/e0578a637c3cdf016ab8402ae5527d89cf553699/skills/technical-writer): plans, writes and cuts design docs, guides and READMEs. By TheDivic.
- [changelog-keeper](https://github.com/saizul/technical-docs-skills/tree/c6f65244e19c834e110d6489a435198dde419235/skills/changelog-keeper): writes and checks CHANGELOG.md, and suggests the next version. By Saizul Amin.

## Recommended

Not installed by cablebox.

- [CodeGraph](https://github.com/colbymchenry/codegraph): a local map of a large codebase, so Claude searches less.
- [ast-grep](https://github.com/ast-grep/ast-grep): changes the same code pattern across many files.
- [Context7](https://github.com/upstash/context7): current library docs. Queries go to Upstash.
- [Chrome DevTools MCP](https://github.com/ChromeDevTools/chrome-devtools-mcp): performance traces for slow web pages.
- [Gitleaks](https://github.com/gitleaks/gitleaks): finds secrets in files and Git history.
- [OSV-Scanner](https://github.com/google/osv-scanner): checks dependencies for known vulnerabilities.
- [actionlint](https://github.com/rhysd/actionlint): finds mistakes in GitHub Actions workflows.
- [zizmor](https://github.com/zizmorcore/zizmor): finds security holes in GitHub Actions workflows.
- [ShellCheck](https://github.com/koalaman/shellcheck): catches bugs in shell scripts.
- [lychee](https://github.com/lycheeverse/lychee): finds dead links in docs.
- [embedded-debugger](https://github.com/adancurusul/embedded-debugger-mcp): flashes a real board, reads its logs and explains crashes.
- [text-to-cad](https://github.com/earthtojake/text-to-cad): designs 3D parts and works on KiCad circuit boards.
- [open-sourcing](https://github.com/trailofbits/skills/tree/main/plugins/open-sourcing): checks a repo for secrets, license and docs before it goes public.
- [rust-skills](https://github.com/leonardomso/rust-skills): 268 rules for better Rust. Uses a lot of context.
- [hf-mem](https://github.com/huggingface/skills/tree/main/skills/hf-mem): tells you whether a local AI model fits on your graphics card.
- [obsidian-skills](https://github.com/kepano/obsidian-skills): creates and edits Obsidian notes.
- [Claude HUD](https://github.com/jarrodwatts/claude-hud): a status line with context use and rate limits.
- [Worktrunk](https://github.com/max-sixty/worktrunk): runs several Claude sessions side by side in Git worktrees.
- [claude-security](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/claude-security): Anthropic's deep security scan. Uses many tokens.
- [security-guidance](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/security-guidance): Anthropic's review after every turn and commit. Uses extra Opus.
- [Trail of Bits skills](https://github.com/trailofbits/skills): security audits, fuzzing and CodeQL, for people who do security work.
- [angular-skills](https://github.com/angular/skills): the Angular team's guide to current Angular.
- [dotnet-skills](https://github.com/dotnet/skills): the .NET team's skills for ASP.NET, Blazor, MAUI, tests and upgrades.
- [mongodb-skills](https://github.com/mongodb/agent-skills): MongoDB schemas and queries. Its plugin also connects to a database.
- [cloudflare-skills](https://github.com/cloudflare/skills): building on Cloudflare Workers.
- [android-skills](https://github.com/android/skills): Google's guides for Android tasks that models get wrong.
- [expo-skills](https://github.com/expo/skills): React Native apps with Expo.
- [flutter-skills](https://github.com/flutter/skills): the Flutter team's app guides.
- [GodotPrompter](https://github.com/jame581/GodotPrompter): Godot 4 games. Loads its instructions only inside a Godot project.
- [zephyr-agent-skills](https://github.com/beriberikix/zephyr-agent-skills): firmware on Zephyr RTOS.
- [scientific-agent-skills](https://github.com/K-Dense-AI/scientific-agent-skills): 177 skills for biology, chemistry and data analysis.
