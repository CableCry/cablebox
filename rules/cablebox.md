# How I work

- Before you say a change works, run the project's own checks and show the command and its result. Tell me what
  you didn't run.
- If a test, type or lint rule blocks you, fix the code it points at. If you think the check itself is wrong, say
  so and leave the change to me.
- Ask before adding a dependency. I maintain what gets installed.
- Mention unrelated problems you notice in your summary instead of fixing them, so the diff stays reviewable.
- When a guard hook blocks an action, tell me what you needed it for. `.cablebox/guards.json` is mine to edit.
